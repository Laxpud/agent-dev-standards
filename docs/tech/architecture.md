# 架构与维护说明

核对基线：`v0.1.0`（已完成 Antigravity 适配、`pyproject-standard` 退场与四端工程校验对齐）。当前任务见 [TODO][todo]，文档总入口见[文档索引][doc-index]。

## 系统上下文与维护链路

本仓库维护面向 Codex、Claude Code、Antigravity 与 DSH 四个客户端的独立插件 `agent-dev-standards`。三项技能分属正交领域、无共用运行时参考文档，因此**直接维护自包含的 `skills/` 目录**；插件身份、版本号与各端分发配置统一由单一权威源 `plugin-catalog.json` 经同步脚本生成。

```mermaid
flowchart LR
  catalog["plugin-catalog.json（身份与版本源）"] -->|读取元数据| sync["scripts/sync_plugin_metadata.py"]
  skills["skills/（三项直接维护的自包含技能）"] -->|提取 frontmatter| sync
  skills -->|静态校验| audit["skills/agent-skill-standard/scripts/audit_skills.py"]
  dshsrc["dsh/index.js 与 dsh/icon.svg"] -->|打包入 npm| pkg["package.json 与 cordis.patch.yml"]

  sync -->|生成| codex[".codex-plugin/ 与 .agents/plugins/"]
  sync -->|生成| claude[".claude-plugin/"]
  sync -->|生成| agy[".antigravity-plugin/"]
  sync -->|生成| pkg
  sync -->|生成| dshgen["dsh/skills.json 与 dsh/locale/"]
```

- **直接维护自包含 `skills/`**：`skills/agent-skill-standard/`、`skills/code-comment-standard/` 与 `skills/git-release-standard/` 各自携带所需 `references/`、`scripts/` 与 `agents/openai.yaml`，无需额外的模板构建步骤；静态校验强制每个技能目录内不含软链接，且相对 Markdown 链接与锚点严格落在各自技能目录内部。
- **非运行时维护资料边界**：[`sources/code-comment-examples/`][comment-examples] 仅保存十份原始注释样本及索引供维护者查阅，不参与插件打包分发，技能运行时禁止引用该目录。
- **元数据单一事实源**：插件 ID、版本、描述、技能声明与四端展示字段集中维护在 [`plugin-catalog.json`][catalog]。[`scripts/sync_plugin_metadata.py`][sync] 结合 `skills/*/SKILL.md` frontmatter，统一产出四端 manifest、两端本地调试 marketplace 与 DSH 生成物。
- **调用策略边界**：显式／隐式触发策略唯一来源是各技能的 `SKILL.md` frontmatter，且必须与对应 `agents/openai.yaml` 的 `policy.allow_implicit_invocation` 一致；[`dsh/index.js`][dsh-entry] 读取 [`dsh/skills.json`][dsh-skills] 按需暴露技能，不放宽调用权限。

## 源码与产物映射

