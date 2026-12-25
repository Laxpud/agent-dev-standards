# Agent Dev Standards 迁移后待办

> 归档自原 `MIGRATION.md` 历史记录（2026-12-25 归档，同步完成 `pyproject-standard` 退场、Antigravity 适配与文档治理对齐）；当前活动任务见 [TODO](../../TODO.md)，后续安排见[路线图](../roadmap.md)。

- 已整体移入独立目录并保留隐藏文件，初始化本地 Git，默认分支为 `main`；两技能及元数据已合并，暂定版本 `1.2.0` 待发布前确认，Python 技能改用 `agent-dev-standards:pyproject-standard`。
- 已创建公开 GitHub 仓库 `Laxpud/agent-dev-standards`，核对元数据中的仓库地址，并设置仓库描述、Topics 和功能选项。
- 保留十份注释原始案例及其来源，作为维护资料，不作为技能运行依赖。
- [ ] 处理 `pyproject-standard` 无条件重复询问元数据的问题；沿用已有可靠信息，只集中询问会实质影响结果的缺失信息，保留用户要求的编辑前确认和既有配置契约。原记录见 [A4 审查](review-2026-09-24-00-00-python-project.md)，本次清理不改技能行为。
- Vibekits 两端市场已引用本独立仓库；正式发布版本、两端客户端安装与实际执行仍需核对，旧插件安装由用户在各客户端移除。
- [x] 从 Vibekits 迁入注释与 Python 技能历史审查，入口见 [docs/index.md](../index.md)；A1–A3 已在此前技能改造中处理，A4 保持未完成。

- [x] 已增加 DSH bundle、保留调用策略的按需技能 provider、中英文展示资源及自包含分发入口；安装入口见 [README](../../README.md)。
- [x] 本轮通过元数据同步、原有安装文件检查、Markdown 链接、JavaScript 语法与模块导入、SVG XML、npm 打包清单和 diff 空白检查；这些检查不证明 DSH 实际挂载。
- [ ] DSH 实际安装、挂载、显式／自动调用、卸载与图标渲染待授权验证；本轮仅修改仓库，不切换当前 profile。
- [x] 已新增 `agent-skill-standard` 技能（允许自动触发）并将预发布版本号回退至 `0.1.0`，同步更新元数据与双语 README。
