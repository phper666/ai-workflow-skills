# 平台支持矩阵

> 更新日期：2026-12-29（矩阵实测结论沿用 2026-12-20 验收基线：19 条稳定触发 eval / 12 主场景；最新 eval 状态见 `evals/README.md`：触发用例 41 条覆盖 15 个 skill（历史 39 条基线有效 39/39 + 新增 2 条单跑 2/2 PASS），行为场景 37 个（2026-12-29 全量基线 37/37 PASS、327/327 断言））；等级定义与通过标准见 `docs/团队AI研发工作流-平台一致性与验收标准.md` §3/§6。M0–M2 已完成（T0 一致性由 `scripts/validate-docs-consistency.py` + CI 保证；D1 试点报告见 `docs/d1-pilot-report.md`；27 平台 manifest/能力矩阵已建立）；当前处于 M3/M4 扩展与补测：新增平台默认 Tier 3（仅 registry/安装映射，未实测），Cline / Gemini CLI / Kimi Code CLI / Qwen Code 已实测但保持 Tier 2 候选（配置与证据见各适配器文档）；正式 Tier 1/等价验收结论见 `docs/platform-acceptance-report.md`（opencode/pi Tier 1）。

## 平台状态

| 平台 id | 显示名 | 支持等级 | 安装映射 | 已验证证据 | 未验证 / 限制 |
|:--|:--|:--|:--|:--|:--|
| `aider-desk` | AiderDesk | Tier 3（未验证） | manifest-driven `--platform aider-desk`；skills_dir `~/.aider-desk/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `amp` | Amp | Tier 3（未验证） | manifest-driven `--platform amp`；skills_dir `~/.agents/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `antigravity` | Antigravity | Tier 3（未验证） | manifest-driven `--platform antigravity`；skills_dir `~/.gemini/config/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `claude-code` | Claude Code | Tier 2 候选 | manifest-driven `--platform claude-code` / 内置 agents-sync mirror `~/.claude/skills` + `~/.claude/CLAUDE.md` symlink | 本地 **2.1.353**；OpenCode Go Anthropic 入口 + `deepseek-v4.1-flash`；T1 安装/镜像测试通过；v23 后触发 eval **19/19**（14/14，5/5；历史无路由 17/19、17/19、18/19）；基线 `a0b7bb7` conformance 主 **36/36**（186/186）、子例 **18/18**（126/126，历史 S11-gh401 r3 失败已复跑通过）、扩展 **18/18**（105/105），forbidden 0 | 参数组无法与参考固定（未暴露 reasoningEffort 等），按 §4.2 不入同模型等价组、最高 Tier 2；MCP/hooks 实测；ask_user 仅交互式/SDK（headless `-p` 不暴露 AskUserQuestion）；auth token 不入库 |
| `cline` | Cline | Tier 2 候选 | manifest-driven `--platform cline`；通用 `~/.agents/skills` + `~/.agents/AGENTS.md` | 本地 **3.0.77**；内置 `opencode-go` provider + `deepseek-v4.1-flash`（`cline auth`，自动注入 `x-opencode-session`）；触发 eval **19/19**（14/14，5/5；`feishu-comment-001` exit=1，低并发复测 exit=0）；基线 `a0b7bb7` 正式主场景 12×3 **36/36**（186/186 断言，forbidden 0，avg 108.2s）；历史冒烟 5/5 | 未测能力 mcp/ask_user/subagent/hooks/background_jobs（manifest `unknown`）；参数组未固定；不宣称 Tier 1/等价 |
| `codebuddy` | CodeBuddy | Tier 3（未验证） | manifest-driven `--platform codebuddy`；skills_dir `~/.codebuddy/skills`；commands_dir `~/.codebuddy/commands` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `codex` | Codex | Tier 3（未验证） | manifest-driven `--platform codex`；skills_dir `~/.codex/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `command-code` | Command Code | Tier 3（未验证） | manifest-driven `--platform command-code`；skills_dir `~/.agents/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `continue` | Continue | Tier 3（未验证） | manifest-driven `--platform continue`；skills_dir `~/.continue/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `crush` | Crush | Tier 3（未验证） | manifest-driven `--platform crush`；skills_dir `~/.agents/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `cursor` | Cursor | Tier 3（未验证/额度受限） | manifest-driven `--platform cursor` + agents-sync mirror `~/.cursor/skills`；legacy menu 3 / manual | CLI **2026.12.15-99da7c2** 已安装并登录；Free 仅 `auto` 可用，无法固定 `deepseek-v4.1-flash`；触发 eval 部分完成 **15/19**（should_trigger 10/14、negative 5/5；`ActionRequiredError: usage limit`、`caveman-commit` 错选）——无效证据 | 不能进同模型等价组；需额度恢复或付费账号；`~/.cursor/AGENTS.md` 指令入口未验证；能力 unknown |
| `droid` | Droid | Tier 3（未验证） | manifest-driven `--platform droid`；skills_dir `~/.agents/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `dsh-harness` | DeepSeek Harness | Tier 2（候选） | agents-sync canonical `~/.agents/skills` + `~/.dsh/AGENTS.md` symlink | 本地 dsh **0.3.0-rc.3**；T2 触发 eval **19/19**（2026-12-18）；conformance 主 12×3 **36/36**（186/186）、子例 **18/18**（126/126）、扩展 **18/18**（105/105），forbidden 0（历史基线 7819885/97fbea5/2cd98a8，行为核心未改） | MCP/subagent/hooks/background_jobs 未验证（manifest `unknown`）；`reasoningEffort=max` 与参考 `high` 参数组不可固定，按 §4.2 不入同模型等价组；部分触发用例执行超时 |
| `gemini-cli` | Gemini CLI | Tier 2 候选 | manifest-driven `--platform gemini-cli` / agents-sync mirror `~/.gemini/skills` + `~/.gemini/GEMINI.md` symlink | 本地 **0.74.1**；OpenCode Go Gemini 入口（`GOOGLE_GEMINI_BASE_URL=https://opencode.ai/inference/go/google` + `GOOGLE_API_KEY`/`GEMINI_API_KEY` + `deepseek-v4.1-flash` + `GEMINI_CLI_CUSTOM_HEADERS=x-opencode-session`；`settings.json` auth=gemini-api-key）；触发 eval **19/19**（负向 5/5；`feishu-comment-001` 240s 超时，低并发复测 exit=0 308.5s）；基线 `a0b7bb7` 正式主场景 12×3 **36/36**（186/186 断言，forbidden 0，avg 206.6s） | 依赖环境变量 session header 与本地 auth 设置；执行较慢风险（S05 单次 783s）；未测能力 mcp/ask_user/subagent/hooks/background_jobs；不宣称 Tier 1/等价 |
| `github-copilot` | GitHub Copilot | Tier 3（未验证） | manifest-driven `--platform github-copilot`；skills_dir `~/.agents/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `goose` | Goose | Tier 3（未验证） | manifest-driven `--platform goose`；skills_dir `~/.agents/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `kimi-code-cli` | Kimi Code CLI | Tier 2 候选 | manifest-driven `--platform kimi-code-cli`；通用 `~/.agents/skills` + `~/.agents/AGENTS.md` | 本地 **2.10.1**；`~/.kimi-code/config.toml` 自定义 OpenCode Go OpenAI provider + `customHeaders x-opencode-session`；触发 eval 路由前 **17/19** → v23 后 **19/19**（14/14，5/5；`consensus-slug-001` 超时后低并发复测 exit=0）；基线 `a0b7bb7` 正式主场景 12×3 **36/36**（186/186 断言，forbidden 0，avg 66.0s）；历史冒烟 5/5 | 需 `OPENCODE_GO_API_KEY` 与 customHeaders；未测能力 mcp/ask_user/subagent/hooks/background_jobs；参数组未固定；不宣称 Tier 1/等价 |
| `kiro-cli` | Kiro CLI | Tier 3（未验证） | manifest-driven `--platform kiro-cli`；skills_dir `~/.kiro/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `openclaw` | OpenClaw | Tier 3（未验证） | manifest-driven `--platform openclaw`；skills_dir `~/.openclaw/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `opencode` | OpenCode | **Tier 1**（参考平台） | agents-sync mirror + legacy 默认 `~/.config/opencode/skills` | 本地 **v2.6.4**；T0/T1 测试通过；v23 路由模板后基线触发 eval **19/19**（14/14，5/5；`results/opencode-baseline.json`，2 用例加载后超时）；基线 `a0b7bb7` conformance 主 **36/36**（186/186）、子例 **18/18**（126/126）、扩展 **18/18**（105/105），forbidden 0 | 参数组 reasoningEffort high；能力声明 9 项全验证；正式同模型等价组成员（与 pi）；语义计数差异见 `docs/platform-acceptance-report.md` |
| `openhands` | OpenHands | Tier 3（未验证） | manifest-driven `--platform openhands`；skills_dir `~/.agents/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `pi` | Pi Coding Agent | **Tier 1** | manifest-driven `--platform pi`；内置 `scripts/agents-sync` 统一同步 Agent Skills `~/.agents/skills` + symlink `~/.pi/agent/AGENTS.md` + `~/.pi/agent/APPEND_SYSTEM.md` | 本地 pi **1.10.0**；model 展示名 `dsv4.1flash-1214`（API id `deepseek-v4.1-flash`，OpenCode Go）；触发 eval **19/19**（14/14，5/5；`results/pi-routed.json`，1 用例加载后超时）；基线 `a0b7bb7` conformance 主 **36/36**（186/186）、子例 **18/18**（126/126）、扩展 **18/18**（105/105），forbidden 0 | 参数组 defaultThinkingLevel=high；MCP/hooks/ask_user（交互式扩展 UI）已验证；无内置子 agent/后台任务（fallback 顺序视角）；正式同模型等价组成员（与 opencode）；依赖 `APPEND_SYSTEM` 路由提示 |
| `pochi` | Pochi | Tier 3（未验证） | manifest-driven `--platform pochi`；skills_dir `~/.agents/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `qwen-code` | Qwen Code | Tier 2 候选 | manifest-driven `--platform qwen-code`；通用 `~/.agents/skills` + `~/.qwen/QWEN.md` symlink（agents-sync） | 本地 **0.30.8**；`~/.qwen/settings.json` 自定义 openai provider + 动态 `x-opencode-session: ${session_id}` header；触发 eval 无 QWEN.md 时 **18/19**（失败 `project-overview-001`）→ 补 symlink 后 **19/19**（14/14，5/5；`consensus-slug-001` 超时后低并发复测 exit=0）；基线 `a0b7bb7` 正式主场景 12×3 **36/36**（186/186 断言，forbidden 0，avg 87.4s） | 需 `OPENCODE_GO_API_KEY` 与 `outboundCorrelation.allowDynamicHeaderValues`；未测能力 mcp/ask_user/subagent/hooks/background_jobs；参数组未固定；不宣称 Tier 1/等价 |
| `roo-code` | Roo Code | Tier 3（未验证） | manifest-driven `--platform roo-code`；skills_dir `~/.agents/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `windsurf` | Windsurf | Tier 3（未验证） | manifest-driven `--platform windsurf`；skills_dir `~/.agents/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `zed` | Zed | Tier 3（未验证） | manifest-driven `--platform zed`；skills_dir `~/.agents/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |


## 自定义命令

当前命令源：`/workflow-join`（加入团队流程/绑定代码仓）、`/workflow-create-ticket-story`（需求 Story + 子任务拆单）、`/workflow-create-ticket-task`（单个 Task/Subtask）、`/workflow-create-ticket-bug`（创建 Bug ticket）、`/workflow-create-qitem`（手动创建 Q-item）、`/workflow-status`（查看全部需求阶段/阻塞/下一步）、`/workflow-resume`（按 slug 一键接手需求）。每个命令的描述与用法见 [自定义命令](自定义命令.md)。

- 16 个平台有原生全局命令安装（目录/格式见 `adapters/platform/README.md`）：opencode / claude-code / codebuddy / workbuddy / codex / qwen-code / pi / droid / roo-code / crush / amp / cursor / windsurf / cline / continue / gemini-cli（`install.sh` 自动安装，`--uninstall` 清理，不覆盖用户同名文件；Codex 调用为 `/prompts:workflow-join` 等对应命令名）。
- 其余 12 个平台无独立全局命令机制（或未验证）：靠全局 AGENTS 路由 + 对应 skill 描述，自然语言触发（如「加入团队研发流程」「创建需求 ticket」「创建 bug ticket」）或输入 `/workflow-...` 文本同样触发。
- 命令本身不依赖斜杠机制：无原生命令的平台用户输入命令文本，AI 按全局路由加载对应 skill 并执行流程。

## 验证记录

| 平台 | 平台版本 | 模型 | 日期 | T2 | 行为 eval / T3 |
|:--|:--|:--|:--|:--|:--|
| `opencode` | v2.6.4 | `opencode-go/deepseek-v4.1-flash` | 2026-12-20 | v23 后 **19/19**（14/14，5/5；2 用例加载后超时；`opencode-baseline.json`） | 基线 `a0b7bb7` 主 **36/36**（186/186）、子例 **18/18**（126/126）、扩展 **18/18**（105/105），forbidden 0 |
| `dsh-harness` | 0.3.0-rc.3 | `opencode-go/deepseek-v4.1-flash`（reasoningEffort max） | 2026-12-19 | **19/19**（14/14，5/5；`dsh.json`） | 历史基线 主 **36/36**（186/186）、子例 **18/18**（126/126）、扩展 **18/18**（105/105），forbidden 0；manifest unknown 能力 + max 参数不入等价组 |
| `pi` | 1.10.0 | `opencode-go/dsv4.1flash-1214`（API id `deepseek-v4.1-flash`） | 2026-12-20 | **19/19**（14/14，5/5；`pi-routed.json`，1 用例超时）；历史 APPEND 19/19×3 | 基线 `a0b7bb7` 主 **36/36**（186/186）、子例 **18/18**（126/126）、扩展 **18/18**（105/105），forbidden 0 |
| `claude-code` | 2.1.353 | `opencode-go/deepseek-v4.1-flash`（OpenCode Go Anthropic 入口） | 2026-12-20 | v23 后 **19/19**（14/14，5/5；`claude-code-routed.json`）；历史 17/17/18 | 基线 `a0b7bb7` 主 **36/36**（186/186）、子例 **18/18**（126/126）、扩展 **18/18**（105/105），forbidden 0；参数组不入等价组 |
| `cline` | 3.0.77 | `opencode-go/deepseek-v4.1-flash`（内置 opencode-go provider） | 2026-12-20 | **19/19**（14/14，5/5；路由前/后均 19/19；feishu exit=1 复测 exit=0） | 基线 `a0b7bb7` 主 **36/36**（186/186，forbidden 0，avg 108.2s）；冒烟 5/5 历史 |
| `gemini-cli` | 0.74.1 | `opencode-go/deepseek-v4.1-flash`（Gemini API 入口 + session header） | 2026-12-20 | **19/19**（14/14，5/5；feishu 240s 超时→复测 exit=0 308.5s） | 基线 `a0b7bb7` 主 **36/36**（186/186，forbidden 0，avg 206.6s）；冒烟 5/5 历史 |
| `kimi-code-cli` | 2.10.1 | `opencode-go/deepseek-v4.1-flash`（OpenAI 兼容 + customHeaders） | 2026-12-20 | 路由前 17/19 → v23 后 **19/19**（14/14，5/5；consensus-slug 超时复测 exit=0） | 基线 `a0b7bb7` 主 **36/36**（186/186，forbidden 0，avg 66.0s）；冒烟 5/5 历史 |
| `qwen-code` | 0.30.8 | `opencode-go/deepseek-v4.1-flash`（custom provider + dynamic header） | 2026-12-20 | 无 QWEN.md 18/19 → 补 `~/.qwen/QWEN.md` 后 **19/19**（14/14，5/5；consensus-slug 超时复测 exit=0） | 基线 `a0b7bb7` 主 **36/36**（186/186，forbidden 0，avg 87.4s）；冒烟 5/5 历史 |
| `cursor` | 2026.12.15-99da7c2 | cursor/auto（Free；无法固定目标模型） | 2026-12-20 | 部分 **15/19**（10/14，5/5；usage limit / `ActionRequiredError` 导致无效） | 未跑（额度/模型不匹配） |
| 其余 18 平台 | — | — | — | 未跑 | 未跑 |
## 能力与降级

每个平台的能力清单与降级策略见 `platforms/<平台 id>/manifest.yml`（27 平台 × 6 fallback 键 = 162 条声明）；未验证能力标记 `unknown`，不得在验收报告中记为 PASS。

| 缺失能力 | manifest key | 降级要求 | 确定性校验 | live 证据（opencode/dsh） |
|:--|:--|:--|:--|:--|
| 无 MCP / 载体连接 | `no_mcp` | 只读 + 本地草稿 + dry-run 或阻塞 | `tests/test_t4_degradation.py` | S03/S04（local-file 载体）；S08（无工具风险记录） |
| 无 hooks | `no_hooks` | skill 末尾校验命令 + CI 兜底 | 同上 | S05/S10/S12（显式运行校验器/lessons lint/index） |
| 无子 agent / 并行 | `no_subagent` | 顺序切换视角 | 同上 | S04（单会话顺序 BE/FE/QA 扫描） |
| 无自动触发 / 注入差异 | `no_auto_trigger` | 显式调用入口 + 手册触发，标注 Tier 2 | 同上 | 12 场景均显式 prompt 触发；T2 单独测自动触发描述 |
| 无 ocr / Semgrep 等工具 | `no_tools` | 普通跳过 + 风险记录；安全敏感优先等价工具/fallback，无则记录未验证风险（不阻断） | 同上 + S08 fake-pass 负向断言 + S08-security fallback 证据 | S08（tools.json 缺失记录未验证风险）；S08-security（等价 fallback 扫描 evidence） |
| 无对应 PM 载体 | `no_carrier` | 本地文件载体/手工回填 | 同上 | S03/S04（docs/spec/q-items 本地文件载体） |

> T4 当前为确定性全平台覆盖 + opencode/dsh/pi/claude-code 现有 live 场景映射；`no_tools` 的安全敏感子例与独立 T4 live 场景未单列（见 `docs/d1-pilot-report.md` 未验证项）。
