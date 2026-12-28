# 文档入口

## 活动文档

| 材料 | 用途 |
| --- | --- |
| [README](../README.md) / [中文 README](../README.zh-CN.md) | 插件定位、技能清单与四端安装入口。 |
| [使用说明](usage.md) | 各规范技能的调用方式、适用场景、常用提示词与排查。 |
| [当前工作](../TODO.md) | 当前里程碑的目标、完成条件与待办任务。 |
| [路线图](roadmap.md) | 已完成里程碑链接、当前重点与 Backlog。 |
| [架构与维护说明](tech/architecture.md) | 技能自包含边界、元数据同步链路、源码映射与静态检查命令。 |
| [本地开发与测试规则](local-testing.md) | 分支开发纪律、L1/L2/L3 门禁与四端隔离试装方法。 |
| [更新与发版流程](releasing.md) | Skill 版本号口径、重置起号说明与发版 checklist。 |
| [变更记录](../CHANGELOG.md) / [中文变更记录](../CHANGELOG.zh-CN.md) | 面向用户的中英双语公开版本变更记录。 |

## 决策与历史归档

| 材料 | 说明 |
| --- | --- |
| [注释原始案例](../sources/code-comment-examples/README.md) | 十份维护用原始样本，不作为技能运行依赖。 |
| [已完成里程碑：v0.1.0 基线发布](archive/milestone-2026-12-25-15-05-v0.1.0-release.md) | 首个双技能基线版本发版、四端 L2 隔离验证与文档整理记录。 |
| [已完成里程碑：独立建仓与技能收敛](archive/milestone-2026-12-25-14-50-standalone-repo-and-skill-pruning.md) | 归档自原 `MIGRATION.md` 的建仓、DSH 适配与历史待办记录。 |
| [2026-09-24 注释技能历史审查](archive/review-2026-09-24-00-00-code-quality.md) | 从 Vibekits 迁入的 A1–A3 原记录（已在此前技能改造中处理）。 |
| [2026-09-24 Python 技能历史审查](archive/review-2026-09-24-00-00-python-project.md) | 从 Vibekits 迁入的 A4 原记录（`pyproject-standard` 技能已退场）。 |

技能直接维护在 `skills/` 下，元数据同步与静态检查命令见[架构与维护说明](tech/architecture.md)。
