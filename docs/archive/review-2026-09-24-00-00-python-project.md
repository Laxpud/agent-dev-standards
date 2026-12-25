# python-project 技能审查记录

> 本文从 Vibekits 迁入，保留迁移前设计或审查语境；`pyproject-standard` 技能已退场，当前维护状态见[当前工作](../../TODO.md)。

记录日期：2026-09-24

来源：上轮只读审查。本文仅记录问题，未实施修复。

说明：没有“模型升级使指令失效”的实证；以下问题依据当前指令的范围和交互方式记录。

## A4：所有配置任务套用逐项元数据问答

- 主要类别：六、过度谨慎的请示与审批措辞
- 原文与位置：[`SKILL.md`](https://github.com/Laxpud/my-awesome-vibekits/blob/90348c81ddeddceb989e3ea7a56f6d5fc36ff7df/plugins/python-project/skills/pyproject-standard/SKILL.md.disabled) 第 12-18 行：`MUST follow the flow below`，并要求 `Every prompt to the user must include a "Skip" option`；随后固定询问项目名、描述、作者信息、仓库 URL 和依赖分析。
- 原有目的（推断）：避免猜测项目元数据，让用户确认名称、描述、作者和依赖；在跳过时用占位符保留待补信息。
- 问题：调用流程没有区分创建、审查和局部修改；已有可靠元数据时，仍可能重新询问项目名、作者和地址。跳过后保留占位符的规则也没有区分新模板与有效的现有配置。
- 已有建议方向：按任务意图分支，已有可靠信息直接沿用，只集中询问会实质影响结果的缺失信息。保留用户要求的编辑前确认，不重复确认已授权范围；`Skip` 不应覆盖有效字段。
- 保留边界：保留证据优先、依赖分析和用户要求的编辑前确认；`hatchling`、`uv`、动态版本、许可证和镜像等固定项目契约继续保留。

固定契约和既有规范仍保留：项目的 `hatchling`/`uv` 配置、动态版本路径、外部许可证、Tsinghua index、按需配置可选段，以及基于仓库证据提出配置建议的要求。
