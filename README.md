# Agent Dev Standards

[简体中文](docs/README.cn.md)

Development standards and practices for AI coding agents, tailored to personal preferences.

This repository maintains the standalone plugin `agent-dev-standards` for Codex, Claude Code, and DSH.

## Skills

- [agent-skill-standard](skills/agent-skill-standard/SKILL.md)
- [code-comment-standard](skills/code-comment-standard/SKILL.md)
- [pyproject-standard](skills/pyproject-standard/SKILL.md)

The current skills cover Agent Skill design and review, comment review, and pyproject configuration. The Python skill is addressed as agent-dev-standards:pyproject-standard. Original comment examples remain [maintenance material](sources/code-comment-examples/README.md).

## Installation

Install from `Laxpud/agent-dev-standards` using the commands below.

Codex, in a terminal:

~~~bash
codex plugin marketplace add Laxpud/agent-dev-standards
~~~

Then open the plugin picker and install `agent-dev-standards`:

~~~text
/plugins
~~~

Claude Code, in the client input area:

~~~text
/plugin marketplace add Laxpud/agent-dev-standards
/plugin install agent-dev-standards@laxpud-agent-dev-standards
~~~

DSH, in a terminal; replace `<profile>` with your profile name:

~~~bash
dsh plugin --profile <profile> add github:Laxpud/agent-dev-standards
~~~

## Maintenance

See the [documentation index](docs/index.md) for usage, design, and review material.

plugin-catalog.json is the metadata source. Generated Codex/Claude manifests, local authoring marketplaces, and DSH manifest, patch, locales, and skill index point to this repository root. Run these commands from this directory; the link checker requires an initialized Git repository:

~~~bash
python3 scripts/sync_plugin_metadata.py --write
python3 scripts/sync_plugin_metadata.py
python3 scripts/check_codex_install.py --all
python3 scripts/check_markdown_links.py
node --check dsh/index.js
npm pack --dry-run --ignore-scripts
~~~

## License

[MIT](LICENSE)
