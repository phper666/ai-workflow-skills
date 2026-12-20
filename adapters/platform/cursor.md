# Cursor 平台适配

- 安装目录：`~/.cursor/skills/`（`agents-sync` 已加入逐 skill symlink mirror；legacy 菜单 3 / 手工安装仍可用）
- 指令入口：`~/.cursor/AGENTS.md`（M4 待实测；当前 agents-sync 只同步 skills mirror，未建指令 symlink）
- 本地 CLI：`cursor-agent` **2026.12.15-99da7c2**（2026-12-20 登录账号 `562405704@qq.com`）
- 模型/额度限制（2026-12-20 实测）：
  - 当前为 Free 账号：`--model` 仅 `auto` 可用，无法固定到 OpenCode Go `deepseek-v4.1-flash`（Free 无 `deepseek-v41-flash-1017-*` 权限）；
  - 触发 eval 首次运行部分完成 **15/19**（should_trigger 10/14，should_not_trigger 5/5），失败原因包括：
    - `git-commit-001` 加载了 `caveman-commit`（重叠 skill 错选，而非 `phper666-git-commit`）；
    - `template-qitem-001` exit 1 `Error: [unavailable]`；
    - `comment-envelope-001`、`feishu-comment-001` exit 1 `ActionRequiredError: You've hit your usage limit...`；
  - 该结果受额度/模型不匹配污染，**不作为 Tier 验证证据**；需额度恢复或付费账号后复测，且因不能固定同模型不能进入同模型等价比较组（最高 Tier 2）。
- 无头验收调用（供复测）：
  ```bash
  cursor-agent -p --output-format stream-json --model auto --force --trust -- "<prompt>"
  ```
  事件流 `type=tool_call, subtype=started` 中读取 `.../<skill>/SKILL.md` 路径判定触发（Cursor 无独立 skill 工具）。
- 能力：未实测项在 `platforms/cursor/manifest.yml` 标记 unknown；不得记为 PASS
- 降级：无 MCP → 只读 + 本地草稿 + dry-run；无 hooks → skill 末尾校验命令 + CI 兜底；无 subagent → 顺序切换视角
