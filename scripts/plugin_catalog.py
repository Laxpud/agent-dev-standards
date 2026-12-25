"""读取并校验独立仓库的单插件 catalog。

catalog 是插件身份、目录、独立版本和各平台分发元数据的唯一事实来源。
生成器、安装检查和更新流程都通过本模块解析目标，避免各自维护插件常量。
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any, Iterable
from urllib.parse import unquote, urlsplit


CATALOG_PATH = Path("plugin-catalog.json")
CODEX_MARKETPLACE_PATH = Path(".agents/plugins/marketplace.json")
CLAUDE_MARKETPLACE_PATH = Path(".claude-plugin/marketplace.json")
SEMVER_PATTERN = re.compile(
    r"^(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)"
    r"(?:-[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?"
    r"(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?$"
)
ID_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
FENCE_PATTERN = re.compile(r"^\s{0,3}(`{3,}|~{3,})(.*)$")
INLINE_CODE_PATTERN = re.compile(r"`[^`]*`")
MARKDOWN_LINK_PATTERN = re.compile(
    r'!?\[[^\]\n]*\]\(<?(?P<inline>[^\s<>)]*)>?(?:\s+"[^"\n]*")?\)'
    r"|^\s{0,3}\[[^\]\n]+\]:\s*<?(?P<reference>[^\s<>]+)>?"
    r'|\b(?:href|src)=["\'](?P<html>[^"\']+)["\']'
)


class CatalogError(RuntimeError):
    """表示 catalog 或其引用的插件内容违反分发契约。"""


def _string(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise CatalogError(f"{field}: expected a non-empty string")
    return value.strip()


def _mapping(value: Any, field: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise CatalogError(f"{field}: expected an object")
    return value


def _string_list(value: Any, field: str) -> tuple[str, ...]:
    if not isinstance(value, list) or not value:
        raise CatalogError(f"{field}: expected a non-empty string array")
    return tuple(_string(item, f"{field}[{index}]") for index, item in enumerate(value))


def _safe_relative(value: str, field: str) -> PurePosixPath:
    path = PurePosixPath(value)
    if path.is_absolute() or not path.parts or ".." in path.parts or "." in path.parts:
        raise CatalogError(f"{field}: path must stay inside the plugin root: {value!r}")
    if "\\" in value:
        raise CatalogError(f"{field}: path must use POSIX separators: {value!r}")
    return path


def _parse_skill_disable_model_invocation(skill_file: Path, field: str) -> bool:
    """解析 SKILL.md frontmatter 中的 disable-model-invocation 开关（未写时默认为 False）。"""
    text = skill_file.read_text(encoding="utf-8").replace("\r\n", "\n")
    match = re.match(r"\A---\n(.*?)\n---(?:\n|$)", text, re.DOTALL)
    if not match:
        raise CatalogError(f"{field}: missing YAML frontmatter in {skill_file.name}")
    seen_keys: set[str] = set()
    disable_model_invocation = False
    for line in match[1].splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        entry = re.fullmatch(r"([a-zA-Z-]+):\s*(.+)", line)
        if not entry:
            continue
        key, raw_value = entry.groups()
        if key in seen_keys:
            raise CatalogError(f"{field}: duplicate frontmatter key {key!r}")
        seen_keys.add(key)
        if key == "disable-model-invocation":
            value = raw_value.strip()
            if value not in {"true", "false"}:
                raise CatalogError(
                    f"{field}: disable-model-invocation must be true or false, got {value!r}"
                )
            disable_model_invocation = value == "true"
    return disable_model_invocation


def _parse_openai_allow_implicit_invocation(openai_yaml: Path, field: str) -> bool:
    """用零依赖解析器读取 agents/openai.yaml 中的 policy.allow_implicit_invocation。"""
    if not openai_yaml.is_file():
        raise CatalogError(f"{field}: missing required Codex skill metadata {openai_yaml}")
    in_policy = False
    policy_indent: int | None = None
    found: bool | None = None
    for line in openai_yaml.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(line) - len(line.lstrip(" "))
        if indent == 0:
            in_policy = bool(re.fullmatch(r"policy:\s*(?:#.*)?", stripped))
            policy_indent = None
            continue
        if not in_policy:
            continue
        if policy_indent is None:
            policy_indent = indent
        if indent < policy_indent:
            in_policy = False
            continue
        if indent != policy_indent:
            continue
        entry = re.fullmatch(r"allow_implicit_invocation:\s*([^\s#]+)(?:\s+#.*)?", stripped)
        if entry:
            raw_value = entry.group(1)
            if raw_value not in {"true", "false"}:
                raise CatalogError(
                    f"{field}: agents/openai.yaml policy.allow_implicit_invocation "
                    f"must be true or false, got {raw_value!r}"
                )
            found = raw_value == "true"
    if found is None:
        raise CatalogError(
            f"{field}: agents/openai.yaml missing policy.allow_implicit_invocation"
        )
    return found


def _validate_skill_markdown_links(
    root: Path,
    skill_dir: Path,
    skill_id: str,
    field: str,
) -> None:
    """校验技能内所有 Markdown 相对链接存在且严格落在当前技能目录边界内。"""
    resolved_skill_dir = skill_dir.resolve()
    for md_file in sorted(resolved_skill_dir.rglob("*.md")):
        if not md_file.is_file():
            continue
        text = md_file.read_text(encoding="utf-8")
        fence: str | None = None
        for line_number, line in enumerate(text.splitlines(), start=1):
            fence_match = FENCE_PATTERN.match(line)
            if fence_match:
                marker, tail = fence_match.groups()
                if fence is None:
                    fence = marker
                elif marker[0] == fence[0] and len(marker) >= len(fence) and not tail.strip():
                    fence = None
                continue
            if fence is not None:
                continue
            # 跳过行内代码中的示例路径，只检查实际链接目标。
            cleaned = INLINE_CODE_PATTERN.sub("", line)
            for match in MARKDOWN_LINK_PATTERN.finditer(cleaned):
                target = (
                    match.group("inline")
                    or match.group("reference")
                    or match.group("html")
                    or ""
                ).strip()
                if not target:
                    continue
                parts = urlsplit(target)
                if parts.scheme or parts.netloc or not parts.path:
                    continue
                if "\\" in parts.path:
                    raise CatalogError(
                        f"{field}.skills: relative link must use POSIX separators: "
                        f"{md_file.relative_to(root)}:{line_number}: {target}"
                    )
                relative_path = unquote(parts.path)
                if PurePosixPath(relative_path).is_absolute():
                    raise CatalogError(
                        f"{field}.skills: link escapes skill directory {skill_id!r}: "
                        f"{md_file.relative_to(root)}:{line_number}: {target}"
                    )
                destination = (md_file.parent / relative_path).resolve()
                if not destination.is_relative_to(resolved_skill_dir):
                    raise CatalogError(
                        f"{field}.skills: link escapes skill directory {skill_id!r}: "
                        f"{md_file.relative_to(root)}:{line_number}: {target}"
                    )
                if not destination.exists():
                    raise CatalogError(
                        f"{field}.skills: missing link target inside skill {skill_id!r}: "
                        f"{md_file.relative_to(root)}:{line_number}: {target}"
                    )


@dataclass(frozen=True)
class SkillSpec:
    """catalog 中一个技能的稳定身份和插件内相对路径。"""

    id: str
    path: PurePosixPath


@dataclass(frozen=True)
class PluginSpec:
    """生成 manifest、marketplace 和生命周期目标所需的插件契约。"""

    id: str
    directory: PurePosixPath
    version: str
    description: str
    category: str
    keywords: tuple[str, ...]
    skills: tuple[SkillSpec, ...]
    codex: dict[str, Any]
    claude: dict[str, Any]
    dsh: dict[str, Any]
    antigravity: dict[str, Any]

    @property
    def source(self) -> str:
        return "./"

    @property
    def required_skills(self) -> tuple[Path, ...]:
        """Return every skill entrypoint promised by the catalog."""

        return tuple(
            Path(skill.path.as_posix()) / "SKILL.md" for skill in self.skills
        )


@dataclass(frozen=True)
class PluginCatalog:
    """已完成结构和跨插件冲突校验的 catalog。"""

    marketplace: dict[str, Any]
    publisher: dict[str, Any]
    plugins: tuple[PluginSpec, ...]

    @property
    def marketplace_id(self) -> str:
        return _string(self.marketplace.get("id"), "marketplace.id")

    def select(self, plugin_ids: Iterable[str] | None = None) -> tuple[PluginSpec, ...]:
        requested = tuple(plugin_ids or ())
        if not requested:
            return self.plugins
        by_id = {plugin.id: plugin for plugin in self.plugins}
        unknown = [plugin_id for plugin_id in requested if plugin_id not in by_id]
        if unknown:
            raise CatalogError("unknown plugin ID(s): " + ", ".join(unknown))
        if len(set(requested)) != len(requested):
            raise CatalogError("plugin selection contains duplicate IDs")
        return tuple(by_id[plugin_id] for plugin_id in requested)


def load_catalog(root: Path, path: Path = CATALOG_PATH) -> PluginCatalog:
    """加载 catalog，并在访问任何生成物前验证全部身份与路径。"""

    catalog_file = root / path
    try:
        raw = json.loads(catalog_file.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise CatalogError(f"missing catalog: {path}") from error
    except json.JSONDecodeError as error:
        raise CatalogError(
            f"invalid JSON: {path}:{error.lineno}:{error.colno}: {error.msg}"
        ) from error
    data = _mapping(raw, str(path))
    if data.get("schemaVersion") != 1:
        raise CatalogError("schemaVersion: expected 1")
    marketplace = _mapping(data.get("marketplace"), "marketplace")
    publisher = _mapping(data.get("publisher"), "publisher")
    _string(marketplace.get("id"), "marketplace.id")
    _string(marketplace.get("displayName"), "marketplace.displayName")
    _string(marketplace.get("description"), "marketplace.description")
    _string(marketplace.get("owner"), "marketplace.owner")
    for field in ("name", "url", "homepage", "repository", "license"):
        _string(publisher.get(field), f"publisher.{field}")

    raw_plugins = data.get("plugins")
    if not isinstance(raw_plugins, list) or len(raw_plugins) != 1:
        raise CatalogError("plugins: expected exactly one root plugin")

    plugins: list[PluginSpec] = []
    plugin_ids: set[str] = set()
    skill_ids: dict[str, str] = {}
    directories: set[PurePosixPath] = set()
    for index, raw_plugin in enumerate(raw_plugins):
        field = f"plugins[{index}]"
        item = _mapping(raw_plugin, field)
        plugin_id = _string(item.get("id"), f"{field}.id")
        if not ID_PATTERN.fullmatch(plugin_id):
            raise CatalogError(f"{field}.id: expected lower-case kebab-case")
        if plugin_id in plugin_ids:
            raise CatalogError(f"{field}.id: duplicate plugin ID {plugin_id!r}")
        plugin_ids.add(plugin_id)

        # 独立仓库以根目录为插件包，技能路径仍相对于该根目录。
        directory_text = _string(item.get("directory"), f"{field}.directory")
        directory = PurePosixPath(".") if directory_text == "." else _safe_relative(
            directory_text, f"{field}.directory"
        )
        expected_directory = PurePosixPath(".")
        if directory != expected_directory:
            raise CatalogError(
                f"{field}.directory: expected {expected_directory.as_posix()!r}"
            )
        if directory in directories:
            raise CatalogError(f"{field}.directory: duplicate directory")
        directories.add(directory)
        plugin_root = (root / Path(directory.as_posix())).resolve()
        try:
            plugin_root.relative_to(root.resolve())
        except ValueError as error:
            raise CatalogError(f"{field}.directory: escapes repository root") from error
        if not plugin_root.is_dir():
            raise CatalogError(f"{field}.directory: directory does not exist")

        version = _string(item.get("version"), f"{field}.version")
        if not SEMVER_PATTERN.fullmatch(version):
            raise CatalogError(f"{field}.version: expected SemVer")
        description = _string(item.get("description"), f"{field}.description")
        category = _string(item.get("category"), f"{field}.category")
        keywords = _string_list(item.get("keywords"), f"{field}.keywords")

        skills_dir = plugin_root / "skills"
        if skills_dir.is_symlink() or not skills_dir.is_dir():
            raise CatalogError(f"{field}.skills: skills/ must be a regular directory")
        # 禁止在 skills/ 内使用符号链接，保证跨平台打包和安装自包含。
        for entry in sorted(skills_dir.rglob("*")):
            if entry.is_symlink():
                raise CatalogError(
                    f"{field}.skills: symlink not allowed inside skills/: "
                    f"{entry.relative_to(root)}"
                )

        raw_skills = item.get("skills")
        if not isinstance(raw_skills, list) or not raw_skills:
            raise CatalogError(f"{field}.skills: expected a non-empty array")
        skills: list[SkillSpec] = []
        for skill_index, raw_skill in enumerate(raw_skills):
            skill_field = f"{field}.skills[{skill_index}]"
            skill_data = _mapping(raw_skill, skill_field)
            skill_id = _string(skill_data.get("id"), f"{skill_field}.id")
            if not ID_PATTERN.fullmatch(skill_id):
                raise CatalogError(f"{skill_field}.id: expected lower-case kebab-case")
            collision_key = skill_id.casefold()
            if collision_key in skill_ids:
                raise CatalogError(
                    f"{skill_field}.id: Skill ID {skill_id!r} conflicts with "
                    f"plugin {skill_ids[collision_key]!r}"
                )
            skill_ids[collision_key] = plugin_id
            skill_path = _safe_relative(
                _string(skill_data.get("path"), f"{skill_field}.path"),
                f"{skill_field}.path",
            )
            expected_skill_path = PurePosixPath("skills") / skill_id
            if skill_path != expected_skill_path:
                raise CatalogError(
                    f"{skill_field}.path: expected {expected_skill_path.as_posix()!r}"
                )
            skill_dir = plugin_root / Path(skill_path.as_posix())
            skill_file = skill_dir / "SKILL.md"
            if not skill_file.is_file():
                raise CatalogError(f"{skill_field}.path: missing {skill_file}")

            # 强制核对每个技能具备 agents/openai.yaml 且调用策略与 SKILL.md 一致。
            disable_model_invocation = _parse_skill_disable_model_invocation(
                skill_file, skill_field
            )
            allow_implicit = _parse_openai_allow_implicit_invocation(
                skill_dir / "agents" / "openai.yaml", skill_field
            )
            expected_allow_implicit = not disable_model_invocation
            if allow_implicit != expected_allow_implicit:
                raise CatalogError(
                    f"{skill_field}: invocation policy mismatch; "
                    f"SKILL.md disable-model-invocation={disable_model_invocation} "
                    f"requires agents/openai.yaml policy.allow_implicit_invocation="
                    f"{expected_allow_implicit}, got {allow_implicit}"
                )

            # 校验技能内全部 Markdown 相对链接存在且不越出该技能目录。
            _validate_skill_markdown_links(root, skill_dir, skill_id, field)
            skills.append(SkillSpec(skill_id, skill_path))

        # 磁盘上的 skills/ 子目录必须与 catalog 声明严格一一对应，防止遗留未登记目录。
        disk_skill_dirs = {
            entry.name
            for entry in skills_dir.iterdir()
            if entry.is_dir() and entry.name != "__pycache__"
        }
        catalog_skill_ids = {skill.id for skill in skills}
        if disk_skill_dirs != catalog_skill_ids:
            missing = sorted(catalog_skill_ids - disk_skill_dirs)
            extra = sorted(disk_skill_dirs - catalog_skill_ids)
            raise CatalogError(
                f"{field}.skills: disk skills/ directories differ from catalog; "
                f"missing={missing}, extra={extra}"
            )

        platforms = _mapping(item.get("platforms"), f"{field}.platforms")
        codex = _mapping(platforms.get("codex"), f"{field}.platforms.codex")
        claude = _mapping(platforms.get("claude"), f"{field}.platforms.claude")
        dsh = _mapping(platforms.get("dsh"), f"{field}.platforms.dsh")
        antigravity = _mapping(
            platforms.get("antigravity"), f"{field}.platforms.antigravity"
        )
        for dsh_field in (
            "packageName", "engine", "title", "description", "titleZh", "descriptionZh",
        ):
            _string(dsh.get(dsh_field), f"{field}.platforms.dsh.{dsh_field}")
        if not re.fullmatch(r"@[a-z0-9-]+/[a-z0-9-]+", dsh["packageName"]):
            raise CatalogError(f"{field}.platforms.dsh.packageName: expected scoped npm name")
        for codex_field in (
            "installation", "authentication", "displayName", "shortDescription",
            "longDescription",
        ):
            _string(codex.get(codex_field), f"{field}.platforms.codex.{codex_field}")
        _string_list(codex.get("defaultPrompt"), f"{field}.platforms.codex.defaultPrompt")
        _string(claude.get("category"), f"{field}.platforms.claude.category")
        _string_list(claude.get("tags"), f"{field}.platforms.claude.tags")
        _string(
            antigravity.get("displayName"),
            f"{field}.platforms.antigravity.displayName",
        )
        logo = _safe_relative(
            _string(antigravity.get("logo"), f"{field}.platforms.antigravity.logo"),
            f"{field}.platforms.antigravity.logo",
        )
        if logo.suffix.lower() not in {".png", ".svg", ".jpg", ".jpeg", ".webp"}:
            raise CatalogError(
                f"{field}.platforms.antigravity.logo: unsupported image extension: {logo.as_posix()!r}"
            )
        if not (plugin_root / Path(logo.as_posix())).is_file():
            raise CatalogError(
                f"{field}.platforms.antigravity.logo: missing {logo.as_posix()}"
            )
        suggested_prompts = _string_list(
            antigravity.get("suggestedPrompts"),
            f"{field}.platforms.antigravity.suggestedPrompts",
        )
        if len(suggested_prompts) > 3:
            raise CatalogError(
                f"{field}.platforms.antigravity.suggestedPrompts: at most 3 prompts are supported"
            )

        plugins.append(
            PluginSpec(
                plugin_id,
                directory,
                version,
                description,
                category,
                keywords,
                tuple(skills),
                codex,
                claude,
                dsh,
                antigravity,
            )
        )

    return PluginCatalog(marketplace, publisher, tuple(plugins))
