#!/usr/bin/env python3
"""零依赖、完全只读的 Git 分支与 SemVer 发版预检脚本。"""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from typing import Any

try:
    import tomllib  # Python 3.11+ 内置
except ModuleNotFoundError:  # pragma: no cover - Python 3.10 兼容回退
    tomllib = None


SEMVER_RE = re.compile(
    r"^(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)"
    r"(?:-[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?"
    r"(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?$"
)
TAG_SEMVER_RE = re.compile(
    r"^v?(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)"
    r"(?:-[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?"
    r"(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?$"
)
CHANGELOG_HEADING_RE = re.compile(r"^##\s+\[([^\]]+)\](?:\s*-\s*(.+))?\s*$")
CHANGELOG_TRANSLATION_RE = re.compile(r"^changelog\.[a-z]{2,3}(?:-[a-z0-9]{2,8})*\.md$", re.IGNORECASE)
WORKFLOW_NAME_KEYWORDS = (
    "release",
    "releasing",
    "version",
    "testing",
    "local-test",
    "sync",
    "check",
)
ROOT_WORKFLOW_EXACT = {"AGENTS.md", "Makefile", "Justfile", "justfile"}
ROOT_WORKFLOW_PREFIXES = ("RELEASING", "RELEASE", "CONTRIBUTING")
HOOK_MANAGER_MARKERS = (
    ".githooks",
    ".husky",
    ".pre-commit-config.yaml",
    "lefthook.yml",
    ".lefthook.yml",
)
MAX_COMMITS_LISTED = 30
SKIP_SCAN_DIRS = {
    ".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build", "archive",
}


@dataclass(frozen=True)
class Finding:
    severity: str  # "error" | "warning" | "info"
    category: str
    message: str


@dataclass(frozen=True)
class VersionEntry:
    file: str
    field: str
    version: str


def run_git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    """执行只读 git 命令并统一返回 CompletedProcess。"""
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        check=False,
    )


def get_ahead_behind(repo: Path, left: str, right: str) -> dict[str, int] | None:
    """计算 left 相对 right 的 ahead/behind 提交数。"""
    result = run_git(repo, "rev-list", "--left-right", "--count", f"{left}...{right}")
    if result.returncode != 0:
        return None
    parts = result.stdout.strip().split()
    if len(parts) != 2:
        return None
    try:
        ahead, behind = int(parts[0]), int(parts[1])
    except ValueError:
        return None
    return {"ahead": ahead, "behind": behind}


def branch_exists(repo: Path, name: str) -> bool:
    result = run_git(repo, "show-ref", "--verify", "--quiet", f"refs/heads/{name}")
    return result.returncode == 0


def parse_toml_section_version(text: str, sections: tuple[str, ...]) -> tuple[str, str] | None:
    """在 Python 3.10 无 tomllib 时，按 section 名提取 version 字符串。"""
    current_section = ""
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        sec_match = re.fullmatch(r"\[([^\[\]]+)\]", line)
        if sec_match:
            current_section = sec_match.group(1).strip()
            continue
        if current_section in sections:
            ver_match = re.match(r'^version\s*=\s*["\']([^"\']+)["\'](?:\s*#.*)?$', line)
            if ver_match:
                return f"{current_section}.version", ver_match.group(1).strip()
    return None


