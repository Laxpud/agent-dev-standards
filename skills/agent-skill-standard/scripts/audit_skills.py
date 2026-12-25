#!/usr/bin/env python3
"""零依赖 Agent Skill 静态审计脚本：检查 frontmatter、openai.yaml 一致性、自包含链接/锚点与软链。"""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import json
import os
from pathlib import Path
import re
import sys
import unicodedata
from urllib.parse import unquote, urlsplit


# 跳过常见缓存目录，避免把 Python 字节码目录误判为技能目录。
SKIP_DIR_NAMES = {"__pycache__"}

ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
FRONTMATTER_RE = re.compile(r"\A---\n(.*?)\n---(?:\n|$)", re.DOTALL)
FENCE_RE = re.compile(r"^\s{0,3}(`{3,}|~{3,})(.*)$")
HEADING_RE = re.compile(r"^\s{0,3}(#{1,6})\s+(.+?)\s*#*\s*$")
INLINE_CODE_RE = re.compile(r"(`+)(.+?)\1")
HTML_ANCHOR_RE = re.compile(r"""\b(?:id|name)=["']([^"']+)["']""")
LINK_RE = re.compile(
    r'!?\[[^\]\n]*\]\(<?(?P<inline>[^\s<>)]*)>?(?:\s+"[^"\n]*")?\)'
    r"|^\s{0,3}\[[^\]\n]+\]:\s*<?(?P<reference>[^\s<>]+)>?"
    r'|\b(?:href|src)=["\'](?P<html>[^"\']+)["\']'
)
# 自动触发技能的 description 应显式界定排除场景，避免无关请求误触发。
NEGATIVE_BOUNDARY_RE = re.compile(
    r"(?:do\s+not\s+use|don't\s+use|not\s+for|never\s+use|avoid\s+when|exclude|"
    r"不使用|不要使用|不要用于|勿用于|不适用|不负责)",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Finding:
    severity: str  # "error" | "warning"
    category: str  # "structure" | "symlink" | "frontmatter" | "trigger" | "openai_yaml" | "boundary" | "link" | "anchor"
    file: str
    line: int | None
    message: str


def display_path(path: Path, base: Path) -> str:
    """尽量返回相对路径，保持跨机器输出稳定。"""
    try:
        return path.relative_to(base).as_posix()
    except ValueError:
        return path.as_posix()


def is_markdown(path: Path) -> bool:
    return path.suffix.lower() in {".md", ".markdown"}


def iter_lines_outside_fences(text: str):
    """按行遍历围栏代码块之外的内容，返回 (行号, 原始行)。"""
    fence: str | None = None
    for line_no, raw_line in enumerate(text.splitlines(), start=1):
        match = FENCE_RE.match(raw_line)
        if match:
            marker, tail = match.groups()
            if fence is None:
                fence = marker
            elif marker[0] == fence[0] and len(marker) >= len(fence) and not tail.strip():
                fence = None
            continue
        if fence is not None:
            continue
        yield line_no, raw_line


def strip_inline_code(line: str) -> str:
    """移除行内代码片段，避免将文档示例中的 Markdown 语法误判为真实链接。"""
    return INLINE_CODE_RE.sub("", line)


def github_slug(heading: str) -> str:
    """按 GitHub 标题锚点规则生成 slug，兼容中英文与数字。"""
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", heading)
    text = re.sub(r"<[^>]+>", "", text)
    text = text.replace("`", "").strip().lower()
    chars: list[str] = []
    for ch in text:
        if ch == " " or ch == "-":
            chars.append("-")
        elif ch == "_":
            chars.append("_")
        else:
            cat = unicodedata.category(ch)
            if cat[0] in ("L", "N"):
                chars.append(ch)
    return "".join(chars)


def extract_anchors(text: str) -> set[str]:
    """收集文档内全部 Markdown 标题锚点与显式 HTML id/name 锚点。"""
    anchors: set[str] = set()
    slug_counts: dict[str, int] = {}
    for _, line in iter_lines_outside_fences(text):
        heading = HEADING_RE.match(line)
        if heading:
            base = github_slug(heading.group(2))
            if base:
                count = slug_counts.get(base, 0)
                slug_counts[base] = count + 1
                anchors.add(base if count == 0 else f"{base}-{count}")
        for html_match in HTML_ANCHOR_RE.finditer(strip_inline_code(line)):
            anchor = html_match.group(1).strip()
            if anchor:
                anchors.add(anchor)
                anchors.add(anchor.lower())
    return anchors


def read_text_safe(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def parse_yaml_scalar(raw: str) -> tuple[str | None, str | None]:
    """解析常见单行 YAML 字符串标量，返回 (解析值, 错误消息)。"""
    value = raw.strip()
    if not value:
        return None, "expected non-empty scalar value"
    if value.startswith('"'):
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError as error:
            return None, f"invalid double-quoted string: {error.msg}"
        if not isinstance(parsed, str):
            return None, "expected string scalar"
        return parsed, None
    if value.startswith("'"):
        if len(value) < 2 or not value.endswith("'"):
            return None, "unterminated single-quoted string"
        return value[1:-1].replace("''", "'"), None
    if value[0] in "|>!&*{[":
        return None, f"unsupported unquoted YAML syntax: {value!r}"
    return value, None


def discover_skill_dirs(target: Path) -> tuple[Path, list[Path]]:
    """从单个技能目录、skills/ 容器目录或仓库根目录解析待审计技能列表。"""
    if (target / "SKILL.md").exists() or (target / "SKILL.md").is_symlink():
        return target.parent, [target]

    direct_children = sorted(
        child
        for child in target.iterdir()
        if not child.name.startswith(".")
        and child.name not in SKIP_DIR_NAMES
        and (child.is_dir() or child.is_symlink())
    )
    has_direct_skills = any(
        (child / "SKILL.md").exists() or (child / "SKILL.md").is_symlink()
        for child in direct_children
        if child.is_dir()
    )
    if not has_direct_skills and (target / "skills").is_dir():
        skills_root = target / "skills"
        skill_dirs = sorted(
            child
            for child in skills_root.iterdir()
            if not child.name.startswith(".")
            and child.name not in SKIP_DIR_NAMES
            and (child.is_dir() or child.is_symlink())
        )
        return target, skill_dirs

    return target, direct_children


def audit_symlinks(skill_dir: Path, base: Path) -> list[Finding]:
    """禁止技能目录自身或内部包含任何符号链接，确保分发包自包含。"""
    findings: list[Finding] = []
    if skill_dir.is_symlink():
        findings.append(Finding(
            "error",
            "symlink",
            display_path(skill_dir, base),
            None,
            "skill directory must be a regular directory, not a symlink",
        ))
        return findings

    for dirpath, dirnames, filenames in os.walk(skill_dir, followlinks=False):
        current = Path(dirpath)
        kept_dirs: list[str] = []
        for dirname in sorted(dirnames):
            if dirname in SKIP_DIR_NAMES:
                continue
            candidate = current / dirname
            if candidate.is_symlink():
                findings.append(Finding(
                    "error",
                    "symlink",
                    display_path(candidate, base),
                    None,
                    "symlinks are not allowed inside a skill directory",
                ))
            else:
                kept_dirs.append(dirname)
        dirnames[:] = kept_dirs

        for filename in sorted(filenames):
            candidate = current / filename
            if candidate.is_symlink():
                findings.append(Finding(
                    "error",
                    "symlink",
                    display_path(candidate, base),
                    None,
                    "symlinks are not allowed inside a skill directory",
                ))
    return findings


def audit_frontmatter(
    skill_dir: Path, base: Path
) -> tuple[list[Finding], bool | None]:
    """校验 SKILL.md 头部字段与自动触发边界，返回 (发现项, disable-model-invocation 生效值)。"""
    findings: list[Finding] = []
    skill_md = skill_dir / "SKILL.md"
    rel_md = display_path(skill_md, base)

    if skill_md.is_symlink():
        # 软链错误已由 audit_symlinks 报告，此处跳过正文解析。
        return findings, None
    if not skill_md.is_file():
        findings.append(Finding("error", "structure", rel_md, None, "missing required SKILL.md"))
        return findings, None

    raw_text = read_text_safe(skill_md)
    if raw_text is None:
        findings.append(Finding("error", "frontmatter", rel_md, None, "unable to read SKILL.md as UTF-8"))
        return findings, None

    text = raw_text.replace("\r\n", "\n")
    match = FRONTMATTER_RE.match(text)
    if not match:
        findings.append(Finding("error", "frontmatter", rel_md, 1, "missing valid YAML frontmatter block"))
        return findings, None

    fields: dict[str, tuple[int, str]] = {}
    in_nested_key: str | None = None
    for offset, raw_line in enumerate(match.group(1).splitlines(), start=2):
        if not raw_line.strip() or raw_line.lstrip().startswith("#"):
            continue
        if raw_line[0] in (" ", "\t"):
            if in_nested_key is None:
                findings.append(Finding(
                    "error",
                    "frontmatter",
                    rel_md,
                    offset,
                    f"unexpected indented frontmatter line: {raw_line!r}",
                ))
            continue
        in_nested_key = None
        entry = re.fullmatch(r"([a-zA-Z0-9_-]+):\s*(.*)", raw_line)
        if not entry:
            findings.append(Finding(
                "error",
                "frontmatter",
                rel_md,
                offset,
                f"invalid frontmatter syntax: {raw_line!r}",
            ))
            continue
        key, raw_val = entry.groups()
        if key in fields:
            findings.append(Finding(
                "error",
                "frontmatter",
                rel_md,
                offset,
                f"duplicate frontmatter key: {key}",
            ))
            continue
        fields[key] = (offset, raw_val.strip())
        if raw_val.strip() in {"", "|", ">", "|-", ">-", "|+", ">+"}:
            in_nested_key = key

    # 1. 校验 name 与目录名一致。
    if "name" not in fields:
        findings.append(Finding("error", "frontmatter", rel_md, 1, "missing required frontmatter key: name"))
    else:
        line_no, raw_name = fields["name"]
        parsed_name, error = parse_yaml_scalar(raw_name)
        if error or not parsed_name or not parsed_name.strip():
            findings.append(Finding(
                "error",
                "frontmatter",
                rel_md,
                line_no,
                f"invalid name: {error or 'must be non-empty'}",
            ))
        else:
            if not ID_RE.fullmatch(parsed_name):
                findings.append(Finding(
                    "error",
                    "frontmatter",
                    rel_md,
                    line_no,
                    f"name must be lower-case kebab-case: {parsed_name!r}",
                ))
            if parsed_name != skill_dir.name:
                findings.append(Finding(
                    "error",
                    "frontmatter",
                    rel_md,
                    line_no,
                    f"name {parsed_name!r} does not match skill directory {skill_dir.name!r}",
                ))

    # 2. 校验 description 非空。
    description_value: str | None = None
    description_line = 1
    if "description" not in fields:
        findings.append(Finding(
            "error", "frontmatter", rel_md, 1, "missing required frontmatter key: description"
        ))
    else:
        description_line, raw_desc = fields["description"]
        parsed_desc, error = parse_yaml_scalar(raw_desc)
        if error or not parsed_desc or not parsed_desc.strip():
            findings.append(Finding(
                "error",
                "frontmatter",
                rel_md,
                description_line,
                f"invalid description: {error or 'must be non-empty'}",
            ))
        else:
            description_value = parsed_desc.strip()

    # 3. 校验调用策略布尔开关；省略 disable-model-invocation 时给出告警。
    disable_model: bool | None = None
    if "disable-model-invocation" not in fields:
        findings.append(Finding(
            "warning",
            "frontmatter",
            rel_md,
            1,
            "disable-model-invocation is omitted; declare true or false explicitly",
        ))
        disable_model = False
    else:
        line_no, raw_flag = fields["disable-model-invocation"]
        if raw_flag not in {"true", "false"}:
            findings.append(Finding(
                "error",
                "frontmatter",
                rel_md,
                line_no,
                f"disable-model-invocation must be true or false, got {raw_flag!r}",
            ))
        else:
            disable_model = raw_flag == "true"

    if "user-invocable" in fields:
        line_no, raw_flag = fields["user-invocable"]
        if raw_flag not in {"true", "false"}:
            findings.append(Finding(
                "error",
                "frontmatter",
                rel_md,
                line_no,
                f"user-invocable must be true or false, got {raw_flag!r}",
            ))

    # 4. 允许自动触发的技能应具备明确的负向排除边界。
    if disable_model is False and description_value is not None:
        if not NEGATIVE_BOUNDARY_RE.search(description_value):
            findings.append(Finding(
                "warning",
                "trigger",
                rel_md,
                description_line,
                "auto-invocable skill description lacks an explicit negative boundary (e.g. 'Do not use when' / '不使用')",
            ))

    return findings, disable_model


def audit_openai_yaml(
    skill_dir: Path, base: Path, disable_model: bool | None
) -> list[Finding]:
    """检查 agents/openai.yaml 存在且 policy.allow_implicit_invocation 与 SKILL.md 一致。"""
    findings: list[Finding] = []
    yaml_path = skill_dir / "agents" / "openai.yaml"
    rel_yaml = display_path(yaml_path, base)

    if yaml_path.is_symlink():
        return findings
    if not yaml_path.is_file():
        findings.append(Finding(
            "error",
            "openai_yaml",
            rel_yaml,
            None,
            "missing required agents/openai.yaml",
        ))
        return findings

    raw_text = read_text_safe(yaml_path)
    if raw_text is None:
        findings.append(Finding(
            "error",
            "openai_yaml",
            rel_yaml,
            None,
            "unable to read agents/openai.yaml as UTF-8",
        ))
        return findings

    current_section: str | None = None
    allow_implicit_entry: tuple[int, str] | None = None
    for line_no, raw_line in enumerate(raw_text.splitlines(), start=1):
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if not raw_line[0].isspace():
            section_match = re.fullmatch(r"([a-zA-Z0-9_-]+):\s*(?:#.*)?", raw_line.rstrip())
            current_section = section_match.group(1) if section_match else None
            continue
        if current_section == "policy":
            kv_match = re.match(r"^\s+([a-zA-Z0-9_-]+):\s*([^\s#]+)\s*(?:#.*)?$", raw_line)
            if kv_match and kv_match.group(1) == "allow_implicit_invocation":
                allow_implicit_entry = (line_no, kv_match.group(2))

    if allow_implicit_entry is None:
        findings.append(Finding(
            "error",
            "openai_yaml",
            rel_yaml,
            None,
            "missing policy.allow_implicit_invocation in agents/openai.yaml",
        ))
        return findings

    line_no, raw_value = allow_implicit_entry
    if raw_value not in {"true", "false"}:
        findings.append(Finding(
            "error",
            "openai_yaml",
            rel_yaml,
            line_no,
            f"policy.allow_implicit_invocation must be true or false, got {raw_value!r}",
        ))
        return findings

    allow_implicit = raw_value == "true"
    if disable_model is not None:
        expected_implicit = not disable_model
        if allow_implicit != expected_implicit:
            findings.append(Finding(
                "error",
                "openai_yaml",
                rel_yaml,
                line_no,
                (
                    f"policy.allow_implicit_invocation ({str(allow_implicit).lower()}) "
                    f"conflicts with SKILL.md disable-model-invocation ({str(disable_model).lower()})"
                ),
            ))
    return findings


def audit_markdown_links(skill_dir: Path, base: Path) -> tuple[list[Finding], int]:
    """检查技能内所有 Markdown 相对链接、标题锚点、自包含边界及 shared/ 单向闭包。"""
    findings: list[Finding] = []
    skill_root = skill_dir.resolve()
    shared_root = (skill_root / "references" / "shared").resolve()
    md_files: list[Path] = []

    for dirpath, dirnames, filenames in os.walk(skill_dir, followlinks=False):
        dirnames[:] = sorted(
            d for d in dirnames if d not in SKIP_DIR_NAMES and not (Path(dirpath) / d).is_symlink()
        )
        current = Path(dirpath)
        for filename in sorted(filenames):
            candidate = current / filename
            if not candidate.is_symlink() and is_markdown(candidate):
                md_files.append(candidate)

    anchor_cache: dict[Path, set[str]] = {}

    def get_anchors(target: Path) -> set[str]:
        resolved = target.resolve()
        if resolved not in anchor_cache:
            content = read_text_safe(resolved)
            anchor_cache[resolved] = extract_anchors(content) if content is not None else set()
        return anchor_cache[resolved]

    for source in md_files:
        rel_source = display_path(source, base)
        content = read_text_safe(source)
        if content is None:
            continue
        source_resolved = source.resolve()
        source_in_shared = shared_root.is_dir() and source_resolved.is_relative_to(shared_root)

        for line_no, raw_line in iter_lines_outside_fences(content):
            cleaned = strip_inline_code(raw_line)
            for match in LINK_RE.finditer(cleaned):
                group = next(k for k, v in match.groupdict().items() if v is not None)
                raw_target = match.group(group).strip()
                if not raw_target:
                    continue
                parts = urlsplit(raw_target)
                if parts.scheme or parts.netloc:
                    continue

                rel_path = unquote(parts.path)
                fragment = unquote(parts.fragment)

                if not rel_path:
                    if fragment:
                        anchors = get_anchors(source)
                        if fragment not in anchors and fragment.lower() not in anchors:
                            findings.append(Finding(
                                "error",
                                "anchor",
                                rel_source,
                                line_no,
                                f"missing same-file anchor: #{fragment}",
                            ))
                    continue

                destination = (source.parent / rel_path).resolve()
                if not destination.is_relative_to(skill_root):
                    findings.append(Finding(
                        "error",
                        "boundary",
                        rel_source,
                        line_no,
                        f"link escapes skill directory: {raw_target}",
                    ))
                    continue
                if not destination.exists():
                    findings.append(Finding(
                        "error",
                        "link",
                        rel_source,
                        line_no,
                        f"missing link target: {raw_target}",
                    ))
                    continue
                if source_in_shared and not destination.is_relative_to(shared_root):
                    findings.append(Finding(
                        "error",
                        "boundary",
                        rel_source,
                        line_no,
                        f"references/shared/ must not link outside references/shared/: {raw_target}",
                    ))
                if fragment and destination.is_file() and is_markdown(destination):
                    anchors = get_anchors(destination)
                    if fragment not in anchors and fragment.lower() not in anchors:
                        findings.append(Finding(
                            "error",
                            "anchor",
                            rel_source,
                            line_no,
                            f"missing target anchor in {raw_target}",
                        ))

    return findings, len(md_files)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Audit Agent Skills for valid frontmatter, agents/openai.yaml alignment, "
            "self-contained relative Markdown links/anchors, and symlink hygiene."
        )
    )
    parser.add_argument(
        "target",
        nargs="?",
        type=Path,
        default=Path("skills"),
        help="skills container directory, single skill directory, or repository root (default: skills)",
    )
    parser.add_argument("--json", action="store_true", help="emit structured JSON report")
    parser.add_argument("--strict", action="store_true", help="exit with status 1 when warnings are present")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    target = args.target.resolve()
    if not target.is_dir():
        print(f"FAIL: directory does not exist: {target}", file=sys.stderr)
        return 2

    base, skill_dirs = discover_skill_dirs(target)
    findings: list[Finding] = []
    markdown_count = 0

    if not skill_dirs:
        findings.append(Finding(
            "error",
            "structure",
            display_path(target, base),
            None,
            "no skill directories found",
        ))
    else:
        for skill_dir in skill_dirs:
            symlink_findings = audit_symlinks(skill_dir, base)
            findings.extend(symlink_findings)
            if skill_dir.is_symlink():
                continue
            frontmatter_findings, disable_model = audit_frontmatter(skill_dir, base)
            findings.extend(frontmatter_findings)
            findings.extend(audit_openai_yaml(skill_dir, base, disable_model))
            link_findings, md_count = audit_markdown_links(skill_dir, base)
            findings.extend(link_findings)
            markdown_count += md_count

    errors = [item for item in findings if item.severity == "error"]
    warnings = [item for item in findings if item.severity == "warning"]

    if args.json:
        payload = {
            "target": str(target),
            "scannedSkills": len(skill_dirs),
            "scannedMarkdownFiles": markdown_count,
            "errorCount": len(errors),
            "warningCount": len(warnings),
            "findings": [asdict(item) for item in findings],
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        for item in findings:
            loc = f"{item.file}:{item.line}" if item.line is not None else item.file
            print(f"[{item.severity.upper()}][{item.category}] {loc}: {item.message}")
        print(
            f"Scanned {len(skill_dirs)} skill(s) ({markdown_count} Markdown files): "
            f"{len(errors)} error(s), {len(warnings)} warning(s)"
        )

    if errors or (args.strict and warnings):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
