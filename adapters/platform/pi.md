# Pi Coding Agent（pi）平台适配

- 平台包：`@earendil-works/pi-coding-agent`（npm，bin `pi`；本地已验证 **1.10.0**）
- 安装/发现：
  - Pi 原生支持 Agent Skills 位置 `~/.agents/skills/`（canonical；同时支持 `<agent-dir>/skills` = `~/.pi/agent/skills` 和项目 `.agents/skills/`）；`agents-sync` 体系下无需 skills mirror；
  - 用户指令文件：`<agent-dir>/AGENTS.md` = `~/.pi/agent/AGENTS.md`（`agent-dir` 默认 `~/.pi/agent`，可用 `PI_CODING_AGENT_DIR` 覆盖）；`agents-sync`（仓库内置 `scripts/agents-sync`，可选）已支持 `~/.pi/agent/AGENTS.md` → `~/.agents/AGENTS.md` 的 symlink，**Pi 1.10.0 实测可加载**；
  - `install.sh --platform pi`：默认调用仓库内置 `scripts/agents-sync`，写 canonical `~/.agents/AGENTS.md` 并由其建 `~/.pi/agent/AGENTS.md` symlink（无内置脚本且无外部 agents-sync、或显式 `AGENTS_SYNC_BIN=none` 时走 legacy 写实体 `~/.pi/agent/AGENTS.md`）；新环境自动在 `~/.local/bin/agents-sync` 建仓库脚本软链（已有不同内容不覆盖）；两种模式都会把 `platforms/pi/APPEND_SYSTEM.md` 复制到 `~/.pi/agent/APPEND_SYSTEM.md`（已有不同内容时保留原文件并提示手动合并）；
  - 路由提示：`~/.pi/agent/APPEND_SYSTEM.md` 要求匹配 skill 描述时先用 `read` 读取 `SKILL.md` 再回答/执行（Pi 无独立 skill 工具，仅列出可用 skills）。
- 本地模型配置（2026-12-19）：
  - `~/.pi/agent/auth.json`：`opencode-go` 的 `api_key`（不入库；可 `pi auth login opencode-go --api-key` 交互写入；本机 0600）；
  - `~/.pi/agent/models.json`：provider `opencode-go`，`baseUrl: https://opencode.ai/inference/go/v1`，`api: openai-completions`，请求头 `x-opencode-session`；模型展示名 **`dsv4.1flash-1214`** 映射 API model id `deepseek-v4.1-flash`（OpenCode Go 提供 DeepSeek V4.1 Flash 1214；`canonical_id: deepseek/deepseek-v4.1-flash-1214`）；
  - `~/.pi/agent/settings.json`：验证配置 `{"defaultThinkingLevel":"high"}`；`install.sh --platform pi` 在缺失 `defaultThinkingLevel` 时安全合并写入 `high`（保留其他设置字段；已有不同值/非对象/解析失败时保留原文件并提示，不覆盖用户设置）。
- 无头验收调用：
  ```bash
  pi --print --mode json --no-session --approve \
    --provider opencode-go --model dsv4.1flash-1214 "<prompt>"
  ```
  `--model` 可按展示名 `dsv4.1flash-1214` 匹配；JSONL 事件流（session/agent_start/turn_*/message_*/tool_execution_*/agent_end）。
- 能力矩阵（Pi 1.10.0 实测）：
  - 已验证：skill 发现（`~/.agents/skills`）、AGENTS.md 注入（`~/.pi/agent/AGENTS.md` symlink/实体均可）、shell/bash、read/write/edit 文件工具、显式 `--print` 调用；
  - `mcp: true`：内置 MCP（stdio/HTTP）；隔离 agent-dir + 本地 stdio echo server `pi mcp list --json` 连接成功，`pi --print --mode json` 实际调用 `mcp__cap_echo__echo` 返回 `ECHO:ping`；
  - `hooks: true`：扩展事件钩子（`pi.on("session_start" / "tool_call" ...)`）；扩展文件实测记录 `session_start mode=json hasUI=false` 与 `tool_call=bash`；
  - `ask_user: true`（仅交互式扩展 UI）：扩展 `ctx.ui.input/select/confirm` 在 TUI/RPC 可用，RPC 实测发出 `extension_ui_request method=input`；无内置 ask 工具，`--print`/`--mode json` 下 `ctx.hasUI=false`；
  - `subagent: false`（无内置子 agent 工具；仅随包示例扩展 `examples/extensions/subagent/`，默认未安装；按 fallback `no_subagent` 顺序切换视角）；
  - `background_jobs: false`（无内置后台任务/`run_in_background` 工具；扩展可自行实现；按降级路径处理）；
  - 降级遵循平台 manifest 6 项 fallback（无 MCP 只读/本地草稿/dry-run；无 hooks 末尾校验 + CI；无子 agent 顺序切换视角；缺工具记未验证风险不阻断）。
- 实测（2026-12-19，pi 1.10.0 / model `dsv4.1flash-1214`）：
  - T1：`tests/test_install.py` 通过（含 `--platform pi` legacy 实体、agents-sync symlink、APPEND_SYSTEM 保护/卸载、隔离 HOME）；`test_d1_layout.py`/`test_t4_degradation.py` 通过；
  - 触发 eval：调优前三次 15/19、17/19、15/19；当前 symlink 配置（agents-sync + `APPEND_SYSTEM.md` 路由提示 + `defaultThinkingLevel=high`）连续三次 **19/19、19/19、19/19**（should_trigger 14/14、should_not_trigger 5/5；`evals/trigger-eval/results/pi.json`、`pi-run2.json`、`pi-run3.json`）；v23 全局路由模板后最终复测 **19/19**（`results/pi-routed.json`；`consensus-slug-001` 触发后 240s 超时）；
  - 基线复跑（`a0b7bb7`，2026-12-20）：主场景 12×3 **36/36 PASS（186/186）**、子例 **18/18**（126/126）、扩展 **18/18**（105/105），forbidden 0；触发 eval **19/19**（`consensus-slug-001` 加载后 240s 超时）；与 opencode 同模型/同 high 参数进入正式同模型等价组（Tier 1），见 `docs/platform-acceptance-report.md`；
  - conformance 全量：主场景 12×3 **36/36 PASS（186/186 断言）**、子例 6×3 **18/18 PASS（126/126 断言）**、扩展 6×3 **18/18 PASS（105/105 断言）**，forbidden 0；冒烟 S01/S02/S05/S07/S09 5/5 亦保留（`conformance/results-pi-smoke/`、`RESULTS-pi-smoke.md`）；
  - 四平台对比：完整三套件主场景/扩展 verdict/硬断言一致（子例仅 Claude Code S11-gh401 r3 报告遗漏导致 1 差异）；扩展 S13–S18 verdict/硬断言/语义 18/18 一致；旧 18 场景语义快照 verdict/硬断言 18/18 一致、语义 14/18 精确一致（差异 S02/S04/S06/S06-freeze，见报告）；详见 `conformance/RESULTS-consistency.md`、`RESULTS-semantic-consistency.md`
  - 结论：达 **Tier 2 候选**（完整 12×3+子例+扩展通过；与 opencode/dsh 的跨平台一致性对比由结构化汇总与语义快照覆盖）；未改主分支，不宣称正式 Tier 1/完全等价。
