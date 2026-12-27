# 接入模板与片段

仅在为仓库新建或补齐分支纪律、变更记录与发版说明时按需读取对应小节：

- [AGENTS.md 最小分支与变更记录红线片段](#agentsmd-最小分支与变更记录红线片段)
- [CHANGELOG.md 最小骨架](#changelogmd-最小骨架)
- [发版说明最小骨架](#发版说明最小骨架)

## AGENTS.md 最小分支与变更记录红线片段

将下列精炼规则合入目标仓库 `AGENTS.md`（若仓库已有类似约束，合并去重而非重复粘贴）：

```markdown
- `dev` 为日常开发分支，大改动或并行实验按需从 `dev` 切特性分支（`feat/*`、`fix/*`、`refactor/*`）或 `git worktree` 完成后合回 `dev`；`main` 仅保留正式发布态，若当前位于 `main`/`master`，修改前先提醒并切回开发分支，未经明确授权不直接编辑。
- 开发期在 `dev`（或特性分支）产生公开或实质改动时，及时追加到 `CHANGELOG.md` 的 `## [Unreleased]` 下，不提前写入正式版本号与发布日期。
- `git merge`、`git rebase`、`git tag`、`git push`、创建远端 Release 与删除分支须先列出命令与影响范围，获用户明确授权后执行。
```

## CHANGELOG.md 最小骨架

顶部始终保留 `## [Unreleased]` 供开发期随时记录；发版时将其中条目归档为 `## [X.Y.Z] - YYYY-MM-DD`，并在其上方保留空的 `## [Unreleased]`（空子标题无需保留）：

```markdown
# Changelog

面向用户的公开变更记录，按版本倒序排列。

## [Unreleased]

### 新增

- （开发期随时在此追加新增能力或公开入口）

### 调整

- （开发期随时在此追加行为调整、文档或配置变更）

### 修复

- （开发期随时在此追加缺陷修复）
```

## 发版说明最小骨架

文件落位沿用目标仓库习惯（如 `docs/releasing.md` 或根目录 `RELEASING.md`）；若仓库已有发布说明则增量补齐，不另建重复文档：

```markdown
# 更新与发版流程

## 分支纪律

- `main` 仅保留正式发布态与不可变 `vX.Y.Z` tag。
- `dev` 为日常开发分支；大改动按需拉 `feat/*`、`fix/*`、`refactor/*` 或独立 `git worktree`，完成后合回 `dev`。
- 发版合并至 `main` 并打 tag 后，将 `main` 发版提交同步回 `dev` 避免分叉。

## SemVer 口径

| 级别 | 版本变化 | 适用改动 |
| --- | --- | --- |
| Patch | `x.y.Z` | 缺陷修复、文案/文档修订、内部重构 |
| Minor | `x.Y.0` | 向后兼容的新功能、选项、脚本或平台适配 |
| Major | `X.0.0` | 破坏性变更（`0.x` 可在 Minor 承载，但须显式标出） |

## 发版 Checklist

1. 更新唯一版本源（`<填写版本文件或同步脚本>`），不手改派生生成物。
2. 将 `CHANGELOG.md` 的 `## [Unreleased]` 归档为 `## [X.Y.Z] - YYYY-MM-DD`，并保留空的 `## [Unreleased]`。
3. 运行仓库检查门禁（`<填写构建/校验/测试命令>`），确保全部通过。
4. 合并 `dev` 至 `main`，打不可变 `vX.Y.Z` tag 并推送（按需创建 Release）。
5. 切回 `dev` 同步 `main` 的发版提交（如 `git checkout dev && git merge --ff-only main`）。
```
