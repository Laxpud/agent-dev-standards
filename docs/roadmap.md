# 路线图

## 已完成里程碑

- [v0.1.0 基线发布][m2]
- [独立建仓、DSH 适配与历史待办归档][m1]

## 当前里程碑

当前无进行中的里程碑，入口见 [TODO][current]。

## Backlog

### DSH 与 Antigravity 桌面 UI 视觉验收（按需）

价值：在实机桌面端目视核对 DSH Web（`dev-web`）与 Antigravity 的插件图标、中英文展示文案及 `suggestedPrompts` 卡片渲染（命令行 L2 隔离安装已通过）。
触发时机：首次调整 `dsh/icon.svg`、`dsh/locale/`、`suggestedPrompts` 或需在桌面端实机确认展示效果时执行。

### `agent-skill-standard` 审查与行为回归评测集

价值：在修订 `SKILL.md` 措辞或升级模型时，客观核验是否存在触发失准（误触发普通文档／代码注释任务）、漏报跨目录链接越界或违反减法审查边界等行为退化。
初步思路：基于若干最小 Fixture 技能目录，结合 `audit_skills.py` 确定性校验与人工抽检清单做发版前回归。

### 后续开发规范技能扩展

价值：按真实高频开发痛点审慎评估是否引入新的独立开发规范技能（遵循“高复用、明确触发边界、优先脚本化确定性规则”原则，避免为低频或强项目绑定模板增设技能）。

[m2]: archive/milestone-2026-12-25-15-05-v0.1.0-release.md
[m1]: archive/milestone-2026-12-25-14-50-standalone-repo-and-skill-pruning.md
[current]: ../TODO.md
