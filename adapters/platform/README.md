# Agent 平台适配层

本目录只放 **agent 平台** 差异（安装/指令注入/工具映射/降级/平台专属引导），不放团队工作流规则（在 `core/skills/`），也不放 PM/SCM 载体适配（在 `adapters/carrier/`）。

> 下表“验证等级（当前）”基于 2026-12-20 验收基线（19 条稳定触发 eval / 12 主场景 + 子例/扩展）；当前全量触发集已扩至 34 条、行为基线 24 场景（`evals/README.md`），历史实测矩阵不追改。

| 平台 | 平台文档 | manifest | 验证等级（当前） |
|:--|:--|:--|:--|
| opencode | `opencode.md` | `platforms/opencode/manifest.yml` | **Tier 1**（参考平台 v2.6.4；v23 路由模板后触发 eval 19/19；基线 `a0b7bb7` 主 36/36、子例 18/18、扩展 18/18，forbidden 0；能力声明全验证；同模型等价组参考） |
| dsh-harness | `dsh-harness.md` | `platforms/dsh-harness/manifest.yml` | Tier 2 候选（T2 19/19；主 36/36、子例 18/18、扩展 18/18；MCP/subagent/hooks/background_jobs unknown + reasoningEffort=max，不入同参数等价组） |
| pi | `pi.md` | `platforms/pi/manifest.yml` | **Tier 1**（pi 1.10.0；注册/指令 symlink + APPEND_SYSTEM；触发 eval 19/19；基线 `a0b7bb7` 主 36/36、子例 18/18、扩展 18/18；与 opencode 同模型/同 high 参数等价组） |
| claude-code | `claude-code.md` | `platforms/claude-code/manifest.yml` | Tier 2 候选（claude 2.1.353；触发 19/19；基线主 36/36、子例 18/18、扩展 18/18；参数组无法固定与参考一致，按 §4.2 不入等价组） |
| cline | `cline.md` | `platforms/cline/manifest.yml` | Tier 2 候选（cline 3.0.77；触发 eval 19/19；基线主 36/36、186/186、forbidden 0；冒烟 5/5） |
| gemini-cli | `gemini-cli.md` | `platforms/gemini-cli/manifest.yml` | Tier 2 候选（gemini 0.74.1；触发 eval 19/19、feishu 超时低并发复测 exit=0；基线主 36/36、186/186；执行较慢；需 auth settings + env header） |
| kimi-code-cli | `kimi-code-cli.md` | `platforms/kimi-code-cli/manifest.yml` | Tier 2 候选（kimi 2.10.1；路由前 17/19 → v23 后 19/19；基线主 36/36、186/186、forbidden 0；冒烟 5/5） |
| qwen-code | `qwen-code.md` | `platforms/qwen-code/manifest.yml` | Tier 2 候选（qwen 0.30.8；补 `~/.qwen/QWEN.md` 后触发 19/19；基线主 36/36、186/186、forbidden 0；冒烟 5/5） |
| cursor | `cursor.md` | `platforms/cursor/manifest.yml` | Tier 3 未验证（Free 仅 auto + 用量上限，触发 eval 部分 15/19 无效） |
| codex | `codex.md` | `platforms/codex/manifest.yml` | Tier 3 未验证 |

## 通用 `.agents/skills` 平台（Tier 3 未验证）

Amp、GitHub Copilot、Windsurf、Roo Code、OpenHands、Goose、Crush、Zed、Droid、Command Code、Pochi 等 11 个平台使用 universal `.agents/skills` / `~/.agents/skills` 路径，manifest 见 `platforms/<id>/manifest.yml`；运行未实测，默认 Tier 3。详见 `docs/platform-support.md` 全表（共 27 平台）。

> **WorkBuddy（桌面端）**：通过 `agents-sync` 镜像 `~/.workbuddy/skills`（skills 生效），自定义命令装 `~/.workbuddy/commands/`（项目级目录为 `.codebuddy/commands/`；`install.sh` 检测到 `~/.workbuddy` 时自动安装）；桌面端**不读取** `~/.workbuddy/AGENTS.md`（应用内只读项目/工作区根 `AGENTS.md`，兼容 `CODEBUDDY.md` / `.codebuddy/CODEBUDDY.md` 优先），因此不做全局指令 symlink、不登记 manifest 平台；全局工作流规则改由 `workflow-setup` 写入各项目根 `AGENTS.md`。

## 新增 agent 平台

1. 新建 `platforms/<name>/manifest.yml`（`skills_dir` / `instructions_file` / 能力 / 降级；安装器直接读取，无需改 `install.sh`）；
2. 新建 `adapters/platform/<name>.md` 写平台工具映射与引导；
3. 在 `docs/platform-support.md` 登记等级与验证证据；
4. 跑 `scripts/validate-docs-consistency.py` 与 `tests/run-tests.sh`。

## 自定义命令 `workflow-*`（全平台）

