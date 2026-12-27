# 开发规范技能使用说明

适用范围：`agent-dev-standards` 当前包含的三项技能（`agent-skill-standard`、`code-comment-standard` 与 `git-release-standard`），适用于 Codex、Claude Code、Antigravity 与 DSH。开始前请先完成[安装说明][install-zh]（英文见 [README][install-en]）。

下文示例采用 Codex 的 `$agent-dev-standards:<skill>` 显式调用写法；在 Claude Code、Antigravity 或 DSH 中使用各自客户端对应的技能调用方式或直接点名技能名即可。

## 设计、审查或重构 Agent Skill

适用：`agent-skill-standard` 允许隐式调用（`disable-model-invocation: false`），在设计、编写、审查或重构 Agent Skill（`SKILL.md`、`references/`、模板、脚本与触发边界）时可自动参与，也可显式指定。编辑普通项目文档、代码注释或业务配置时不会触发。

```text
使用 $agent-dev-standards:agent-skill-standard 审查 skills/ 下的技能触发边界、渐进披露分层与提示词信噪比；只给审查报告，不直接改文件。
```

结果：

- **只审查**：按四层定位、触发与排除边界、单向依赖闭包与减法审查给出具体位置、问题类别与局部改写示例；未获授权不直接修改文件。
- **新建或重构**：按授权范围修改技能文件，保持原有技能 ID 与有效契约；涉及变更调用策略（自动触发 ↔ 仅显式调用）时先确认。
- **确定性校验**：环境可用 Python 时，可运行内置零依赖脚本 [`audit_skills.py`][audit-script] 一次性检查 frontmatter、`agents/openai.yaml` 策略一致性、相对链接与标题锚点、目录越界和软链接：

```bash
python3 skills/agent-skill-standard/scripts/audit_skills.py skills --strict
```

## 审查、补全或改写代码注释

适用：`code-comment-standard` 配置为仅显式调用（`disable-model-invocation: true`），避免在普通编码问答中额外占用上下文。特别适合算法、数值计算与多步骤管线代码的流程注释、数据约定与接口契约梳理。

| 使用场景 | 可直接使用的提示词 |
| --- | --- |
| 只查阅读障碍，先不改代码 | 使用 $agent-dev-standards:code-comment-standard 审查 `src/solver.py` 的注释与 docstring，指出阻碍理解流程、数据含义或公式对应的位置；只审查，不修改。 |
| 授权补全与改写流程注释 | 使用 $agent-dev-standards:code-comment-standard 补全并改写 `src/pipeline.py` 的步骤注释与关键参数说明，保持可执行代码行为不变。 |
| 梳理公共接口与数据约定 | 使用 $agent-dev-standards:code-comment-standard 补充本模块公共 API 的输入输出、单位、shape 与调用限制说明。 |

结果：

- 仅修改授权范围内的注释与说明性 docstring，不改动可执行代码逻辑；保留工具解析的指令注释与运行时依赖的 docstring 契约。
- 优先按读者需要交代对象、动作、结果与数据约定，不为每个符号机械套满模板字段，也不自动为普通业务文件批量加文件头。

## 建立 Git 分支与发版规范 / 准备发版

适用：`git-release-standard` 配置为仅显式调用（`disable-model-invocation: true`），采用“项目接入建规 + 每次发版预检准备”双模式。日常“改代码前不碰 `main`、实质改动随时记入 `## [Unreleased]`、准备发版时提醒调用 `git-release-standard`”由接入时写入目标仓库 `AGENTS.md` 的常驻红线（及可选 `pre-commit` 防护钩子）兜底。

| 使用场景 | 可直接使用的提示词 |
| --- | --- |
| 为仓库建立分支与发版规范 | 使用 $agent-dev-standards:git-release-standard 为当前仓库建立 `main`/`dev` 分支纪律、`AGENTS.md` 发版提醒与 `CHANGELOG.md` 骨架，并检查是否适合启用主分支 `pre-commit` 防护钩子；先给草案，确认后再写入。 |
| 发版前只读预检与 SemVer 评估 | 使用 $agent-dev-standards:git-release-standard 对当前仓库执行发版预检，结合上一 tag 至今的改动评估建议版本号；暂不修改文件。 |
| 按仓库门禁准备正式发版清单 | 使用 $agent-dev-standards:git-release-standard 准备发布 `0.2.0`：同步唯一版本源、归档 `CHANGELOG.md`、运行仓库校验门禁，并列出待我确认的合并/打 tag/推送命令。 |

确定性只读预检：环境可用 Python 时，可运行内置零依赖脚本 [`check_release_readiness.py`][check-release-script] 一次性核对分支状态、脏工作区、空白字符问题、最新 tag 与待发提交、版本清单、`CHANGELOG.md` 以及主分支防护钩子状态：

```bash
python3 skills/git-release-standard/scripts/check_release_readiness.py .
```

## 技能未出现或行为不符

- **找不到技能**：先确认对应客户端已安装并启用 `agent-dev-standards`，再新开会话。
- **曾安装过历史 `1.2.0` 版本或找不到 `pyproject-standard`**：`0.1.0` 已退场 `pyproject-standard` 并重置预发布版本号；旧版客户端不会按 SemVer 自动覆盖降号，需先卸载旧版再重新安装 `0.1.0`。
- **`code-comment-standard` 或 `git-release-standard` 没有自动触发**：两项技能均刻意配置为仅显式调用，需在提示词中点名调用。
- **审查顺手改了文件或改写偏离预期**：明确写清“只审查，不修改”或指定目标文件范围；若出现规则违背，保留提示词与输出片段以便后续迭代校准。

## 进一步阅读

[README][readme-en] · [中文 README][readme-zh] · [架构与维护说明][arch] · [文档入口][doc-index]

[install-en]: ../README.md#installation
[install-zh]: ../README.zh-CN.md#安装
[readme-en]: ../README.md
[readme-zh]: ../README.zh-CN.md
[audit-script]: ../skills/agent-skill-standard/scripts/audit_skills.py
[check-release-script]: ../skills/git-release-standard/scripts/check_release_readiness.py
[arch]: tech/architecture.md
[doc-index]: index.md
