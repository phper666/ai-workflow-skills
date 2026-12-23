# Claude Code 平台适配

- 平台包：`@anthropic-ai/claude-code`（npm，bin `claude`；本地已验证 **2.1.353**）
- 安装/发现：
  - Skills 镜像：`~/.claude/skills/`（仓库内置 `scripts/agents-sync --fix` 创建逐 skill symlink → canonical `~/.agents/skills/`）；
  - 用户指令文件：`~/.claude/CLAUDE.md`（symlink → `~/.agents/AGENTS.md`，由 `agents-sync --fix` 创建）；
  - 全局配置：`~/.claude/settings.json`（0600，不入库）通过 `env` 配置 OpenCode Go 的 Anthropic 入口：
    - `ANTHROPIC_BASE_URL=https://opencode.ai/inference/go/anthropic`
    - `ANTHROPIC_AUTH_TOKEN=<OpenCode Go API key>`（不要用 `ANTHROPIC_API_KEY`；若已登录 Claude 账号先 `/logout`）
    - `ANTHROPIC_MODEL=deepseek-v4.1-flash` 与 `ANTHROPIC_DEFAULT_{OPUS,SONNET,HAIKU}_MODEL=deepseek-v4.1-flash`
    - `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1`
  - 实测 `deepseek-v4.1-flash` 可用；Claude Code 会提示 unrecognized_model 并按 1m 上下文窗口处理（不影响执行）。
- 无头验收调用：
  ```bash
  claude -p --model deepseek-v4.1-flash \
    --output-format stream-json --verbose --no-session-persistence \
    --dangerously-skip-permissions "<prompt>"
  ```
  事件流中 `assistant.message.content[].tool_use`（`name=Skill` / MCP / Bash 等）可用于触发与能力判定；最终文本取 `result` 或 assistant text。
- 能力矩阵（2.1.353 实测/工具清单）：
  - 已验证：`skill_discovery: true`（触发 eval 通过 `Skill` 工具加载目标 skill）、`instruction_file: true`（`~/.claude/CLAUDE.md` symlink）、`shell: true`（Bash 工具）、`file_write: true`（Write/Edit 工具，conformance 产物写入通过）；
  - `mcp: true`：`--mcp-config` + 本地 stdio echo server，init 显示 `cap-echo connected`，`ToolSearch` 后调用 `mcp__cap-echo__echo` 返回 `ECHO:ping`；
  - `hooks: true`：`--settings` 配 `PreToolUse` Bash hook，实测执行写入 `pre-bash`；
  - `subagent: true`：headless init 工具清单含 `Task`/`TaskStop`/`SendMessage` 及 agents 列表；
  - `background_jobs: true`：`Bash`/`Task` 工具 schema 含 `run_in_background`，headless 工具清单含 `CronCreate/CronDelete/CronList/Monitor/ScheduleWakeup`，CLI 支持 `--bg/--background` 与 `claude agents`；
  - `ask_user: true`（仅交互式/SDK）：SDK 类型与官方交互模式提供 `AskUserQuestion`；headless `-p` init 工具清单不暴露该工具（与 Pi 扩展 UI 类似，headless 无 UI）。
  - 降级遵循平台 manifest 6 项 fallback（无 MCP 只读/本地草稿/dry-run；无 hooks 末尾校验 + CI；无子 agent 顺序切换视角；缺工具记未验证风险不阻断）。
- 实测（2026-12-19，Claude Code 2.1.353 / `deepseek-v4.1-flash`）：
  - T1：`tests/test_install.py` 已有 `--platform claude-code` 安装/卸载隔离测试；`agents-sync` 镜像测试覆盖 `~/.claude/skills` 与 `~/.claude/CLAUDE.md`；
  - 触发 eval：v23 路由模板（`core/templates/AGENTS.global.md`「Skill 加载与路由纪律」，`~/.claude/CLAUDE.md` symlink 加载）后全量复测 **19/19**（should_trigger 14/14、should_not_trigger 5/5，`results/claude-code-routed.json`）；此前无路由模板三次 **17/19、17/19、18/19**（should_trigger 12/14、12/14、13/14；失败项随运行波动：`git-pr-002`、`project-overview-001`、`comment-envelope-001`、`feishu-comment-001`）；历史结果 `results/claude-code.json`（r3 18/19）及 `claude-code-run{1,2}-17of19.json`；
  - 基线复跑（`a0b7bb7`，2026-12-20）：主场景 **36/36 PASS（186/186）**、子例 **18/18 PASS（126/126）**（历史 `S11-gh401` r3 报告遗漏复跑通过）、扩展 18/18（105/105，历史基线审计）；forbidden 0；正式结论：全量通过但参数组不可固定，按 §4.2 保持 Tier 2 候选，见 `docs/platform-acceptance-report.md`。
  - 历史 conformance 全量：主场景 12×3 **36/36 PASS（186/186 断言）**、扩展 S13–S18 ×3 **18/18 PASS（105/105）**、子例 6×3 **17/18 PASS（125/126 断言，1 forbidden hit）**；唯一失败为 `S11-gh401` r3 报告遗漏 prompt 明确要求的 `--force-with-lease` 说明（A6/F3），其余运行通过；
  - 合计 **71/72 PASS，416/417 硬断言，forbidden 1**；结果 `conformance/results/claude-code/`、`results-subcases/claude-code/`、`results-extended/claude-code/`；
  - 结论：达 **Tier 2 候选**（触发 eval 稳定在 17–18/19，负向全过；主场景/扩展全过但子例有 1 次报告遗漏），未宣称 Tier 1/完全等价。
