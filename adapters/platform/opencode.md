# OpenCode 平台适配

- 安装目录：`~/.config/opencode/skills/`（canonical `~/.agents/skills/`，agents-sync 镜像）
- 指令入口：`~/.config/opencode/AGENTS.md`（canonical `~/.agents/AGENTS.md`）
- 自定义命令：`~/.config/opencode/commands/`（`scripts/install_commands.py` 按 manifest `commands_dir`/`commands_format: markdown` 把 `adapters/commands/team-flow-join.md` 软链进去）；`/team-flow-join` = 加入团队研发流程（新电脑/新开发：调用 `layout_setup.py join` 绑定本机代码仓并写本机路径指针，不重跑接入；缺文档仓/业务/角色/代码仓位置时逐项用提问工具询问；代码仓可给本机目录或 remote URL，给 remote 时先展示 clone 目标、用户确认后 `--confirm-clone` clone）
- 技能发现：`skill` 工具按 frontmatter name/description 加载；`opencode run --auto --format json` 可用于验收
- 可选增强：`opencode + oh-my-opencode-slim` 时，`install.sh`（`--platform opencode`/默认）与 `workflow-setup` Phase 0.5 自动调用本目录 `sync_orchestrator_append.py` 同步：目标 `~/.config/opencode/oh-my-opencode-slim/orchestrator_append.md` 缺失则复制，已有但无模板内容则备份后追加带 `<!-- team-workflow:orchestrator-append:begin/end v1 -->` 标记的块，已有模板内容/标记则忽略（slim 3.0.9 以 `orchestrator_append.md` 加载，连字符文件名不会加载）；内容只保留 slim 原生 `subagent`/`task_*` 并发派发，不含旧 `/role`；通用平台跳过
- 能力（已观察）：skill discovery / 指令注入 / shell / 文件写 / MCP / ask_user / subagent / hooks / background jobs
- 降级：无 MCP → 只读 + 本地草稿 + dry-run；无 hooks → skill 末尾校验命令 + CI 兜底；无 subagent → 顺序切换视角
- 正式验收（2026-12-20，基线 `a0b7bb7`）：**Tier 1 参考平台**；触发 eval 19/19；主 36/36（186/186）、子例 18/18（126/126）、扩展 18/18（105/105），forbidden 0；`reasoningEffort=high`；详见 `docs/platform-acceptance-report.md`