| 路径 | 类别 | 职责 |
| --- | --- | --- |
| [`plugin-catalog.json`][catalog] | 维护源 | 插件身份、版本号、技能清单与四端分发元数据唯一来源。 |
| [`skills/agent-skill-standard/`][skill-ass] | 维护源（直接分发） | Agent Skill 设计与审查规范、`references/design-checklist-and-examples.md`、`agents/openai.yaml` 及零依赖校验脚本 [`audit_skills.py`][audit-skills]。 |
| [`skills/code-comment-standard/`][skill-ccs] | 维护源（直接分发） | 代码注释审查与改写规范、`references/comment-examples.md` 与 `agents/openai.yaml`。 |
| [`skills/git-release-standard/`][skill-grs] | 维护源（直接分发） | Git 分支与 SemVer 发版规范、`references/setup-templates.md`、`references/release-edge-cases.md`、`agents/openai.yaml` 及只读预检脚本 [`check_release_readiness.py`][check-release]。 |
| [`sources/code-comment-examples/`][comment-examples] | 维护资料（不打包） | 7 个正例与 3 个反例的原始代码快照及索引，仅供维护技能时对照。 |
| [`dsh/index.js`][dsh-entry]、[`dsh/icon.svg`][dsh-icon] | 维护源 | DSH Host 插件入口（按需技能 provider）与图标资源（同时作为 Antigravity `logo`）。 |
| [`scripts/sync_plugin_metadata.py`][sync]、[`scripts/plugin_catalog.py`][catalog-py]、[`scripts/dsh_metadata.py`][dsh-meta] | 同步与契约脚本 | 读取 catalog、校验技能目录与 `agents/openai.yaml` 策略一致性，生成／检查四端 manifest、marketplace 与 DSH 配置。 |
| [`scripts/local_test.py`][local-test-py]、[`scripts/check_codex_install.py`][check-codex]、[`scripts/check_markdown_links.py`][check-links] | 校验脚本 | L1 静态与契约门禁、四端 L2 隔离试装、自助 `dev-install`/`dev-remove` 与链接检查。 |
| `.codex-plugin/`、`.agents/plugins/`、`.claude-plugin/`、`.antigravity-plugin/` | 生成物（不手改） | Codex、Claude Code、Antigravity 的 manifest 与本地调试 marketplace，由 `sync_plugin_metadata.py --write` 生成。 |
| `package.json`、`cordis.patch.yml`、`dsh/skills.json`、`dsh/locale/` | 生成物（不手改） | DSH npm 包清单、Cordis patch、技能索引与中英文展示资源，由 `sync_plugin_metadata.py --write` 生成。 |

## 本地开发、检查与发版

前提：Python 3.10+；如需执行完整 DSH / Antigravity 校验，还需本机可用的 `node`、`npm` 与 `agy` CLI（缺失工具时 `local_test.py` 标为 `SKIP`）。

- **同步元数据**：修改 `plugin-catalog.json` 或技能 frontmatter 后运行 `python3 scripts/sync_plugin_metadata.py --write`。
- **一键 L1 静态与契约检查**（推荐）：
  ```bash
  python3 scripts/local_test.py l1
  ```
- **等价单项检查命令**（从仓库根目录执行）：
  ```bash
  python3 scripts/sync_plugin_metadata.py
  python3 scripts/check_codex_install.py --all
  python3 scripts/check_markdown_links.py
  python3 skills/agent-skill-standard/scripts/audit_skills.py skills --strict
  node --check dsh/index.js
  npm pack --dry-run --ignore-scripts
  agy plugin validate .
  ```
- **隔离试装与发版**：四端隔离测试、`-dev` 自用安装与分支纪律见[本地开发与隔离测试规则][local-testing]；版本重置起号与发版步骤见[更新与发版流程][releasing]。

[todo]: ../../TODO.md
[doc-index]: ../index.md
[catalog]: ../../plugin-catalog.json
[skill-ass]: ../../skills/agent-skill-standard
[skill-ccs]: ../../skills/code-comment-standard
[skill-grs]: ../../skills/git-release-standard
[check-release]: ../../skills/git-release-standard/scripts/check_release_readiness.py
[audit-skills]: ../../skills/agent-skill-standard/scripts/audit_skills.py
[comment-examples]: ../../sources/code-comment-examples/README.md
[dsh-entry]: ../../dsh/index.js
[dsh-icon]: ../../dsh/icon.svg
[dsh-skills]: ../../dsh/skills.json
[sync]: ../../scripts/sync_plugin_metadata.py
[catalog-py]: ../../scripts/plugin_catalog.py
[dsh-meta]: ../../scripts/dsh_metadata.py
[local-test-py]: ../../scripts/local_test.py
[check-codex]: ../../scripts/check_codex_install.py
[check-links]: ../../scripts/check_markdown_links.py
[local-testing]: ../local-testing.md
[releasing]: ../releasing.md
