# DeepSeek Harness（dsh-harness）平台适配

- 安装/发现：直接读取 canonical `~/.agents/skills/`；指令入口 `~/.dsh/AGENTS.md`（symlink 到 `~/.agents/AGENTS.md`）
- 无头验收：`dsh --profile headless --patch <模型 provider patch> --json "<prompt>"`
- 已验证版本：0.3.0-rc.3（模型 `deepseek-v4.1-flash`）
- 能力：skill discovery / 指令注入 / shell / 文件写 / ask_user；MCP/subagent/hooks/background_jobs 未验证（标记 unknown）
- 降级：无 MCP → 只读 + 本地草稿 + dry-run；无 hooks → skill 末尾校验命令 + CI 兜底；无 subagent → 顺序切换视角
- 历史全量证据：T2 19/19；主 36/36（186/186）、子例 18/18（126/126）、扩展 18/18（105/105）；基线证据审计与 `reasoningEffort=max`/unknown 能力限制见 `docs/platform-acceptance-report.md`（Tier 2 候选，不入同参数等价组）
