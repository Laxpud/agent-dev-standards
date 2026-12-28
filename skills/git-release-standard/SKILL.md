---
name: git-release-standard
description: "仅在用户显式调用时，为仓库建立 Git 分支与 SemVer 发版规范，或按标准流程执行发版预检、版本号同步、CHANGELOG 归档与发版准备（不用于日常功能开发、CI/CD 流水线搭建或特定平台的打包试装）。"
disable-model-invocation: true
---

# Git 分支与发版规范

用于为仓库建立轻量、可回退的分支纪律与版本发布流程，或在发版时完成只读预检、版本号同步、变更记录归档与发布命令准备。

## 确定任务边界

- **接入或规范化**：分析仓库现有分支、版本文件、钩子体系与文档，写入或对齐 `AGENTS.md` 常驻红线（含准备发版时提醒显式调用 `git-release-standard`）、`CHANGELOG.md` 及可选的主分支 `pre-commit` 防护钩子；简单仓库直接把唯一版本源与检查命令写在 `AGENTS.md` 即可，仅当仓库存在复杂多步骤发布流程或需面向外部贡献者说明时，再新建或精简独立发版文档（只记录本仓特有命令与例外，不复读通用规范）；未获编辑授权时仅输出草案。
- **准备或执行发版**：运行只读预检、结合实际 diff 判定 SemVer 级别、更新版本号与 `CHANGELOG.md`、执行仓库现有检查，并输出待确认的合并/打 tag/推送命令清单。
- 若目标仓库已有发版/测试文档、发布配置或版本同步脚本，优先发现并遵循仓库既有流程与命令，不强行覆盖。

## 安全红线与审批边界

- **分支前移检查**：修改源码、文档或版本文件前先核对当前分支；若当前停留在 `main`/`master`，先提醒并切回 `dev` 或特性分支，未经明确授权不直接在主分支编辑。
- **高风险 Git 动作硬停**：`git merge`、`git rebase`、`git tag`、`git push`、创建远端 Release 与删除分支，一律先列出完整命令与影响范围，获用户明确授权后再执行。
- **钩子配置边界**：配置 `git config core.hooksPath` 或写入/修改 Git 钩子前，先检测仓库既有钩子体系（`core.hooksPath`、`.husky/`、`.pre-commit-config.yaml`、`.git/hooks/pre-commit`），绝不覆盖已有钩子，并获用户明确确认后再修改配置或文件。
- **Tag 不可变**：已推送到远端的 `vX.Y.Z` tag 禁止删除重打或强推覆盖；修复已发布缺陷时改发下一个 Patch 版本。

## 分支开发纪律

默认统一采用 `main` + `dev` + 按需特性分支 / `git worktree` 规范（若目标仓库已有其他成熟团队分支约定，沿用其既有约定，不强行迁移）：

- **`main` 只保留正式发布态**：对外稳定版、不可变 `vX.Y.Z` tag 及外部引用只指向 `main`；仅经过验证的改动才合入 `main`。
- **`dev` 为日常开发分支**：日常迭代、文案打磨与持续验证在 `dev` 进行；大改动或并行实验按需从 `dev` 拉临时分支（`feat/*`、`fix/*`、`refactor/*`）或独立 `git worktree`，完成后合回 `dev`。
- **发版后回同步 `dev`**：将 `dev` 合入 `main` 并打 tag 后，把 `main` 的发版提交同步回 `dev`（如 `git checkout dev && git merge --ff-only main` 或常规 merge），避免双分支长期分叉。

日常“改代码前不碰 `main`、改动随时记入 `Unreleased`、准备发版时提醒调用 `git-release-standard`”属于常驻约束，应写入目标仓库 `AGENTS.md`，并可按需配合本地 `pre-commit` 钩子做硬拦截，不依赖本技能自动触发。

## 版本与 CHANGELOG 规则

- **单一版本源优先**：先识别仓库是否已有版本同步脚本或主版本清单；存在同步脚本时只改主源并执行脚本，不手改派生生成物。
- **SemVer 口径**：
  - **Patch（`x.y.Z`）**：缺陷修复、文档/文案修订、内部重构（不改对外接口、命令或默认契约）。
  - **Minor（`x.Y.0`）**：向后兼容的新功能、新选项、新脚本或新平台适配。
  - **Major（`X.0.0`）**：破坏性变更（入口更名/移除、调用策略或数据契约变更）；`0.x` 阶段可在 Minor 承载破坏性调整，但须在 `CHANGELOG.md` 显式标出。
- **随时记入 `Unreleased`**：开发期只要在 `dev`（或特性分支）产生公开或实质改动，就及时追加到 `CHANGELOG.md` 的 `## [Unreleased]` 下，不提前写死正式版本号与发布日期、不提前打 tag；发版时将 `## [Unreleased]` 归档为 `## [X.Y.Z] - YYYY-MM-DD`，并保留空的 `## [Unreleased]` 供下一轮开发记录。
- **双语 CHANGELOG 同步**：若公开项目在根目录并列维护中英双语变更记录（`CHANGELOG.md` 与 `CHANGELOG.zh-CN.md`），开发期追加 `Unreleased` 与发版归档时同步更新两份文件并保持版本号、日期与公开事实一致（已有单语历史不擅自拆分）；发 GitHub Release 时可按偏好采用中英同页或英文正文加中文链接。

## 发版工作流

按存在真实依赖的顺序推进：

1. **只读预检**：环境有 Python 时优先运行内置[发版预检脚本](scripts/check_release_readiness.py)（如 `python3 scripts/check_release_readiness.py .`；确认目标号后追加 `--target-version X.Y.Z`），核对当前分支、工作区干净度、空白字符问题、上一 tag 至今的变更提交、已发现的仓库发布/测试文件、版本文件与 `CHANGELOG.md` 状态；无 Python 时用等价 `git` 命令核对。
2. **定号与更新维护源**：依据上一 tag 至今的实际 diff 确认 Patch/Minor/Major，更新版本号主源并运行仓库同步/构建脚本，将 `## [Unreleased]` 归档为目标版本节。
3. **运行仓库门禁**：执行仓库既有的构建、静态校验与测试命令（不跳过失败项；缺失可选工具时如实记录 `SKIP`，发版前提醒补跑）。若使用预检脚本做发版前终检，可加 `--target-version X.Y.Z --require-synced` 确认版本文件与 `CHANGELOG.md` 已对齐。
4. **输出待授权发布清单**：向用户汇报变动摘要与检查结果，列出待确认的发布命令顺序：提交发版变更 → 合并至 `main` → 打不可变 `vX.Y.Z` tag → 推送 `main` 与 tag（按需建 Release）→ 切回 `dev` 同步 `main` 发版提交。

## 按需查阅参考

- 为仓库新建或补齐 `AGENTS.md` 分支红线、发版说明、`CHANGELOG.md` 骨架或主分支 `pre-commit` 防护钩子时，阅读 [接入模板与片段](references/setup-templates.md)。
- 遇到 `0.x` 起号/重置、生产 `hotfix` 回合 `dev`、多版本文件联动或误发版补救时，阅读 [特殊发版场景处理](references/release-edge-cases.md)。

## 复核与交付

- 接入交付说明新增或修改的文件路径、是否需要独立发版文档的判断、已发现的仓库既有发布工具与钩子状态，以及写入 `AGENTS.md` 的常驻红线摘要。
- 发版交付说明上一版本 → 目标版本及 SemVer 依据、已更新的版本文件与 `CHANGELOG.md`、实际运行的检查命令与结果，以及待用户授权的合并/打 tag/推送命令清单。
