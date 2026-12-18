# Claude Code 平台适配

- 安装目录：`~/.claude/skills/`（agents-sync 镜像或 legacy 菜单 2）
- 指令入口：`~/.claude/CLAUDE.md`（symlink 到 canonical `~/.agents/AGENTS.md`）
- 平台接入：官方 plugin marketplace / 本地 skills 目录（M3 候选平台待实测）
- 能力：未实测项在 `platforms/claude-code/manifest.yml` 标记 unknown；不得记为 PASS
- 降级：无 MCP → 只读 + 本地草稿 + dry-run；无 hooks → skill 末尾校验命令 + CI 兜底；无 subagent → 顺序切换视角
