**English** | [简体中文](CHANGELOG.zh-CN.md)

# Changelog

Public user-facing release notes in reverse chronological order.

## [Unreleased]

## [0.2.1] - 2026-12-28

### Added

- Support bilingual changelogs (`CHANGELOG.md` + `CHANGELOG.zh-CN.md`) in `git-release-standard`, including sync rules, template snippets, and automatic sync checks for translated root changelogs in `check_release_readiness.py`.

## [0.2.0] - 2026-12-27

### Added

- Add the `git-release-standard` skill (explicit-only) covering `main` / `dev` branch discipline, continuous `## [Unreleased]` tracking in `CHANGELOG.md`, `AGENTS.md` release reminders, and SemVer release workflows, with an optional main-branch `pre-commit` guard hook and a bundled zero-dependency read-only preflight script `check_release_readiness.py` (including hook status inspection).

### Fixed

- Fix `scripts/sync_plugin_metadata.py --set-version` not refreshing the selected plugin object after rewriting `plugin-catalog.json`, which left some platform manifests and `package.json` on the previous version.

## [0.1.0] - 2026-12-25

### Added

- Add the `agent-skill-standard` skill (allows implicit invocation) for designing, authoring, reviewing, and refactoring Agent Skills, bundled with the zero-dependency audit script `audit_skills.py` (checking frontmatter, explicit/implicit invocation parity with `agents/openai.yaml`, relative links, heading anchors, and directory boundaries).
- Add native Antigravity plugin support (`.antigravity-plugin/plugin.json` generated from `plugin-catalog.json`) and DSH plugin installation (on-demand skill provider with English and Chinese display metadata).
- Introduce `scripts/local_test.py` as a one-command local development and four-platform isolated testing helper (`doctor`, `l1`, `l2`, `dev-install`, `dev-remove`), along with repository engineering documentation (usage guide, architecture & maintenance, local testing rules, release workflow, roadmap, and `TODO.md`).

### Changed

- Reset the pre-release version from transitional `1.2.0` to `0.1.0` for the first baseline release of the standalone plugin.
- Set `platforms.dsh.engine` compatibility to `*`, refine `code-comment-standard` entry wording, and remove local absolute paths from `sources/code-comment-examples/README.md`.
- Align repository documentation and governance conventions: add root `README.zh-CN.md` (replacing `docs/README.cn.md`), switch `CLAUDE.md` to a single-line `@AGENTS.md` import, and archive the former `MIGRATION.md` and `docs/reviews/` under `docs/archive/`.

### Removed

- Retire the `pyproject-standard` skill to focus on high-reuse, general-purpose Agent Skill and code comment standards.