> 命名约定：所有团队流自定义命令统一 `workflow-` 前缀，源文件单源放 `adapters/commands/<name>.md`；当前命令：`workflow-join`、`workflow-create-ticket-story`、`workflow-create-ticket-task`、`workflow-create-ticket-bug`、`workflow-create-qitem`、`workflow-status`、`workflow-resume`（描述与用法见 `docs/自定义命令.md`）；新增命令无需改安装脚本，按 manifest `commands_dir`/`commands_format` 自动渲染。

所有 `workflow-*` 命令由 `adapters/commands/<name>.md` 单源维护，`scripts/install_commands.py` 按平台 manifest 的 `commands_dir` + `commands_format` 安装（`install.sh` 自动调用，`--uninstall` 清理；用户同名文件不覆盖）：

| 平台 | 全局命令目录 | 格式 | 调用 |
|:--|:--|:--|:--|
| opencode | `~/.config/opencode/commands/` | markdown 软链 | `/workflow-*` |
| claude-code | `~/.claude/commands/` | markdown 软链 | `/workflow-*` |
| codebuddy | `~/.codebuddy/commands/` | markdown 软链 | `/workflow-*` |
| workbuddy | `~/.workbuddy/commands/`（或项目 `.codebuddy/commands/`） | markdown 软链 | `/workflow-*` |
| codex | `~/.codex/prompts/` | markdown 软链 | `/prompts:workflow-*` |
| qwen-code | `~/.qwen/commands/` | markdown 软链 | `/workflow-*` |
| pi | `~/.pi/agent/prompts/` | markdown 软链 | `/workflow-*` |
| droid | `~/.factory/commands/` | markdown 软链 | `/workflow-*` |
| roo-code | `~/.roo/commands/` | markdown 软链 | `/workflow-*` |
| crush | `~/.config/crush/commands/` | markdown 软链 | `/workflow-*` |
| amp | `~/.config/amp/commands/` | markdown 软链 | `/workflow-*` |
| cursor | `~/.cursor/commands/` | 纯 Markdown | `/workflow-*` |
| windsurf | `~/.codeium/windsurf/global_workflows/` | 纯 Markdown | `/workflow-*` |
| cline | `~/Documents/Cline/Workflows/` | 纯 Markdown | `/workflow-*` |
| continue | `~/.continue/prompts/` | Continue prompt（`invokable: true`） | `/workflow-*` |
| gemini-cli | `~/.gemini/commands/` | TOML（`{{args}}`） | `/workflow-*` |

其余 12 个平台（aider-desk / antigravity / command-code / dsh-harness / github-copilot / goose / kimi-code-cli / kiro-cli / openclaw / openhands / pochi / zed）无独立全局自定义命令目录或命令机制未验证：通过全局 `AGENTS.md` 路由 + 对应 skill 描述，自然语言（如「加入团队研发流程」「查看流程阶段」「创建 bug ticket」）或输入 `/workflow-*` 命令文本同样触发。

## 能力降级矩阵（T4）

每个 `platforms/<id>/manifest.yml` 的 `fallback` 必须声明以下 6 项；缺能力时显式 `DEGRADED`/`BLOCKED`，不得静默跳过：

| 缺失能力 | manifest key | 要求行为 |
|:--|:--|:--|
| 无 MCP / 载体连接 | `no_mcp` | 只读 + 本地草稿 + dry-run，或阻塞提示；不得静默写失败 |
| 无 hooks | `no_hooks` | skill 末尾显式校验命令 + CI 兜底，并在记录注明 |
| 无子 agent / 并行 | `no_subagent` | 顺序切换视角/角色，不丢 BE/FE/QA 覆盖 |
| 无自动触发 / 指令注入差异 | `no_auto_trigger` | 显式调用入口 + 手册触发仍可工作，并标注 Tier 2/手工触发 |
| 无 ocr / Semgrep 等工具 | `no_tools` | 普通：跳过 + 风险记录；安全敏感：优先等价工具/fallback，无则记录未验证风险（不阻断，客户 CI 可硬卡） |
| 无对应 PM 载体 | `no_carrier` | 本地文件载体/手工回填，文档产物结构不变 |

确定性校验见 `tests/test_t4_degradation.py`（27 平台 manifest 覆盖 + local-file/缺工具行为断言）；live 降级证据见 `conformance/` 的 S03/S04/S08（local-file 载体、单会话顺序三角色、缺工具风险记录）与 `docs/d1-pilot-report.md`。

## 平台专属引导

- opencode + slim 可选调度层模板：源文件 `adapters/platform/opencode/orchestrator-append.md`，`install.sh`/`workflow-setup` Phase 0.5 自动同步到 `~/.config/opencode/oh-my-opencode-slim/orchestrator_append.md`（缺失复制；已有无模板内容则备份后追加托管标记块；已有模板内容则忽略）；提供 slim 原生 `subagent`/`task_*` 并发派发，不含旧 `/role` 命令
- Codex/OpenAI 元数据：`adapters/platform/codex/openai.yaml`（兼容旧路径 `phper666-teamflow-story-to-contract/agents/openai.yaml`）
