# OpenCode 平台适配

- 安装目录：`~/.config/opencode/skills/`（canonical `~/.agents/skills/`，agents-sync 镜像）
- 指令入口：`~/.config/opencode/AGENTS.md`（canonical `~/.agents/AGENTS.md`）
- 技能发现：`skill` 工具按 frontmatter name/description 加载；`opencode run --auto --format json` 可用于验收
- 可选增强：`opencode + oh-my-opencode-slim` 时，按需把 `orchestrator-append.md`（本目录）复制到 `~/.config/opencode/oh-my-opencode-slim/`；通用平台跳过
- 能力（已观察）：skill discovery / 指令注入 / shell / 文件写 / MCP / ask_user / subagent / hooks / background jobs
- 降级：无 MCP → 只读 + 本地草稿 + dry-run；无 hooks → skill 末尾校验命令 + CI 兜底；无 subagent → 顺序切换视角
