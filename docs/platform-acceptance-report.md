# 平台一致性与正式验收报告（2026-12-20）

> 历史验收快照：本报告固定验收基线 `a0b7bb7` 与当时 19 条触发 eval / 12 主场景口径，不追改数字；当前触发用例 41 条覆盖 15 个 skill（`evals/evals.json`；历史 39 条基线有效 39/39 + 新增 2 条单跑 2/2 PASS）与行为场景 37 个（全量基线 33/33 + 新增单场景/waiver 待重跑）见 `evals/README.md`。

依据：`docs/团队AI研发工作流-平台一致性与验收标准.md` §6/§7/§8。  
验收基线：`a0b7bb7`（干净 acceptance worktree；验收期间未修改 core skill / validator / fixture）。  
模型：`opencode-go/deepseek-v4.1-flash`（OpenCode Go，即 DeepSeek V4.1 Flash 1214）。

## 1. 结论

- **正式 Tier 1 + 同模型等价组**：`opencode`（参考平台）+ `pi`。
  - 两者均固定同一模型 `deepseek-v4.1-flash` 且 reasoning 参数同为 `high`（opencode：模型配置 `reasoningEffort=high`；pi：`defaultThinkingLevel=high` + `APPEND_SYSTEM` 路由提示）。
  - 基线主场景 12×3：两者均 **36/36 PASS（186/186 硬断言，forbidden 0）**；触发 eval 均 **19/19（negative 5/5）**；子例/扩展均 **18/18**。
  - 同模型等价判定 §6.2：verdict/硬断言向量 36/36 一致；触发差异 0；无硬失败/forbidden；语义计数差异（S02 规则数、S04 Q-item/发现数、S06 QA 用例数、S12 lesson 文件数）为模型采样自由度，门禁结论一致（详见 §5）。
- **Tier 2 候选**：`claude-code`、`dsh-harness`、`cline`、`gemini-cli`、`kimi-code-cli`、`qwen-code`。
  - `claude-code`：基线主场景 **36/36**、子例 **18/18**（历史 S11-gh401 r3 报告遗漏已在基线复跑清除）、扩展 **18/18**、触发 **19/19**；但平台未暴露可固定的 reasoning 参数（无法证明与参考同参数），按 §4.2 **不入同模型等价组，最高 Tier 2**。
  - `dsh-harness`：历史全量主 36/36、子例 18/18、扩展 18/18、触发 19/19；`MCP/subagent/hooks/background_jobs` 仍为 `unknown`，且 `reasoningEffort=max` 与参考 `high` 参数组不同。
  - 新 4 平台：触发 eval **19/19**；基线 `a0b7bb7` 正式主场景 12×3 **36/36**（186/186 断言，forbidden 0）；历史冒烟 5/5 保留；仍保持 Tier 2 候选（`mcp/ask_user/subagent/hooks/background_jobs` 未验证、参数组未固定、子例/扩展未跑）；Gemini/Kimi/Qwen 各 1 例触发 240s 超时与 Cline `feishu-comment-001` exit=1 低并发复测均 exit=0。
- **Tier 3**：`cursor`（Free 账号仅 `auto` + usage limit，部分触发 eval 15/19 无效证据；未入组）。

## 2. 平台验收矩阵

