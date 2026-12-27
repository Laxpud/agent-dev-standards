**English** | [简体中文](README.zh-CN.md)

# Agent Dev Standards

Development standards and review practices for AI coding agents, covering Agent Skill design, structured code comment audits, and Git branch/SemVer release workflows.

This repository maintains the standalone plugin `agent-dev-standards` for Codex, Claude Code, Antigravity, and DSH.

## Skills

- [agent-skill-standard](skills/agent-skill-standard/SKILL.md): Lightweight skill (allows implicit invocation) for designing, authoring, reviewing, or refactoring Agent Skills, with a bundled zero-dependency `audit_skills.py` validator.
- [code-comment-standard](skills/code-comment-standard/SKILL.md): Explicit-only skill for reviewing, completing, and rewriting code comments, docstrings, and interface contracts—especially suited to algorithmic, numerical, and multi-step pipeline code. Raw historical comment samples remain in [sources/code-comment-examples](sources/code-comment-examples/README.md) as maintainer reference material only.
- [git-release-standard](skills/git-release-standard/SKILL.md): Explicit-only skill for setting up `main`/`dev` branch rules (with optional `pre-commit` guard hook and `AGENTS.md` release reminder), maintaining `CHANGELOG.md` (`Unreleased`), and running SemVer release readiness checks with a bundled zero-dependency `check_release_readiness.py` script.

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

Antigravity, in a terminal:

~~~bash
agy plugin install https://github.com/Laxpud/agent-dev-standards
~~~

Or install the standalone skills directly with `npx skills`:

~~~bash
# Stable release (default main branch, or pin a release tag)
npx skills add Laxpud/agent-dev-standards
npx skills add Laxpud/agent-dev-standards#vX.Y.Z

# Development version (dev branch; use #dev rather than @dev)
npx skills add Laxpud/agent-dev-standards#dev
~~~

Installing stable and `dev` in the same scope overwrites the same skill names; use separate scopes (for example `-g` vs. project-level) or `--rename` for a single skill if you need both.

## Next Steps

After enabling the plugin, start a new session:

- Ask the agent to design, review, or refactor an Agent Skill; `agent-skill-standard` can participate automatically or be invoked explicitly.
- Invoke `code-comment-standard` explicitly when you want to audit, complete, or rewrite comments and docstrings on specific files or functions (for example, in Codex: `$agent-dev-standards:code-comment-standard`).
- Invoke `git-release-standard` explicitly when setting up branch/release conventions or preparing a SemVer release (for example, in Codex: `$agent-dev-standards:git-release-standard`).

For task-oriented prompts, invocation boundaries, and troubleshooting, see the [usage guide](docs/usage.md).

## Documentation

- [Usage guide](docs/usage.md)
- [Documentation index](docs/index.md)
- [Current work](TODO.md) · [Roadmap](docs/roadmap.md)
- [Changelog](CHANGELOG.md)

## Contributing

Issues, real-world usage feedback, and pull requests are welcome. For repository architecture, metadata sync commands, and verification workflows, see [architecture & maintenance](docs/tech/architecture.md), [local development & isolated testing](docs/local-testing.md), and the [release workflow](docs/releasing.md).

## License

[MIT](LICENSE)
