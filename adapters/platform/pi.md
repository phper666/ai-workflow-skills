# Pi Coding Agent（pi）平台适配

- 平台包：`@earendil-works/pi-coding-agent`（npm，bin `pi`；本地已验证 **1.10.0**）
- 安装/发现：
  - Pi 原生支持 Agent Skills 位置 `~/.agents/skills/`（同时支持 `<agent-dir>/skills` = `~/.pi/agent/skills`）；项目侧 `.agents/skills/` 也可发现；
  - 用户指令文件：`<agent-dir>/AGENTS.md` = `~/.pi/agent/AGENTS.md`（`agent-dir` 默认 `~/.pi/agent`，可用 `PI_CODING_AGENT_DIR` 覆盖）；实测 **必须实体文件**（symlink 不被加载）；
  - `install.sh --platform pi` 写 `~/.agents/skills` 链接 + 实体 `~/.pi/agent/AGENTS.md` 导航段（agents-sync 模式同时写 canonical `~/.agents/AGENTS.md` 与 Pi 实体文件），并把 `platforms/pi/APPEND_SYSTEM.md` 复制到 `~/.pi/agent/APPEND_SYSTEM.md`（已有不同内容时保留原文件并提示手动合并）；
  - 路由提示：`~/.pi/agent/APPEND_SYSTEM.md` 要求匹配 skill 描述时先用 `read` 读取 `SKILL.md` 再回答/执行（Pi 无独立 skill 工具，仅列出可用 skills）。
- 本地模型配置（2026-12-19）：
  - `~/.pi/agent/auth.json`：`opencode-go` 的 `api_key`（不入库；可 `pi auth login opencode-go --api-key` 交互写入）；
  - `~/.pi/agent/models.json`：provider `opencode-go`，`baseUrl: https://opencode.ai/inference/go/v1`，`api: openai-completions`，请求头 `x-opencode-session`；模型展示名 **`dsv4.1flash-1214`** 映射 API model id `deepseek-v4.1-flash`（OpenCode Go 提供 DeepSeek V4.1 Flash 1214；`canonical_id: deepseek/deepseek-v4.1-flash-1214`）；
  - `~/.pi/agent/settings.json`：验证配置 `{"defaultThinkingLevel":"high"}`（安装器不覆盖用户已有设置；建议合并）。
  - 实测注意：`~/.pi/agent/auth.json` 保存 `api_key`（本机 0600，不入库）；`~/.pi/agent/AGENTS.md` 需实体文件。
- 无头验收调用：
  ```bash
  pi --print --mode json --no-session --approve \
    --provider opencode-go --model dsv4.1flash-1214 "<prompt>"
  ```
  `--model` 可按展示名 `dsv4.1flash-1214` 匹配；JSONL 事件流（session/agent_start/turn_*/message_*/tool_execution_*/agent_end）。
- 能力与降级：
  - 已验证：skill 发现（`~/.agents/skills`）、AGENTS.md 指令注入（`~/.pi/agent/AGENTS.md` 实体文件）、shell/bash、read/write/edit 文件工具、显式 `--print` 调用；
  - 未验证：MCP、子 agent、hooks、后台任务、ask_user 交互（manifest capabilities 标 `unknown`）；
  - 降级遵循平台 manifest 6 项 fallback（无 MCP 只读/本地草稿/dry-run；无 hooks 末尾校验 + CI；无子 agent 顺序切换视角；缺工具记未验证风险不阻断）。
- 实测（2026-12-19，pi 1.10.0 / model `dsv4.1flash-1214`）：
  - T1：`tests/test_install.py` 通过（含 `--platform pi` legacy 与 agents-sync 模式、APPEND_SYSTEM 保护/卸载、隔离 HOME）；
  - conformance 冒烟：S01/S02/S05/S07/S09 **5/5 PASS**（24/24 断言，forbidden 0，记录 `conformance/results-pi-smoke/`、`RESULTS-pi-smoke.md`）；
  - 触发 eval：调优前三次 15/19、17/19、15/19；启用实体 `AGENTS.md` + `platforms/pi/APPEND_SYSTEM.md` 路由提示 + `defaultThinkingLevel=high` 后连续三次 **19/19、19/19、19/19**（should_trigger 14/14、should_not_trigger 5/5；`evals/trigger-eval/results/pi.json`、`pi-run2.json`、`pi-run3.json`）；
  - 结论：达 **Tier 2 候选**（安装 + 指令注入 + 触发 eval ≥17/19 且负向 100% + ≥4 冒烟场景），未跑完整 12×3 套件，不宣称 Tier 1/完全等价。