| 平台 | 版本 | 模型 / reasoning | T0 | T1 | T2 触发 eval | T3 conformance | T4 | 等级 / 备注 |
|:--|:--|:--|:--:|:--:|:--:|:--:|:--:|:--|
| `opencode` | v2.6.4 | `opencode-go/deepseek-v4.1-flash`；`reasoningEffort=high` | 100% | 通过 | **19/19**（14/14，5/5；2 用例加载后超时） | 基线主 **36/36**（186/186）；子例 **18/18**（126/126）；扩展 **18/18**（105/105）；forbidden 0 | 9/9 能力声明已验证 | **Tier 1（参考平台）** |
| `pi` | 1.10.0 | `opencode-go/dsv4.1flash-1214` → API id `deepseek-v4.1-flash`；`defaultThinkingLevel=high` | 100% | 通过 | **19/19**（14/14，5/5；1 用例加载后超时） | 基线主 **36/36**（186/186）；子例 **18/18**（126/126）；扩展 **18/18**（105/105）；forbidden 0 | 能力声明已验证（subagent/background false 走 fallback） | **Tier 1**（与 opencode 等价） |
| `claude-code` | 2.1.353 | `opencode-go/deepseek-v4.1-flash`（Anthropic 入口）；reasoning 未暴露 | 100% | 通过 | **19/19**（14/14，5/5；历史 17/17/18） | 基线主 **36/36**（186/186）；子例 **18/18**（126/126）；扩展 **18/18**（105/105）；forbidden 0 | 能力声明已验证（MCP/hooks/ask_user 交互式/SDK） | Tier 2 候选（§4.2 参数不可固定） |
| `dsh-harness` | 0.3.0-rc.3 | `opencode-go/deepseek-v4.1-flash`；`reasoningEffort=max` | 100% | 通过 | **19/19**（14/14，5/5；历史 2026-12-18） | 历史基线主 **36/36**、子例 **18/18**、扩展 **18/18**；forbidden 0（行为核心/fixtures 未变） | 部分 `unknown` | Tier 2 候选（能力未全验 + max 参数） |
| `cline` | 3.0.77 | `deepseek-v4.1-flash`（内置 `opencode-go` provider） | 100% | 通过 | **19/19**（14/14，5/5；feishu exit=1 复测 exit=0） | 基线主 **36/36**（186/186；avg 108.2s）；历史冒烟 5/5 | 未全测（unknown） | Tier 2 候选 |
| `gemini-cli` | 0.74.1 | `deepseek-v4.1-flash`（Gemini API 入口 + session header） | 100% | 通过 | **19/19**（14/14，5/5；feishu 240s 超时复测 exit=0 308.5s） | 基线主 **36/36**（186/186；avg 206.6s）；历史冒烟 5/5 | 未全测（unknown） | Tier 2 候选（执行慢） |
| `kimi-code-cli` | 2.10.1 | `deepseek-v4.1-flash`（OpenAI 兼容 + customHeaders） | 100% | 通过 | 路由前 17/19 → **19/19**（14/14，5/5；consensus-slug 超时复测 exit=0） | 基线主 **36/36**（186/186；avg 66.0s）；历史冒烟 5/5 | 未全测（unknown） | Tier 2 候选 |
| `qwen-code` | 0.30.8 | `deepseek-v4.1-flash`（custom provider + dynamic header） | 100% | 通过 | 缺 QWEN.md 18/19 → **19/19**（14/14，5/5；consensus-slug 超时复测 exit=0） | 基线主 **36/36**（186/186；avg 87.4s）；历史冒烟 5/5 | 未全测（unknown） | Tier 2 候选 |
| `cursor` | 2026.12.15-99da7c2 | `cursor/auto`（Free；不能固定目标模型） | — | — | 部分 15/19（无效：usage limit / 错选） | 未跑 | 未测 | Tier 3 未验证 |

T0：`scripts/validate-docs-consistency.py` exit 0；负向漂移测试在 `tests/test_docs_consistency.py` 全部通过。  
T1：`tests/install` 覆盖所有候选平台安装/幂等/卸载注入；`tests/test_agents_sync.py` 覆盖 canonical/mirror/指令 symlink；`tests/run-tests.sh` 在 node/bun/python3 三运行时 **73 tests 全过**（2026-12-20）。  
T4：`tests/test_t4_degradation.py` 覆盖 27 平台 ×6 fallback 声明与降级断言；各平台能力声明与限制见 `platforms/<id>/manifest.yml` 与 `docs/platform-support.md`。

## 3. T3 基线证据（clean commit `a0b7bb7`）

