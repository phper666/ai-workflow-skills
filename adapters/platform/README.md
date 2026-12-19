# Agent 平台适配层

本目录只放 **agent 平台** 差异（安装/指令注入/工具映射/降级/平台专属引导），不放团队工作流规则（在 `core/skills/`），也不放 PM/SCM 载体适配（在 `adapters/carrier/`）。

| 平台 | 平台文档 | manifest | 验证等级（当前） |
|:--|:--|:--|:--|
| opencode | `opencode.md` | `platforms/opencode/manifest.yml` | Tier 2 候选（T2 18/19；5 行为场景通过） |
| dsh-harness | `dsh-harness.md` | `platforms/dsh-harness/manifest.yml` | Tier 2 候选（T2 19/19；5 行为场景通过） |
| pi | `pi.md` | `platforms/pi/manifest.yml` | Tier 2 候选（pi 1.10.0；注册/指令 symlink + APPEND_SYSTEM；触发 eval 19/19 ×3；主场景 12×3 36/36、子例 18/18、扩展 18/18；四平台扩展语义 18/18 一致） |
| claude-code | `claude-code.md` | `platforms/claude-code/manifest.yml` | Tier 2 候选（claude 2.1.353；触发 eval 17–18/19；主场景 36/36、扩展 18/18、子例 17/18；合计 71/72） |
| cursor | `cursor.md` | `platforms/cursor/manifest.yml` | Tier 3 未验证 |
| codex | `codex.md` | `platforms/codex/manifest.yml` | Tier 3 未验证 |

## 通用 `.agents/skills` 平台（Tier 3 未验证）

Amp、Cline、GitHub Copilot、Windsurf、Roo Code、OpenHands、Qwen Code、Kimi Code CLI、Goose、Crush、Zed、Droid、Command Code、Pochi 等 14 个平台使用 universal `.agents/skills` / `~/.agents/skills` 路径，manifest 见 `platforms/<id>/manifest.yml`；运行未实测，默认 Tier 3。详见 `docs/platform-support.md` 全表（共 27 平台）。

## 新增 agent 平台

1. 新建 `platforms/<name>/manifest.yml`（`skills_dir` / `instructions_file` / 能力 / 降级；安装器直接读取，无需改 `install.sh`）；
2. 新建 `adapters/platform/<name>.md` 写平台工具映射与引导；
3. 在 `docs/platform-support.md` 登记等级与验证证据；
4. 跑 `scripts/validate-docs-consistency.py` 与 `tests/run-tests.sh`。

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

- opencode + slim 可选调度层模板：`adapters/platform/opencode/orchestrator-append.md`（兼容旧路径 `templates/orchestrator-append.md`）
- Codex/OpenAI 元数据：`adapters/platform/codex/openai.yaml`（兼容旧路径 `phper666-teamflow-story-to-contract/agents/openai.yaml`）
