# Agent Dev Standards 维护入口

- 先读 MIGRATION.md 确认建仓后的剩余工作，用户指定任务优先；不自动发布或切换日常安装。
- 插件位于仓库根目录，身份、版本和分发元数据只维护 plugin-catalog.json；各平台 manifest、两端 marketplace 和 DSH patch、locale、技能索引通过 python3 scripts/sync_plugin_metadata.py --write 生成。
- 技能直接维护 skills/；保留技能 ID、调用策略和自身资料，不引用其他仓库的文件。
- 修改对外说明时保持 README.md 和 docs/README.cn.md 对齐；解释性注释使用中文，代码标识符、日志和配置键使用英文。
- 修改后运行 README 中相关的现有检查；未经用户明确要求，不新增测试、不提交、不推送、不使用 subagents。
- 使用说明、历史设计或技能审查先读 [docs/index.md](docs/index.md)；活动状态只维护 MIGRATION.md。

- DSH Host 入口维护在 dsh/index.js，图标维护在 dsh/icon.svg；package.json、cordis.patch.yml、dsh/skills.json 和 dsh/locale/ 为生成物。调用策略来自 SKILL.md；保持按需加载，不自动安装到当前 profile。