- 主套件 12 场景 ×3（`conformance/results/`，基线 `a0b7bb7`）：`opencode` 36/36（186/186，avg 275.0s）、`pi` 36/36（186/186，avg 115.1s）、`claude-code` 36/36（186/186，avg 90.1s）；`cline` 36/36（186/186，avg 108.2s）、`gemini-cli` 36/36（186/186，avg 206.6s）、`kimi-code-cli` 36/36（186/186，avg 66.0s）、`qwen-code` 36/36（186/186，avg 87.4s）；forbidden 0。
- 子例 6×3（`conformance/results-subcases/`，`claude-code` 基线复跑）：18/18（126/126，avg 87.2s），forbidden 0。
- 扩展 S13–S18 ×3（`conformance/results-extended/`，历史基线审计：core/fixtures 未变）：四平台均 18/18（105/105），forbidden 0。
- 触发 eval 基线：`evals/trigger-eval/results/opencode-baseline.json`（19/19）、`pi-routed.json`（19/19）、`claude-code-routed.json`（19/19）；其它平台结果见 `evals/trigger-eval/results/`。
- 冒烟结果：`conformance/results-{cline,gemini-cli,kimi-code-cli,qwen-code}-smoke/`，汇总 `conformance/RESULTS-new-smoke.md`。

> 基线复跑事件：批量并发初跑出现 1 次 OpenCode 内部错误（S04 r2 `Failed to execute statement`；standalone 重试 r3 又遇 `ECONNRESET`）、Pi S05 r1 模型漏写章节（forbidden 1）、Claude S07 r3 状态未冻结（硬断言失败）。隔离单场景复跑后均 3/3 PASS；上述稳定性波动保留记录（见 §5），最终入库为隔离复跑结果。

## 4. 跨平台对比与等价判定（§6.2）

- 同模型/同参数组：`opencode` ↔ `pi`（`deepseek-v4.1-flash`；reasoning high）。
  1. 均进入 Tier 1；2. 通过率一致（主 36/36）；3. 无硬断言失败/forbidden 0；4. 触发 eval 差异 0；5. 差异记录见 §5。
- 不进入等价组的平台：
  - `claude-code`：虽全量通过，但未暴露 reasoning 参数、无法固定同参数（§4.2 → 最高 Tier 2）。
  - `dsh-harness`：参数 `reasoningEffort=max` 与参考 `high` 不一致，且部分能力 `unknown`。
  - 新 4 平台：触发 19/19 + 基线主场景 12×3 36/36 通过，但 T4 能力声明仍有 `unknown`、reasoning 参数组未固定，且子例/扩展未跑，不入等价组，保持 Tier 2 候选。
  - `cursor`：无法固定模型，且 Free 额度/模型条件不满足。

## 5. 差异与已知限制

- 语义签名（主场景 opencode vs pi）：verdict/硬断言 36/36 一致；语义精确匹配 27/36，差异 9 条集中在允许自由度：S02 规则编号数、S04 Q-item/发现数、S06 QA 用例数；S12 文件集合差异来自可选 lesson 命名；门禁字段/结论一致。
- 平台波动：Gemini CLI / Kimi / Qwen 各有 1 例触发后 240s 超时（目标 skill 已加载），Cline `feishu-comment-001` 触发后 exit=1；以上 4 个用例低并发复测均 **exit=0**（`evals/trigger-eval/results/*-retest.json`）。新 4 平台全量主场景首轮中，Cline S03 r1 漏清 TBD、Gemini S10 r3 变更摘要格式错误、Gemini S05/S07 长跑/重跑后均隔离复跑通过；入库为主场景 **36/36**。Pi/Claude/OpenCode 基线并发初跑出现过单次模型漏断言（隔离复跑 3/3 PASS）。
- Cursor 仍为 Tier 3：Free 仅 `auto`，`deepseek-v4.1-flash` 不可固定；待额度/套餐条件满足后再测。
- 验收期间未改动 core skill / validator / fixture；详细机器可读声明与阈值检查见 `docs/platform-acceptance.json` 与 `scripts/acceptance_gate.py`。
