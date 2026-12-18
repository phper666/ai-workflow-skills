# 平台支持矩阵

> 更新日期：2026-12-18；等级定义与通过标准见 `docs/团队AI研发工作流-平台一致性与验收标准.md` §3/§6。当前 M1/M2 进行中：T0 一致性由 `scripts/validate-docs-consistency.py` + CI 保证；D1 试点报告见 `docs/d1-pilot-report.md`；新增平台默认 Tier 3（仅 registry/安装映射，未实测）。

## 平台状态

| 平台 id | 显示名 | 支持等级 | 安装映射 | 已验证证据 | 未验证 / 限制 |
|:--|:--|:--|:--|:--|:--|
| `aider-desk` | AiderDesk | Tier 3（未验证） | manifest-driven `--platform aider-desk`；skills_dir `~/.aider-desk/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `amp` | Amp | Tier 3（未验证） | manifest-driven `--platform amp`；skills_dir `~/.agents/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `antigravity` | Antigravity | Tier 3（未验证） | manifest-driven `--platform antigravity`；skills_dir `~/.gemini/config/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `claude-code` | Claude Code | Tier 3（未验证） | legacy menu 2 `~/.claude/skills` / agents-sync mirror | 无 | M3 首个候选平台待验收 |
| `cline` | Cline | Tier 3（未验证） | manifest-driven `--platform cline`；skills_dir `~/.agents/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `codebuddy` | CodeBuddy | Tier 3（未验证） | manifest-driven `--platform codebuddy`；skills_dir `~/.codebuddy/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `codex` | Codex | Tier 3（未验证） | manifest-driven `--platform codex`；skills_dir `~/.codex/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `command-code` | Command Code | Tier 3（未验证） | manifest-driven `--platform command-code`；skills_dir `~/.agents/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `continue` | Continue | Tier 3（未验证） | manifest-driven `--platform continue`；skills_dir `~/.continue/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `crush` | Crush | Tier 3（未验证） | manifest-driven `--platform crush`；skills_dir `~/.agents/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `cursor` | Cursor | Tier 3（未验证） | legacy menu 3 `~/.cursor/skills` / manual | 无 | M4 扩展平台待验收 |
| `droid` | Droid | Tier 3（未验证） | manifest-driven `--platform droid`；skills_dir `~/.agents/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `dsh-harness` | DeepSeek Harness | Tier 2（候选） | agents-sync canonical `~/.agents/skills` + `~/.dsh/AGENTS.md` | T2 19/19（2026-12-18，dsh 0.3.0-rc.3，`deepseek-v4.1-flash`）；5 个行为 eval 场景通过 | T0/T1 待正式验收；T3 12 场景 ×3 次未跑；部分触发用例执行超时 |
| `gemini-cli` | Gemini CLI | Tier 3（未验证） | manifest-driven `--platform gemini-cli`；skills_dir `~/.gemini/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `github-copilot` | GitHub Copilot | Tier 3（未验证） | manifest-driven `--platform github-copilot`；skills_dir `~/.agents/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `goose` | Goose | Tier 3（未验证） | manifest-driven `--platform goose`；skills_dir `~/.agents/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `kimi-code-cli` | Kimi Code CLI | Tier 3（未验证） | manifest-driven `--platform kimi-code-cli`；skills_dir `~/.agents/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `kiro-cli` | Kiro CLI | Tier 3（未验证） | manifest-driven `--platform kiro-cli`；skills_dir `~/.kiro/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `openclaw` | OpenClaw | Tier 3（未验证） | manifest-driven `--platform openclaw`；skills_dir `~/.openclaw/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `opencode` | OpenCode | Tier 2（候选） | agents-sync mirror + legacy 默认 `~/.config/opencode/skills` | T2 18/19（2026-12-18，opencode 2.6.1，`deepseek-v4.1-flash`）；5 个行为 eval 场景通过；T1 T0 见测试 | T0/T1 待正式验收；T3 12 场景 ×3 次未跑；`git-pr-002` fresh-session 上下文波动；D1 后触发 18/19 + 单条复测 PASS |
| `openhands` | OpenHands | Tier 3（未验证） | manifest-driven `--platform openhands`；skills_dir `~/.agents/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `pochi` | Pochi | Tier 3（未验证） | manifest-driven `--platform pochi`；skills_dir `~/.agents/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `qwen-code` | Qwen Code | Tier 3（未验证） | manifest-driven `--platform qwen-code`；skills_dir `~/.agents/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `roo-code` | Roo Code | Tier 3（未验证） | manifest-driven `--platform roo-code`；skills_dir `~/.agents/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `windsurf` | Windsurf | Tier 3（未验证） | manifest-driven `--platform windsurf`；skills_dir `~/.agents/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |
| `zed` | Zed | Tier 3（未验证） | manifest-driven `--platform zed`；skills_dir `~/.agents/skills` | 未实测（路径来自 Vercel agents.md 或 agents-sync 约定） | 仅 registry/安装映射；需实际平台验证后升级 Tier |

## 验证记录

| 平台 | 平台版本 | 模型 | 日期 | T2 | 行为 eval |
|:--|:--|:--|:--|:--|:--|
| `opencode` | v2.6.1（D1 复跑 v2.6.3） | `opencode-go/deepseek-v4.1-flash` | 2026-12-18 | 18/19（should_trigger 13/14，should_not_trigger 5/5；feishu-comment 并发 transient，单条复测 PASS） | 5/5 场景（D1 后 47/47 断言） |
| `dsh-harness` | 0.3.0-rc.3 | `deepseek-v4.1-flash`（reasoningEffort: max） | 2026-12-18 | 19/19（should_trigger 14/14，should_not_trigger 5/5） | 5/5 场景（D1 后 47/47 断言） |
| 其余 24 平台 | — | — | — | 未跑 | 未跑 |

## 能力与降级

每个平台的能力清单与降级策略见 `platforms/<平台 id>/manifest.yml`；未验证能力标记 `unknown`，不得在验收报告中记为 PASS。T4 降级矩阵按验收标准 §5.5 在 M2/M4 实测。
