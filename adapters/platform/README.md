# Agent 平台适配层

本目录只放 **agent 平台** 差异（安装/指令注入/工具映射/降级/平台专属引导），不放团队工作流规则（在 `core/skills/`），也不放 PM/SCM 载体适配（在 `adapters/carrier/`）。

| 平台 | 平台文档 | manifest | 验证等级（当前） |
|:--|:--|:--|:--|
| opencode | `opencode.md` | `platforms/opencode/manifest.yml` | Tier 2 候选（T2 18/19；5 行为场景通过） |
| dsh-harness | `dsh-harness.md` | `platforms/dsh-harness/manifest.yml` | Tier 2 候选（T2 19/19；5 行为场景通过） |
| claude-code | `claude-code.md` | `platforms/claude-code/manifest.yml` | Tier 3 未验证 |
| cursor | `cursor.md` | `platforms/cursor/manifest.yml` | Tier 3 未验证 |
| codex | `codex.md` | `platforms/codex/manifest.yml` | Tier 3 未验证 |

## 通用 `.agents/skills` 平台（Tier 3 未验证）

Amp、Cline、GitHub Copilot、Windsurf、Roo Code、OpenHands、Qwen Code、Kimi Code CLI、Goose、Crush、Zed、Droid、Command Code、Pochi 等 14 个平台使用 universal `.agents/skills` / `~/.agents/skills` 路径，manifest 见 `platforms/<id>/manifest.yml`；运行未实测，默认 Tier 3。详见 `docs/platform-support.md` 全表（共 26 平台）。

## 新增 agent 平台

1. 新建 `platforms/<name>/manifest.yml`（`skills_dir` / `instructions_file` / 能力 / 降级；安装器直接读取，无需改 `install.sh`）；
2. 新建 `adapters/platform/<name>.md` 写平台工具映射与引导；
3. 在 `docs/platform-support.md` 登记等级与验证证据；
4. 跑 `scripts/validate-docs-consistency.py` 与 `tests/run-tests.sh`。

## 平台专属引导

- opencode + slim 可选调度层模板：`adapters/platform/opencode/orchestrator-append.md`（兼容旧路径 `templates/orchestrator-append.md`）
- Codex/OpenAI 元数据：`adapters/platform/codex/openai.yaml`（兼容旧路径 `phper666-teamflow-story-to-contract/agents/openai.yaml`）
