[English](README.md) | **简体中文**

# Agent Dev Standards

面向 AI 编程代理的开发规范与审查实践，涵盖 Agent Skill 设计审查、代码注释深度梳理与 Git 分支/发版规范。

本仓库维护面向 Codex、Claude Code、Antigravity 和 DSH 的独立插件 `agent-dev-standards`。

## 技能

- [agent-skill-standard](skills/agent-skill-standard/SKILL.md)：允许隐式调用的轻量技能，用于设计、编写、审查或重构 Agent Skill，内置零依赖校验脚本 `audit_skills.py`。
- [code-comment-standard](skills/code-comment-standard/SKILL.md)：仅显式调用的专项技能，用于审查、补全与改写代码注释、docstring 及接口契约说明，尤其擅长算法、数值计算与多步骤管线代码的流程注释梳理。[注释原始案例](sources/code-comment-examples/README.md)仅作维护参考，不作为技能运行依赖。
- [git-release-standard](skills/git-release-standard/SKILL.md)：仅显式调用的专项技能，用于建立 `main`/`dev` 分支纪律（支持可选主分支 `pre-commit` 防护钩子与 `AGENTS.md` 发版提醒）、`CHANGELOG.md` 的 `Unreleased` 持续记录与 SemVer 发版流程，内置零依赖只读预检脚本 `check_release_readiness.py`。

## 安装

使用下方命令从 `Laxpud/agent-dev-standards` 安装。

在终端添加 Codex marketplace：

~~~bash
codex plugin marketplace add Laxpud/agent-dev-standards
~~~

在 Codex 输入区打开列表，安装 `agent-dev-standards`：

~~~text
/plugins
~~~

在 Claude Code 输入区依次执行：

~~~text
/plugin marketplace add Laxpud/agent-dev-standards
/plugin install agent-dev-standards@laxpud-agent-dev-standards
~~~

在终端安装 DSH 插件，将 `<profile>` 替换为使用的 profile 名称：

~~~bash
dsh plugin --profile <profile> add github:Laxpud/agent-dev-standards
~~~

在终端安装 Antigravity 插件：

~~~bash
agy plugin install https://github.com/Laxpud/agent-dev-standards
~~~

也可以通过 `npx skills` 直接安装独立技能：

~~~bash
# 正式版（默认跟踪 main 分支，或通过 #vX.Y.Z 锁定发版 tag）
npx skills add Laxpud/agent-dev-standards
npx skills add Laxpud/agent-dev-standards#vX.Y.Z

# 开发版（跟踪 dev 分支；指定分支须用 #dev 而非 @dev）
npx skills add Laxpud/agent-dev-standards#dev
~~~

正式版与开发版使用相同技能名，在同一作用域先后安装会直接覆盖；如需并存，请区分作用域（如全局 `-g` 与项目级）或对单个技能使用 `--rename`。

## 接下来怎么用

安装并启用插件后，新开会话即可使用：

- 直接要求设计、审查或重构某个 Agent Skill，`agent-skill-standard` 可自动参与或显式指定。
- 需要对特定文件或函数审查、补全或改写注释与 docstring 时，显式调用 `code-comment-standard`（例如在 Codex 中使用 `$agent-dev-standards:code-comment-standard`）。
- 需要为仓库建立分支与发版规范，或执行发版预检、版本号同步与 `CHANGELOG.md` 归档时，显式调用 `git-release-standard`（例如在 Codex 中使用 `$agent-dev-standards:git-release-standard`）。

常用提示词、调用边界与排查见[使用说明](docs/usage.md)。

## 更多文档

- [使用说明](docs/usage.md)
- [文档入口](docs/index.md)
- [当前工作](TODO.md) · [路线图](docs/roadmap.md)
- [变更记录](CHANGELOG.zh-CN.md)

## 参与贡献

欢迎反馈实际使用场景，也欢迎提交代码或改进文档。本仓库的目录边界、元数据同步、校验命令与发版规则见[架构与维护说明](docs/tech/architecture.md)、[本地开发与隔离测试规则](docs/local-testing.md)与[更新与发版流程](docs/releasing.md)。

## 许可证

[MIT](LICENSE)
