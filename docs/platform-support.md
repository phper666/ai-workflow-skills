# 平台支持矩阵

> 更新日期：2026-12-18；等级定义与通过标准见 `docs/团队AI研发工作流-平台一致性与验收标准.md` §3/§6。当前为 M1 进行中：T0 一致性由 `scripts/validate-docs-consistency.py` + CI 保证；D3 校验器与 legacy 安装/幂等/卸载/冲突测试已加入；agents-sync 全平台 T1 与 T3/T4 在 M1/M2 继续补齐。

## 平台状态

| 平台 id | 显示名 | 支持等级 | 安装映射 | 已验证证据 | 未验证 / 限制 |
|:--|:--|:--|:--|:--|:--|
| `opencode` | OpenCode | Tier 2（候选） | agents-sync mirror + legacy 默认 `~/.config/opencode/skills` | T2 触发 eval 18/19（2026-12-18，opencode 2.6.1，`deepseek-v4.1-flash`）；5 个行为 eval 场景通过 | T0/T1 待 M0/M1 正式验收；T3 12 场景 ×3 次未跑；`git-pr-002` fresh-session 上下文波动 |
| `dsh-harness` | DeepSeek Harness | Tier 2（候选） | agents-sync canonical `~/.agents/skills` + `~/.dsh/AGENTS.md` | T2 触发 eval 19/19（2026-12-18，dsh 0.3.0-rc.3，`deepseek-v4.1-flash`）；5 个行为 eval 场景通过 | T0/T1 待 M0/M1 正式验收；T3 12 场景 ×3 次未跑；个别触发用例执行超时 |
| `claude-code` | Claude Code | Tier 3（未验证） | legacy menu 2 `~/.claude/skills` / agents-sync mirror | 无 | M3 首个候选平台待验收 |
| `cursor` | Cursor | Tier 3（未验证） | legacy menu 3 `~/.cursor/skills` / manual | 无 | M4 扩展平台待验收 |

## 验证记录

| 平台 | 平台版本 | 模型 | 日期 | T2 | 行为 eval |
|:--|:--|:--|:--|:--|:--|
| `opencode` | v2.6.1 | `opencode-go/deepseek-v4.1-flash` | 2026-12-18 | 18/19（should_trigger 13/14，should_not_trigger 5/5） | 5/5 场景（implement/qa/lessons/workflow-setup/tech-design） |
| `dsh-harness` | 0.3.0-rc.3 | `deepseek-v4.1-flash`（reasoningEffort: max） | 2026-12-18 | 19/19（should_trigger 14/14，should_not_trigger 5/5） | 5/5 场景（同左） |

## 能力与降级

每个平台的能力清单与降级策略见 `platforms/<平台 id>/manifest.yml`；未验证能力标记 `unknown`，不得在验收报告中记为 PASS。T4 降级矩阵按验收标准 §5.5 在 M2/M4 实测。
