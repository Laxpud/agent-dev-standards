# 接入模板与片段

仅在为仓库新建或补齐分支纪律、变更记录、主分支防护钩子或精简发版说明时按需读取对应小节：

- [AGENTS.md 最小分支与发版提醒红线](#agentsmd-最小分支与发版提醒红线)
- [CHANGELOG.md 最小骨架](#changelogmd-最小骨架)
- [可选：主分支 pre-commit 防护钩子](#可选主分支-pre-commit-防护钩子)
- [按需：精简仓库发版说明](#按需精简仓库发版说明)

## AGENTS.md 最小分支与发版提醒红线

将下列精炼规则合入目标仓库 `AGENTS.md`（若仓库已有类似约束，合并去重而非重复粘贴）：

```markdown
- `dev` 为日常开发分支，大改动或并行实验按需从 `dev` 切特性分支（`feat/*`、`fix/*`、`refactor/*`）或 `git worktree` 完成后合回 `dev`；`main` 仅保留正式发布态，若当前位于 `main`/`master`，修改前先提醒并切回开发分支，未经明确授权不直接编辑。
- 开发期在 `dev`（或特性分支）产生公开或实质改动时，及时追加到 `CHANGELOG.md` 的 `## [Unreleased]` 下，不提前写入正式版本号与发布日期。
- 准备发版、升版本号或合入 `main` 前，主动提醒用户显式调用 `git-release-standard` 执行发版预检与清单（简单仓库可在此顺带写明唯一版本源与检查命令，无需另建发版文档）。
- `git merge`、`git rebase`、`git tag`、`git push`、创建远端 Release 与删除分支须先列出命令与影响范围，获用户明确授权后执行。
```

## CHANGELOG.md 最小骨架

顶部始终保留 `## [Unreleased]` 供开发期随时记录；发版时将其中条目归档为 `## [X.Y.Z] - YYYY-MM-DD`，并在其上方保留空的 `## [Unreleased]`（空子标题无需保留）。单语项目维护单份 `CHANGELOG.md`；已采用双语根 README 的公开项目可在根目录并列维护英文 `CHANGELOG.md` 与中文 `CHANGELOG.zh-CN.md`（顶部加语言切换行，分组按 `Breaking Changes / Added / Changed / Fixed / Removed` ↔ `破坏性变更 / 新增 / 调整 / 修复 / 移除` 对齐）：

```markdown
**English** | [简体中文][zh]

# Changelog

Public user-facing release notes in reverse chronological order.

## [Unreleased]

### Added

- (Append new capabilities or public entry points during development)

### Changed

- (Append behavior, documentation, or configuration changes)

### Fixed

- (Append bug fixes)

[zh]: CHANGELOG.zh-CN.md
```

中文正式页（`CHANGELOG.zh-CN.md`，单语中文项目去掉顶部语言切换行与底部链接定义）：

```markdown
[English][en] | **简体中文**

# 变更记录

面向用户的公开变更记录，按版本倒序排列。

## [Unreleased]

### 新增

- （开发期随时在此追加新增能力或公开入口）

### 调整

- （开发期随时在此追加行为调整、文档或配置变更）

### 修复

- （开发期随时在此追加缺陷修复）

[en]: CHANGELOG.md
```

## 可选：主分支 pre-commit 防护钩子

用于把“禁止直接往 `main`/`master` 提交”升级为确定性拦截。落地前必须先检测既有钩子体系（`git config --get core.hooksPath`、`.husky/`、`.pre-commit-config.yaml`、`lefthook.yml`、`.git/hooks/pre-commit`）：

- **已有钩子框架或自定义钩子**：绝不修改 `core.hooksPath` 或覆盖现有文件，改为输出可合并的检查片段由用户或项目既有流程接入。
- **干净仓库**：经用户明确确认后，创建 `.githooks/pre-commit`、赋予执行权限（`chmod +x .githooks/pre-commit`），并执行 `git config core.hooksPath .githooks` 启用。

```sh
#!/bin/sh
# 拦截直接在 main/master 分支上的提交；放行合并解决冲突提交与显式授权提交。

branch=$(git symbolic-ref --quiet --short HEAD 2>/dev/null) || exit 0
case "$branch" in
  main|master)
    git_dir=$(git rev-parse --git-dir 2>/dev/null) || exit 1
    if [ -f "$git_dir/MERGE_HEAD" ]; then
      exit 0
    fi
    if [ "${ALLOW_MAIN_COMMIT:-0}" = "1" ]; then
      exit 0
    fi
    printf "ERROR: direct commits to '%s' are blocked.\n" "$branch" >&2
    printf "Switch to 'dev' or a feature branch, or re-run with ALLOW_MAIN_COMMIT=1 if explicitly authorized.\n" >&2
    exit 1
    ;;
esac
```

## 按需：精简仓库发版说明

- **简单仓库**：直接把唯一版本源与检查命令写在 `AGENTS.md`，**不另建**发版文档，避免产生两套口径。
- **复杂仓库**（多端构建、多级测试门禁、外部发布或面向外部贡献者）：按仓库习惯建立精简文档（如 `docs/releasing.md` 或 `RELEASING.md`；若仓库存在 `docs/index.md` 则顺手登记入口），**只记录本仓特有的差异项**，不复读通用分支纪律与 SemVer 细则：

```markdown
# 本仓库发版差异说明

通用分支纪律、SemVer 口径与发版预检请显式调用 `git-release-standard`。

- **唯一版本源**：`<填写主版本文件或同步脚本命令>`（不手改派生生成物）
- **发版前检查门禁**：`<填写构建 / 校验 / 测试命令>`
- **发版后额外动作 / 例外**：`<按需填写，无则删除>`
```
