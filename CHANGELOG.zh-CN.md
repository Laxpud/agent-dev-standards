[English](CHANGELOG.md) | **简体中文**

# 变更记录

面向用户的公开变更记录，按版本倒序排列。

## [Unreleased]

## [0.2.1] - 2026-12-28

### 新增

- 为 `git-release-standard` 补充双语变更记录支持（`CHANGELOG.md` 与 `CHANGELOG.zh-CN.md`），涵盖双语同步规则、骨架模板，并在 `check_release_readiness.py` 中自动校验根目录译文变更记录的 `[Unreleased]` 与目标版本节同步状态。

## [0.2.0] - 2026-12-27

### 新增

- 新增 `git-release-standard` 技能（仅显式调用），规范 `main` / `dev` 分支纪律、`CHANGELOG.md` 的 `## [Unreleased]` 持续记录、`AGENTS.md` 发版提醒与 SemVer 发版流程，支持可选主分支 `pre-commit` 防护钩子，并内置零依赖只读预检脚本 `check_release_readiness.py`（含钩子状态观测）。

### 修复

- 修复 `scripts/sync_plugin_metadata.py --set-version` 在重写 `plugin-catalog.json` 后未刷新已选插件对象、导致部分平台 manifest 与 `package.json` 未同步升号的问题。

## [0.1.0] - 2026-12-25

### 新增

- 新增 `agent-skill-standard` 技能（允许自动触发），用于设计、编写、审查与重构 Agent Skill，并内置零依赖校验脚本 `audit_skills.py`（检查 frontmatter、显式／隐式调用策略与 `agents/openai.yaml` 一致性、技能内相对链接与标题锚点及目录边界）。
- 支持 Antigravity 原生插件安装（由 `plugin-catalog.json` 生成 `.antigravity-plugin/plugin.json`）与 DSH 插件安装（按需技能 provider 与中英文展示资源）。
- 引入 `scripts/local_test.py` 一键本地开发与四端隔离测试助手（支持 `doctor`、`l1`、`l2`、`dev-install`、`dev-remove`），并补齐仓库工程文档体系（使用说明、架构与维护说明、本地开发与测试规则、更新与发版流程、路线图与 `TODO.md`）。

### 调整

- 面向独立插件首个基线版本，将预发布版本号由历史过渡号 `1.2.0` 重置为 `0.1.0`。
- 调整 `platforms.dsh.engine` 兼容声明为 `*`，并精修 `code-comment-standard` 入口表述及清理 `sources/code-comment-examples/README.md` 中的本机绝对路径。
- 统一仓库文档与治理约定：根目录新增 `README.zh-CN.md`（取代 `docs/README.cn.md`），`CLAUDE.md` 改为单行 `@AGENTS.md` 引入，原 `MIGRATION.md` 与 `docs/reviews/` 归档至 `docs/archive/`。

### 移除

- 退场 `pyproject-standard` 技能，聚焦高复用、通用性更强的 Agent Skill 规范与代码注释规范。
