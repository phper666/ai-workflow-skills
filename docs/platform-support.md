# 平台支持矩阵

> 更新日期：2026-12-20；等级定义与通过标准见 `docs/团队AI研发工作流-平台一致性与验收标准.md` §3/§6。当前 M1/M2 进行中：T0 一致性由 `scripts/validate-docs-consistency.py` + CI 保证；D1 试点报告见 `docs/d1-pilot-report.md`；新增平台默认 Tier 3（仅 registry/安装映射，未实测）；2026-12-20 新增 Cline / Gemini CLI / Kimi Code CLI / Qwen Code 实测（Tier 2 候选，配置与证据见各适配器文档）。

## 平台状态

| 平台 id | 显示名 | 支持等级 | 安装映射 | 已验证证据 | 未验证 / 限制 |
|:--|:--|:--|:--|:--|:--|
| `aider-desk` | AiderDesk | Tier 3（未验证） | manifest-driven `--platform aider-desk`；skills_dir `~/.aider-desk/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `amp` | Amp | Tier 3（未验证） | manifest-driven `--platform amp`；skills_dir `~/.agents/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `antigravity` | Antigravity | Tier 3（未验证） | manifest-driven `--platform antigravity`；skills_dir `~/.gemini/config/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `claude-code` | Claude Code | Tier 2 候选 | manifest-driven `--platform claude-code` / 内置 agents-sync mirror `~/.claude/skills` + `~/.claude/CLAUDE.md` symlink | 本地 **2.1.353**；OpenCode Go Anthropic 入口 + `deepseek-v4.1-flash`；T1 安装/镜像测试通过；v23 路由模板后触发 eval **19/19**（无路由模板历史 **17/19、17/19、18/19**，负向 5/5）；conformance 主场景 12×3 **36/36**（186/186）、扩展 **18/18**（105/105）、子例 **17/18**（125/126；`S11-gh401` r3 报告遗漏 `--force-with-lease`） | 合计 71/72（416/417 断言，forbidden 1）；MCP/hooks 实测；ask_user 仅交互式/SDK（headless `-p` 不暴露 AskUserQuestion）；auth token 不入库 |
| `cline` | Cline | Tier 2 候选 | manifest-driven `--platform cline`；通用 `~/.agents/skills` + `~/.agents/AGENTS.md` | 本地 **3.0.77**；内置 `opencode-go` provider + `deepseek-v4.1-flash`（`cline auth`，自动注入 `x-opencode-session`）；触发 eval **19/19**（should_trigger 14/14，should_not_trigger 5/5；路由前/后均 19/19）；冒烟 S01/S02/S05/S07/S09 **5/5**（24/24 断言，forbidden 0；`results-cline-smoke/`） | 未测能力 mcp/ask_user/subagent/hooks/background_jobs（manifest `unknown`）；shell/file_write 由冒烟间接验证；T1 注入测试通过；不宣称 Tier 1/等价 |
| `codebuddy` | CodeBuddy | Tier 3（未验证） | manifest-driven `--platform codebuddy`；skills_dir `~/.codebuddy/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `codex` | Codex | Tier 3（未验证） | manifest-driven `--platform codex`；skills_dir `~/.codex/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `command-code` | Command Code | Tier 3（未验证） | manifest-driven `--platform command-code`；skills_dir `~/.agents/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `continue` | Continue | Tier 3（未验证） | manifest-driven `--platform continue`；skills_dir `~/.continue/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `crush` | Crush | Tier 3（未验证） | manifest-driven `--platform crush`；skills_dir `~/.agents/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `cursor` | Cursor | Tier 3（未验证/额度受限） | manifest-driven `--platform cursor` + agents-sync mirror `~/.cursor/skills`；legacy menu 3 / manual | CLI **2026.12.15-99da7c2** 已安装并登录；Free 仅 `auto` 可用，无法固定 `deepseek-v4.1-flash`；触发 eval 部分完成 **15/19**（should_trigger 10/14、negative 5/5；`ActionRequiredError: usage limit`、`caveman-commit` 错选）——无效证据 | 不能进同模型等价组；需额度恢复或付费账号；`~/.cursor/AGENTS.md` 指令入口未验证；能力 unknown |
| `droid` | Droid | Tier 3（未验证） | manifest-driven `--platform droid`；skills_dir `~/.agents/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `dsh-harness` | DeepSeek Harness | Tier 2（候选） | agents-sync canonical `~/.agents/skills` + `~/.dsh/AGENTS.md` | T2 19/19（2026-12-18，dsh 0.3.0-rc.3，`deepseek-v4.1-flash`）；5 个行为 eval 场景通过 | T0/T1 待正式验收；T3 12 场景 ×3 次未跑；部分触发用例执行超时 |
| `gemini-cli` | Gemini CLI | Tier 2 候选 | manifest-driven `--platform gemini-cli` / agents-sync mirror `~/.gemini/skills` + `~/.gemini/GEMINI.md` symlink | 本地 **0.74.1**；OpenCode Go Gemini 入口（`GOOGLE_GEMINI_BASE_URL=https://opencode.ai/inference/go/google` + `GOOGLE_API_KEY`/`GEMINI_API_KEY` + `deepseek-v4.1-flash` + `GEMINI_CLI_CUSTOM_HEADERS=x-opencode-session`；`settings.json` auth=gemini-api-key）；触发 eval **19/19**（负向 5/5；`feishu-comment-001` 加载后有 240s 超时）；冒烟 **5/5**（24/24 断言，forbidden 0；`results-gemini-cli-smoke/`，S02 343.8s） | 依赖环境变量 session header 与本地 auth 设置；执行较慢/有超时风险；未测能力 mcp/ask_user/subagent/hooks/background_jobs；不宣称 Tier 1/等价 |
| `github-copilot` | GitHub Copilot | Tier 3（未验证） | manifest-driven `--platform github-copilot`；skills_dir `~/.agents/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `goose` | Goose | Tier 3（未验证） | manifest-driven `--platform goose`；skills_dir `~/.agents/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `kimi-code-cli` | Kimi Code CLI | Tier 2 候选 | manifest-driven `--platform kimi-code-cli`；通用 `~/.agents/skills` + `~/.agents/AGENTS.md` | 本地 **2.10.1**；`~/.kimi-code/config.toml` 自定义 OpenCode Go OpenAI provider + `customHeaders x-opencode-session`；触发 eval 路由前 **17/19** → v23 后 **19/19**（14/14，5/5；`consensus-slug-001` 触发后 240s 超时）；冒烟 S01/S02/S05/S07/S09 **5/5**（24/24 断言，forbidden 0） | 需 `OPENCODE_GO_API_KEY` 与 customHeaders；未测能力 mcp/ask_user/subagent/hooks/background_jobs；不宣称 Tier 1/等价 |
| `kiro-cli` | Kiro CLI | Tier 3（未验证） | manifest-driven `--platform kiro-cli`；skills_dir `~/.kiro/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `openclaw` | OpenClaw | Tier 3（未验证） | manifest-driven `--platform openclaw`；skills_dir `~/.openclaw/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `opencode` | OpenCode | Tier 2（候选） | agents-sync mirror + legacy 默认 `~/.config/opencode/skills` | T2 18/19（2026-12-18，opencode 2.6.1，`deepseek-v4.1-flash`）；5 个行为 eval 场景通过；T1 T0 见测试 | T0/T1 待正式验收；T3 12 场景 ×3 次未跑；`git-pr-002` fresh-session 上下文波动；D1 后触发 18/19 + 单条复测 PASS |
| `openhands` | OpenHands | Tier 3（未验证） | manifest-driven `--platform openhands`；skills_dir `~/.agents/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `pi` | Pi Coding Agent | Tier 2 候选 | manifest-driven `--platform pi`；内置 `scripts/agents-sync` 统一同步 Agent Skills `~/.agents/skills` + symlink `~/.pi/agent/AGENTS.md` + `~/.pi/agent/APPEND_SYSTEM.md` | 本地 pi **1.10.0**；model 展示名 `dsv4.1flash-1214`（API id `deepseek-v4.1-flash`，OpenCode Go）；T1 安装测试通过；触发 eval 连续三次 **19/19**（should_trigger 14/14，should_not_trigger 5/5）；全量 conformance 主场景 12×3 **36/36**（186/186 断言）、子例 **18/18**（126/126）、扩展 **18/18**（105/105），forbidden 0；四平台 main/extended verdict/硬断言一致（子例仅 Claude Code S11-gh401 r3 1 差异） | MCP/hooks/ask_user（交互式扩展 UI）已验证；无内置子 agent/后台任务（按 fallback 顺序视角）；未宣称 Tier 1/完全等价；触发结果依赖 `defaultThinkingLevel=high` + APPEND_SYSTEM 路由提示；旧 18 场景四平台语义 14/18 精确一致（S02/S04/S06/S06-freeze 差异），详见 `conformance/RESULTS-consistency.md` + `RESULTS-semantic-consistency.md` |
| `pochi` | Pochi | Tier 3（未验证） | manifest-driven `--platform pochi`；skills_dir `~/.agents/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `qwen-code` | Qwen Code | Tier 2 候选 | manifest-driven `--platform qwen-code`；通用 `~/.agents/skills` + `~/.qwen/QWEN.md` symlink（agents-sync） | 本地 **0.30.8**；`~/.qwen/settings.json` 自定义 openai provider + 动态 `x-opencode-session: ${session_id}` header；触发 eval 无 QWEN.md 时 **18/19**（失败 `project-overview-001`）→ 补 symlink 后 **19/19**（14/14，5/5；`consensus-slug-001` 触发后 240s 超时，部分用例较慢）；冒烟 **5/5**（24/24 断言，forbidden 0） | 需 `OPENCODE_GO_API_KEY` 与 `outboundCorrelation.allowDynamicHeaderValues`；未测能力 mcp/ask_user/subagent/hooks/background_jobs；不宣称 Tier 1/等价 |
| `roo-code` | Roo Code | Tier 3（未验证） | manifest-driven `--platform roo-code`；skills_dir `~/.agents/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `windsurf` | Windsurf | Tier 3（未验证） | manifest-driven `--platform windsurf`；skills_dir `~/.agents/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `zed` | Zed | Tier 3（未验证） | manifest-driven `--platform zed`；skills_dir `~/.agents/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |


## 验证记录

| 平台 | 平台版本 | 模型 | 日期 | T2 | 行为 eval / T3 |
|:--|:--|:--|:--|:--|:--|
| `opencode` | v2.6.4 | `opencode-go/deepseek-v4.1-flash` | 2026-12-19 | 18/19（should_trigger 13/14，should_not_trigger 5/5；feishu-comment 并发 transient，单条复测 PASS） | 5/5 场景 47/47 断言；**T3 36/36 PASS（186/186 断言，forbidden 0，基线 7819885）** |
| `dsh-harness` | 0.3.0-rc.3 | `opencode-go/deepseek-v4.1-flash`（provider opencode-go / model deepseek-v4.1-flash，reasoningEffort max） | 2026-12-19 | 19/19（should_trigger 14/14，should_not_trigger 5/5） | 5/5 场景 47/47 断言；**T3 36/36 PASS（186/186 断言，forbidden 0，基线 7819885）** |
| `pi` | 1.10.0 | `opencode-go/dsv4.1flash-1214`（API id `deepseek-v4.1-flash`） | 2026-12-19 | **19/19 ×3**（should_trigger 14/14；should_not_trigger 5/5；agents-sync symlink + APPEND_SYSTEM 路由提示 + defaultThinkingLevel high）；v23 模板最终复测 **19/19**（`consensus-slug-001` 触发后 240s 超时） | 主场景 12×3 **36/36 PASS**（186/186 断言）；子例 **18/18**（126/126）；扩展 **18/18**（105/105）；forbidden 0；四平台 main/extended verdict/硬断言一致（子例仅 Claude Code S11-gh401 r3 1 差异）；T1 安装/指令注入通过 |
| `claude-code` | 2.1.353 | `opencode-go/deepseek-v4.1-flash`（OpenCode Go Anthropic 入口） | 2026-12-20 | v23 路由模板后 **19/19**（should_trigger 14/14，negative 5/5）；无路由模板历史 17/19、17/19、18/19 | 主场景 12×3 **36/36**（186/186）；子例 **17/18**（125/126，S11-gh401 报告遗漏 `--force-with-lease`）；扩展 **18/18**（105/105）；合计 71/72（416/417，forbidden 1） |
| `cline` | 3.0.77 | `opencode-go/deepseek-v4.1-flash`（内置 opencode-go provider） | 2026-12-20 | **19/19**（should_trigger 14/14，negative 5/5；路由前/后均 19/19） | 冒烟 S01/S02/S05/S07/S09 **5/5**（24/24，forbidden 0） |
| `gemini-cli` | 0.74.1 | `opencode-go/deepseek-v4.1-flash`（Gemini API 入口 + session header） | 2026-12-20 | **19/19**（14/14，5/5；`feishu-comment-001` 触发后 240s 超时） | 冒烟 **5/5**（24/24，forbidden 0；S02 343.8s） |
| `kimi-code-cli` | 2.10.1 | `opencode-go/deepseek-v4.1-flash`（OpenAI 兼容 + customHeaders） | 2026-12-20 | 路由前 17/19 → v23 后 **19/19**（14/14，5/5；`consensus-slug-001` 触发后 240s 超时） | 冒烟 **5/5**（24/24，forbidden 0） |
| `qwen-code` | 0.30.8 | `opencode-go/deepseek-v4.1-flash`（custom provider + dynamic header） | 2026-12-20 | 无 QWEN.md 18/19 → 补 `~/.qwen/QWEN.md` 后 **19/19**（14/14，5/5；`consensus-slug-001` 触发后 240s 超时） | 冒烟 **5/5**（24/24，forbidden 0） |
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
