# Agent Dev Standards

[English](../README.md)

基于个人偏好的 AI 编程代理开发规范与实践。

本仓库维护面向 Codex、Claude Code 和 DSH 的独立插件 `agent-dev-standards`。

## 技能

- [agent-skill-standard](../skills/agent-skill-standard/SKILL.md)
- [code-comment-standard](../skills/code-comment-standard/SKILL.md)
- [pyproject-standard](../skills/pyproject-standard/SKILL.md)

当前技能涵盖 Agent Skill 设计与审查、注释审查与 pyproject 配置，Python 技能的调用名为 agent-dev-standards:pyproject-standard。[注释原始案例](../sources/code-comment-examples/README.md)只供维护时参考。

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

## 维护

从[文档入口](index.md)查看使用说明、设计和审查资料。

plugin-catalog.json 是元数据维护入口；Codex／Claude manifest、独立调试 marketplace 和 DSH manifest、patch、locale、技能索引均由脚本生成，指向本仓库根目录。链接检查要求目录已初始化 Git；从本目录运行检查：

~~~bash
python3 scripts/sync_plugin_metadata.py --write
python3 scripts/sync_plugin_metadata.py
python3 scripts/check_codex_install.py --all
python3 scripts/check_markdown_links.py
node --check dsh/index.js
npm pack --dry-run --ignore-scripts
~~~

## 许可证

[MIT](../LICENSE)