def scan_version_files(root: Path, findings: list[Finding]) -> list[VersionEntry]:
    """扫描仓库根目录常见版本清单文件（存在才解析）。"""
    entries: list[VersionEntry] = []

    catalog_path = root / "plugin-catalog.json"
    if catalog_path.is_file():
        try:
            data = json.loads(catalog_path.read_text(encoding="utf-8"))
            plugins = data.get("plugins") if isinstance(data, dict) else None
            if isinstance(plugins, list):
                for idx, item in enumerate(plugins):
                    if isinstance(item, dict) and isinstance(item.get("version"), str):
                        plugin_id = item.get("id", str(idx))
                        entries.append(
                            VersionEntry(
                                "plugin-catalog.json",
                                f"plugins[{plugin_id}].version",
                                item["version"].strip(),
                            )
                        )
        except (OSError, json.JSONDecodeError) as error:
            findings.append(
                Finding("warning", "version", f"failed to parse plugin-catalog.json: {error}")
            )

    pkg_path = root / "package.json"
    if pkg_path.is_file():
        try:
            data = json.loads(pkg_path.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("version"), str):
                entries.append(VersionEntry("package.json", "version", data["version"].strip()))
        except (OSError, json.JSONDecodeError) as error:
            findings.append(
                Finding("warning", "version", f"failed to parse package.json: {error}")
            )

    pyproject_path = root / "pyproject.toml"
    if pyproject_path.is_file():
        try:
            raw_text = pyproject_path.read_text(encoding="utf-8")
            if tomllib is not None:
                data = tomllib.loads(raw_text)
                project_ver = data.get("project", {}).get("version") if isinstance(data.get("project"), dict) else None
                poetry_ver = (
                    data.get("tool", {}).get("poetry", {}).get("version")
                    if isinstance(data.get("tool"), dict) and isinstance(data.get("tool", {}).get("poetry"), dict)
                    else None
                )
                if isinstance(project_ver, str):
                    entries.append(VersionEntry("pyproject.toml", "project.version", project_ver.strip()))
                elif isinstance(poetry_ver, str):
                    entries.append(VersionEntry("pyproject.toml", "tool.poetry.version", poetry_ver.strip()))
            else:
                parsed = parse_toml_section_version(raw_text, ("project", "tool.poetry"))
                if parsed is not None:
                    entries.append(VersionEntry("pyproject.toml", parsed[0], parsed[1]))
        except (OSError, ValueError) as error:
            findings.append(
                Finding("warning", "version", f"failed to parse pyproject.toml: {error}")
            )

    cargo_path = root / "Cargo.toml"
    if cargo_path.is_file():
        try:
            raw_text = cargo_path.read_text(encoding="utf-8")
            if tomllib is not None:
                data = tomllib.loads(raw_text)
                pkg_ver = data.get("package", {}).get("version") if isinstance(data.get("package"), dict) else None
                if isinstance(pkg_ver, str):
                    entries.append(VersionEntry("Cargo.toml", "package.version", pkg_ver.strip()))
            else:
                parsed = parse_toml_section_version(raw_text, ("package",))
                if parsed is not None:
                    entries.append(VersionEntry("Cargo.toml", parsed[0], parsed[1]))
        except (OSError, ValueError) as error:
            findings.append(
                Finding("warning", "version", f"failed to parse Cargo.toml: {error}")
            )

    version_path = root / "VERSION"
    if version_path.is_file():
        try:
            lines = [ln.strip() for ln in version_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
            if lines:
                entries.append(VersionEntry("VERSION", "text", lines[0]))
        except OSError as error:
            findings.append(Finding("warning", "version", f"failed to read VERSION: {error}"))

    return entries


def _parse_changelog_file(changelog_path: Path) -> dict[str, Any]:
    """解析单个变更记录文件中的 [Unreleased] 与版本节。"""
    text = changelog_path.read_text(encoding="utf-8")
    sections: list[tuple[str, str | None, list[str]]] = []
    current_label: str | None = None
    current_date: str | None = None
    current_lines: list[str] = []

    for line in text.splitlines():
        match = CHANGELOG_HEADING_RE.match(line)
        if match:
            if current_label is not None:
                sections.append((current_label, current_date, current_lines))
            current_label = match.group(1).strip()
            current_date = match.group(2).strip() if match.group(2) else None
            current_lines = []
        elif current_label is not None:
            current_lines.append(line)
    if current_label is not None:
        sections.append((current_label, current_date, current_lines))

    has_unreleased = False
    unreleased_items = 0
    versions: list[dict[str, str | None]] = []

    for label, date_str, body in sections:
        if label.lower() == "unreleased":
            has_unreleased = True
            for raw in body:
                stripped = raw.strip()
                if stripped.startswith(("- ", "* ")) or re.match(r"^\d+\.\s+", stripped):
                    unreleased_items += 1
        else:
            versions.append({"version": label, "date": date_str})

    return {
        "exists": True,
        "path": changelog_path.name,
        "hasUnreleased": has_unreleased,
        "unreleasedItemCount": unreleased_items,
        "versions": versions,
    }


def inspect_changelog(root: Path) -> dict[str, Any]:
    """检查根目录 CHANGELOG.md 及并列的译文变更记录（如 CHANGELOG.zh-CN.md）。"""
    changelog_path: Path | None = None
    translation_paths: list[Path] = []
    for child in sorted(root.iterdir()):
        if not child.is_file():
            continue
        lower_name = child.name.lower()
        if lower_name == "changelog.md" and changelog_path is None:
            changelog_path = child
        elif CHANGELOG_TRANSLATION_RE.match(child.name):
            translation_paths.append(child)

    translations = [_parse_changelog_file(path) for path in translation_paths]

    if changelog_path is None:
        return {
            "exists": False,
            "path": None,
            "hasUnreleased": False,
            "unreleasedItemCount": 0,
            "versions": [],
            "translations": translations,
        }

    result = _parse_changelog_file(changelog_path)
    result["translations"] = translations
    return result


def inspect_hooks(root: Path) -> dict[str, Any]:
    """只读检测仓库钩子体系与主分支 pre-commit 防护状态（未安装不视为错误）。"""
    hooks_cfg = run_git(root, "config", "--get", "core.hooksPath")
    core_hooks_path = hooks_cfg.stdout.strip() if hooks_cfg.returncode == 0 and hooks_cfg.stdout.strip() else None

    if core_hooks_path is not None:
        cfg_path = Path(core_hooks_path)
        hooks_dir = cfg_path if cfg_path.is_absolute() else (root / cfg_path)
    else:
        git_hooks_res = run_git(root, "rev-parse", "--git-path", "hooks")
        if git_hooks_res.returncode == 0 and git_hooks_res.stdout.strip():
            raw_hooks = Path(git_hooks_res.stdout.strip())
            hooks_dir = raw_hooks if raw_hooks.is_absolute() else (root / raw_hooks)
        else:
            hooks_dir = root / ".git" / "hooks"

    detected_managers = [
        name for name in HOOK_MANAGER_MARKERS if (root / name).exists()
    ]

    pre_commit_path = hooks_dir / "pre-commit"
    try:
        rel_pre_commit = pre_commit_path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        rel_pre_commit = pre_commit_path.as_posix()

    pre_commit_exists = pre_commit_path.is_file()
    pre_commit_executable = pre_commit_exists and os.access(pre_commit_path, os.X_OK)

    # 轻量启发式判断：同时出现主分支名与分支查询命令时认为存在 main 提交保护逻辑。
    guard_detected = False
    if pre_commit_exists:
        try:
            content = pre_commit_path.read_text(encoding="utf-8")
            has_branch_target = bool(re.search(r"\b(?:main|master)\b", content))
            has_branch_lookup = any(
                token in content for token in ("symbolic-ref", "rev-parse", "git branch")
            )
            guard_detected = has_branch_target and has_branch_lookup
        except (OSError, UnicodeDecodeError):
            guard_detected = False

    return {
        "coreHooksPath": core_hooks_path,
        "detectedManagers": detected_managers,
        "activePreCommitPath": rel_pre_commit,
        "activePreCommitExists": pre_commit_exists,
        "activePreCommitExecutable": pre_commit_executable,
        "mainCommitGuardDetected": guard_detected,
    }


def discover_workflow_files(root: Path) -> list[str]:
    """泛化发现仓库既有的发版、版本同步与测试说明或脚本。"""
    discovered: set[str] = set()

    for child in sorted(root.iterdir()):
        if not child.is_file():
            continue
        name = child.name
        if name in ROOT_WORKFLOW_EXACT or any(
            name.upper().startswith(prefix) for prefix in ROOT_WORKFLOW_PREFIXES
        ):
            discovered.add(name)

    for folder_name in ("docs", "scripts"):
        folder = root / folder_name
        if not folder.is_dir():
            continue
        for path in sorted(folder.rglob("*")):
            if not path.is_file():
                continue
            rel_parts = path.relative_to(root).parts
            if any(part in SKIP_SCAN_DIRS for part in rel_parts):
                continue
            lower_name = path.name.lower()
            if any(keyword in lower_name for keyword in WORKFLOW_NAME_KEYWORDS):
                discovered.add(path.relative_to(root).as_posix())

    return sorted(discovered)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Read-only Git branch and SemVer release readiness checker. "
            "Reports branch state, dirty files, diff --check, tags, version files, "
            "CHANGELOG status, and discovered workflow files."
        )
    )
    parser.add_argument(
        "repo",
        nargs="?",
        type=Path,
        default=Path("."),
        help="target Git repository path (default: current directory)",
    )
    parser.add_argument(
        "--target-version",
        metavar="X.Y.Z",
        help="target SemVer release version (without leading 'v')",
    )
    parser.add_argument(
        "--require-synced",
        action="store_true",
        help="treat dirty working tree, version mismatches, and missing CHANGELOG target section as errors",
    )
    parser.add_argument("--json", action="store_true", help="emit structured JSON report")
    parser.add_argument(
        "--strict",
        action="store_true",
        help="exit with status 1 when warnings are present",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    target_path = args.repo.resolve()
    if not target_path.is_dir():
        print(f"FAIL: directory does not exist: {target_path}", file=sys.stderr)
        return 2

    if args.target_version is not None and not SEMVER_RE.fullmatch(args.target_version):
        print(
            f"FAIL: --target-version must be valid SemVer without leading 'v': {args.target_version!r}",
            file=sys.stderr,
        )
        return 2

    top_result = run_git(target_path, "rev-parse", "--show-toplevel")
    if top_result.returncode != 0:
        print(f"FAIL: not inside a Git repository: {target_path}", file=sys.stderr)
        return 2
    repo_root = Path(top_result.stdout.strip()).resolve()

    findings: list[Finding] = []
    sync_severity = "error" if args.require_synced else "warning"

    # 1. 分支状态与同步关系
    head_res = run_git(repo_root, "symbolic-ref", "--quiet", "--short", "HEAD")
    detached = head_res.returncode != 0
    current_branch = "DETACHED" if detached else head_res.stdout.strip()
    if detached:
        findings.append(Finding("warning", "branch", "HEAD is detached"))

    has_dev = branch_exists(repo_root, "dev")
    release_branch = "main" if branch_exists(repo_root, "main") else (
        "master" if branch_exists(repo_root, "master") else None
    )

    upstream_status: dict[str, Any] | None = None
    if not detached:
        up_res = run_git(repo_root, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}")
        if up_res.returncode == 0:
            upstream_name = up_res.stdout.strip()
            counts = get_ahead_behind(repo_root, "HEAD", upstream_name)
            upstream_status = {"upstream": upstream_name, **(counts or {})}

    dev_vs_release: dict[str, int] | None = None
    if has_dev and release_branch is not None:
        dev_vs_release = get_ahead_behind(repo_root, "dev", release_branch)

    # 2. 工作区脏状态与空白字符检查
    status_res = run_git(repo_root, "status", "--porcelain")
    staged_count = 0
    unstaged_count = 0
    untracked_count = 0
    if status_res.returncode == 0:
        for line in status_res.stdout.splitlines():
            if len(line) < 2:
                continue
            x, y = line[0], line[1]
            if x == "?" and y == "?":
                untracked_count += 1
            else:
                if x != " ":
                    staged_count += 1
                if y != " ":
                    unstaged_count += 1
    total_dirty = staged_count + unstaged_count + untracked_count
    if total_dirty > 0:
        findings.append(
            Finding(
                sync_severity,
                "working_tree",
                (
                    f"working tree is not clean "
                    f"(staged={staged_count}, unstaged={unstaged_count}, untracked={untracked_count})"
                ),
            )
        )

    diff_check = run_git(repo_root, "diff", "--check")
    cached_diff_check = run_git(repo_root, "diff", "--cached", "--check")
    whitespace_issues = [
        line.strip()
        for res in (diff_check, cached_diff_check)
        if res.returncode != 0
        for line in (res.stdout.splitlines() or res.stderr.splitlines())
        if line.strip()
    ]
    if whitespace_issues:
        findings.append(
            Finding(
                "warning",
                "whitespace",
                f"git diff --check reported {len(whitespace_issues)} issue(s)",
            )
        )

    # 3. SemVer tag 与待发提交
    tags_res = run_git(repo_root, "tag", "--sort=-v:refname")
    all_tags = [t.strip() for t in tags_res.stdout.splitlines() if t.strip()] if tags_res.returncode == 0 else []
    semver_tags = [t for t in all_tags if TAG_SEMVER_RE.fullmatch(t)]
    latest_tag = semver_tags[0] if semver_tags else None

    if latest_tag is not None:
        log_res = run_git(repo_root, "log", f"{latest_tag}..HEAD", "--oneline")
    else:
        log_res = run_git(repo_root, "log", "--oneline", "-n", str(MAX_COMMITS_LISTED))
    commit_lines = [line.strip() for line in log_res.stdout.splitlines() if line.strip()] if log_res.returncode == 0 else []
    listed_commits = commit_lines[:MAX_COMMITS_LISTED]

    if args.target_version is not None:
        for candidate_tag in (f"v{args.target_version}", args.target_version):
            if candidate_tag in all_tags:
                findings.append(
                    Finding(
                        "error",
                        "tag",
                        f"tag {candidate_tag!r} already exists; published tags are immutable",
                    )
                )

    # 4. 版本清单扫描
    version_entries = scan_version_files(repo_root, findings)
    unique_versions = sorted({entry.version for entry in version_entries})
    if len(unique_versions) > 1:
        findings.append(
            Finding(
                sync_severity,
                "version",
                f"multiple differing versions found across manifests: {', '.join(unique_versions)}",
            )
        )
    if args.target_version is not None and version_entries:
        mismatched = [
            f"{entry.file}:{entry.field}={entry.version}"
            for entry in version_entries
            if entry.version != args.target_version
        ]
        if mismatched:
            findings.append(
                Finding(
                    sync_severity,
                    "version",
                    f"version file(s) not yet updated to {args.target_version}: {', '.join(mismatched)}",
                )
            )

    # 5. CHANGELOG 状态检查（含双语/多语根目录译文）
    changelog = inspect_changelog(repo_root)
    if not changelog["exists"]:
        findings.append(Finding("warning", "changelog", "no root CHANGELOG.md found"))
    elif not changelog["hasUnreleased"]:
        findings.append(Finding("warning", "changelog", f"{changelog['path']} is missing an [Unreleased] section"))

    if args.target_version is not None and changelog["exists"]:
        recorded_versions = {item["version"].lstrip("v") for item in changelog["versions"]}
        if args.target_version not in recorded_versions:
            findings.append(
                Finding(
                    sync_severity,
                    "changelog",
                    f"{changelog['path']} does not yet contain section [{args.target_version}]",
                )
            )

    for translated in changelog["translations"]:
        if not translated["hasUnreleased"]:
            findings.append(
                Finding("warning", "changelog", f"{translated['path']} is missing an [Unreleased] section")
            )
        if args.target_version is not None:
            recorded_versions = {item["version"].lstrip("v") for item in translated["versions"]}
            if args.target_version not in recorded_versions:
                findings.append(
                    Finding(
                        sync_severity,
                        "changelog",
                        f"{translated['path']} does not yet contain section [{args.target_version}]",
                    )
                )

    # 6. 泛化发现仓库既有发版/测试文档、脚本与钩子防护状态（仅只读观测）
    workflow_files = discover_workflow_files(repo_root)
    hooks_info = inspect_hooks(repo_root)

    errors = [item for item in findings if item.severity == "error"]
    warnings = [item for item in findings if item.severity == "warning"]

    report = {
        "repoRoot": repo_root.as_posix(),
        "targetVersion": args.target_version,
        "requireSynced": args.require_synced,
        "branch": {
            "current": current_branch,
            "detached": detached,
            "hasDev": has_dev,
            "releaseBranch": release_branch,
            "upstream": upstream_status,
            "devVsRelease": dev_vs_release,
        },
        "workingTree": {
            "clean": total_dirty == 0,
            "staged": staged_count,
            "unstaged": unstaged_count,
            "untracked": untracked_count,
            "whitespaceIssues": whitespace_issues[:20],
        },
        "tags": {
            "latestSemverTag": latest_tag,
            "totalSemverTags": len(semver_tags),
            "commitsSinceLatestTagCount": len(commit_lines),
            "commitsSinceLatestTag": listed_commits,
        },
        "versionFiles": [asdict(entry) for entry in version_entries],
        "changelog": changelog,
        "hooks": hooks_info,
        "discoveredWorkflowFiles": workflow_files,
        "errorCount": len(errors),
        "warningCount": len(warnings),
        "findings": [asdict(item) for item in findings],
    }

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"Repo: {repo_root.as_posix()}")
        print(
            f"Branch: {current_branch}"
            f" (hasDev={has_dev}, releaseBranch={release_branch or 'none'})"
        )
        if upstream_status:
            print(
                f"Upstream: {upstream_status['upstream']} "
                f"(ahead={upstream_status.get('ahead', '?')}, behind={upstream_status.get('behind', '?')})"
            )
        if dev_vs_release is not None and release_branch is not None:
            print(
                f"dev vs {release_branch}: "
                f"ahead={dev_vs_release['ahead']}, behind={dev_vs_release['behind']}"
            )
        print(
            f"Working tree: {'clean' if total_dirty == 0 else 'dirty'} "
            f"(staged={staged_count}, unstaged={unstaged_count}, untracked={untracked_count})"
        )
        print(
            f"Latest SemVer tag: {latest_tag or 'none'} "
            f"(commits since tag: {len(commit_lines)})"
        )
        if listed_commits:
            for commit in listed_commits:
                print(f"  - {commit}")
            if len(commit_lines) > MAX_COMMITS_LISTED:
                print(f"  ... ({len(commit_lines) - MAX_COMMITS_LISTED} more)")
        if version_entries:
            print("Version files:")
            for entry in version_entries:
                print(f"  - {entry.file} ({entry.field}): {entry.version}")
        else:
            print("Version files: none detected")
        if changelog["exists"]:
            print(
                f"CHANGELOG: {changelog['path']} "
                f"(hasUnreleased={changelog['hasUnreleased']}, "
                f"unreleasedItems={changelog['unreleasedItemCount']}, "
                f"recordedVersions={len(changelog['versions'])})"
            )
        else:
            print("CHANGELOG: missing")
        for translated in changelog["translations"]:
            print(
                f"CHANGELOG (translation): {translated['path']} "
                f"(hasUnreleased={translated['hasUnreleased']}, "
                f"unreleasedItems={translated['unreleasedItemCount']}, "
                f"recordedVersions={len(translated['versions'])})"
            )
        managers_label = ",".join(hooks_info["detectedManagers"]) if hooks_info["detectedManagers"] else "none"
        print(
            f"Hooks: mainCommitGuard={hooks_info['mainCommitGuardDetected']} "
            f"(coreHooksPath={hooks_info['coreHooksPath'] or 'default'}, managers={managers_label})"
        )
        if workflow_files:
            print(f"Discovered workflow files ({len(workflow_files)}):")
            for wf in workflow_files:
                print(f"  - {wf}")
        for item in findings:
            print(f"[{item.severity.upper()}][{item.category}] {item.message}")
        print(f"Summary: {len(errors)} error(s), {len(warnings)} warning(s)")

    if errors or (args.strict and warnings):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
