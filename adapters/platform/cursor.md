# Cursor 平台适配

- 安装目录：`~/.cursor/skills/`（legacy 菜单 3 / 手工安装）
- 指令入口：`~/.cursor/AGENTS.md`（M4 待实测）
- 能力：未实测项在 `platforms/cursor/manifest.yml` 标记 unknown；不得记为 PASS
- 降级：无 MCP → 只读 + 本地草稿 + dry-run；无 hooks → skill 末尾校验命令 + CI 兜底；无 subagent → 顺序切换视角
