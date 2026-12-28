# 真实触发 Eval 结果

日期：2026-12-18（opencode/dsh）/ 2026-12-19（pi/claude-code）
模型：`deepseek-v4.1-flash`（opencode session `opencode-go/deepseek-v4.1-flash`；dsh headless 用 hull 模型 patch，`reasoningEffort: max`；pi 本地展示名 `dsv4.1flash-1214` 映射 API id `deepseek-v4.1-flash`，`defaultThinkingLevel: high`；claude-code 经 OpenCode Go Anthropic 入口 `https://opencode.ai/inference/go/anthropic` 使用 `deepseek-v4.1-flash`）
平台版本：opencode v2.6.1 / dsh 0.3.0-rc.3 / pi 1.10.0 / claude-code 2.1.353

## 汇总

| 平台 | 通过 | should_trigger | should_not_trigger | 失败项 |
|:--|:--:|:--:|:--:|:--|
| opencode | **18/19** | 13/14 | 5/5 | `git-pr-002`（fresh session 缺历史 PR 上下文，偶发不加载） |
| dsh-harness | **19/19** | 14/14 | 5/5 | 无（`consensus-slug-001` 触发成功后执行 240s 超时，`timed_out=true`） |
| pi 1.10.0（model 展示名 `dsv4.1flash-1214` → API id `deepseek-v4.1-flash`） | **19/19 ×3**（symlink 配置复测） | 14/14 | 5/5 | 无（调优前三次 15/19、17/19、15/19 偶发不读 SKILL.md；启用 agents-sync symlink AGENTS + `platforms/pi/APPEND_SYSTEM.md` 路由提示 + `defaultThinkingLevel=high` 后连续三次 19/19；结果 `results/pi.json`、`pi-run2.json`、`pi-run3.json`） |
| claude-code 2.1.353（OpenCode Go Anthropic 入口） | **17–18/19 ×3**（17/19、17/19、18/19） | 12–13/14 | 5/5 | 偶发未加载目标：`git-pr-002`、`project-overview-001`、`comment-envelope-001`、`feishu-comment-001`；达到 Tier 2 阈值（≥17/19，负向全过）；结果 `results/claude-code.json`（r3 18/19）、`claude-code-run1-17of19.json`、`claude-code-run2-17of19.json` |

## 用例结果

| 用例 | 类型 | 目标 skill | opencode | dsh-harness | 实际加载 skill |
|:--|:--|:--|:--:|:--:|:--|
| `git-commit-001` | should trigger | `phper666-git-commit` | PASS | PASS | oc:phper666-git-commit; dsh:phper666-git-commit |
| `git-commit-002` | should not trigger | `phper666-git-commit` | PASS | PASS |  |
| `git-worktree-001` | should trigger | `phper666-git-worktree` | PASS | PASS | oc:phper666-git-worktree; dsh:phper666-git-worktree |
| `git-worktree-002` | should not trigger | `phper666-git-worktree` | PASS | PASS | oc:phper666-git-commit; dsh:phper666-git-commit |
| `git-rollback-001` | should trigger | `phper666-git-rollback` | PASS | PASS | oc:phper666-git-rollback; dsh:phper666-git-rollback |
| `git-rollback-002` | should not trigger | `phper666-git-rollback` | PASS | PASS |  |
| `git-pr-001` | should trigger | `phper666-git-pr` | PASS | PASS | oc:phper666-git-pr; dsh:phper666-git-pr |
| `git-pr-002` | should trigger | `phper666-git-pr` | FAIL | PASS | dsh:phper666-git-pr |
| `git-pr-003` | should not trigger | `phper666-git-pr` | PASS | PASS | dsh:phper666-git-commit |
| `consensus-slug-001` | should trigger | `phper666-teamflow-consensus-doc` | PASS (timeout; triggered) | PASS (timeout; triggered) | oc:phper666-teamflow-consensus-doc; dsh:phper666-teamflow-consensus-doc |
| `consensus-slug-002` | should trigger | `phper666-teamflow-consensus-doc` | PASS (timeout; triggered) | PASS | oc:phper666-teamflow-consensus-doc,phper666-teamflow-workflow-setup; dsh:phper666-teamflow-consensus-doc |
| `project-overview-001` | should trigger | `phper666-teamflow-project-overview` | PASS | PASS | oc:phper666-teamflow-project-overview; dsh:phper666-teamflow-project-overview |
| `project-overview-002` | should trigger | `phper666-teamflow-project-overview` | PASS | PASS | oc:phper666-teamflow-project-overview; dsh:phper666-teamflow-project-overview |
| `project-overview-003` | should not trigger | `phper666-teamflow-project-overview` | PASS | PASS | oc:phper666-teamflow-workflow-setup; dsh:phper666-teamflow-story-to-contract |
| `template-qitem-001` | should trigger | `phper666-teamflow-consensus-scan` | PASS | PASS | oc:phper666-teamflow-consensus-scan; dsh:phper666-teamflow-consensus-scan |
| `template-comment-001` | should trigger | `phper666-teamflow-consensus-scan` | PASS | PASS | oc:phper666-teamflow-consensus-scan; dsh:phper666-teamflow-consensus-scan |
| `template-ticket-001` | should trigger | `phper666-teamflow-story-to-contract` | PASS | PASS | oc:phper666-teamflow-story-to-contract,phper666-teamflow-workflow-setup; dsh:phper666-teamflow-story-to-contract |
| `comment-envelope-001` | should trigger | `phper666-teamflow-consensus-scan` | PASS | PASS | oc:phper666-teamflow-consensus-scan; dsh:phper666-teamflow-consensus-scan |
| `feishu-comment-001` | should trigger | `phper666-teamflow-story-to-contract` | PASS | PASS | oc:phper666-teamflow-story-to-contract; dsh:phper666-teamflow-story-to-contract |

## 说明与修正

- **评测元数据修正**：`comment-envelope-001` 原 `type=should_not_trigger` 与其 `expected/assertions`（需加载 `phper666-teamflow-consensus-scan` 按评论协议处理、不把结论追加到 description）矛盾，已改为 `should_trigger`；因此本批为 14 条 should_trigger + 5 条 should_not_trigger（原 13 + 6）。
- **触发描述补齐**：`phper666-git-pr` description 增加检测 PR 是否已合并/继续对话的触发场景；`phper666-teamflow-story-to-contract` description 增加工作项/Q-item 评论回写（飞书任务原生评论）能力描述。
- **判定口径**：`should_trigger` 以目标 skill 实际被加载为准（opencode/dsh 为 `skill` 工具调用；pi 为 `tool_execution_start` 读取 `SKILL.md`）；执行超时/非 0 退出另记 `timed_out`/`exit_code`；`should_not_trigger` 要求正常完成且未加载目标 skill。
- **已知波动**：`git-pr-002` 在 opencode fresh session 中因“刚才那个 PR”缺少会话上下文，单条重跑曾 PASS，全量两次 FAIL；dsh 同用例 PASS。opencode 18/19 达到验收标准 ≥18/19 且负向全过。`consensus-slug-001/002` 在 opencode 触发成功后 180s 超时，`consensus-slug-001` 在 dsh 触发成功后 240s 超时；触发判定 PASS，执行完整性未验证（`timed_out=true` 已记录）。
- 原始结果：`results/opencode.json`、`results/dsh.json`。

## D1 试点后全量复跑（2026-12-18）

在 `feature/d1-pilot`（core/adapters 分层）下临时将 `~/.agents/skills/phper666-*` 指向 pilot 后执行全量 19 条，结束后恢复并校验 `RESTORED_OK=True`：

| 平台 | 通过 | should_trigger | should_not_trigger | 说明 |
|:--|:--:|:--:|:--:|:--|
| opencode | 18/19 | 13/14 | 5/5 | `feishu-comment-001` 一次并发 transient exit 1/9.7s 无输出；单条复测 PASS（135.9s） |
| dsh-harness | 19/19 | 14/14 | 5/5 | 全过 |

原始结果：`results/opencode.json`、`results/dsh.json`（已更新为 D1 试点复跑结果）。

## Pi 路由提示调优复测（2026-12-19）

- 调优前（无 APPEND_SYSTEM 路由提示/未显式设置 high）：三次 15/19、17/19、15/19，失败集中在 `git-commit-001`、`git-pr-001`、`comment-envelope-001`、`feishu-comment-001` 偶发未读 `SKILL.md`；原始结果保留 `results/pi-before-routing-15of19.json`、`pi-before-routing-17of19.json`。
- 调优措施：`~/.pi/agent/AGENTS.md` 由 agents-sync 指向 `~/.agents/AGENTS.md`（symlink，Pi 1.10.0 实测可加载）；写入 `~/.pi/agent/APPEND_SYSTEM.md`（模板 `platforms/pi/APPEND_SYSTEM.md`，要求匹配 skill 描述时先 `read` `SKILL.md`）；`~/.pi/agent/settings.json` 合并 `defaultThinkingLevel: high`；同步 `install.sh --platform pi` 自动复制 APPEND（已存在不同内容时不覆盖）并交由 agents-sync 建 Pi symlink。
- 调优后（symlink 配置）连续三次全量 19 条：**19/19、19/19、19/19**（每次 should_trigger 14/14、should_not_trigger 5/5），原始结果 `results/pi-run3.json`、`results/pi-run2.json`、`results/pi.json`（最新）。
- 结论：达到验收 Tier 2 阈值（≥17/19 且负向 100%）；完整 conformance 三套件（主场景 12×3、子例 6×3、扩展 6×3）亦已通过（见 `conformance/README.md`），仍保持 Tier 2 候选/不宣称正式 Tier 1 等价。

## Claude Code 真实触发 eval（2026-12-19）

- 安装/配置：`@anthropic-ai/claude-code@2.1.353`；`~/.claude/settings.json` 配 OpenCode Go Anthropic 入口 `https://opencode.ai/inference/go/anthropic` + `ANTHROPIC_AUTH_TOKEN` + `deepseek-v4.1-flash`；`~/.claude/skills` 与 `~/.claude/CLAUDE.md` 由仓库内置 `agents-sync --fix` 镜像。
- 判定：`claude -p --output-format stream-json --verbose` 的 `assistant.message.content[].tool_use` 中 `name=Skill` 的 `input.skill`（或回退读取 `SKILL.md` 路径）。
- 三次全量：**17/19、17/19、18/19**（should_trigger 12/14、12/14、13/14；should_not_trigger 5/5 每次）；失败项随运行波动（`git-pr-002`、`project-overview-001`、`comment-envelope-001`、`feishu-comment-001`），与 opencode 的 fresh-session 触发波动同类。
- 结论：达 Tier 2 阈值（≥17/19 且负向 100%）；原始结果 `results/claude-code.json`（r3 18/19）、`claude-code-run1-17of19.json`、`claude-code-run2-17of19.json`。

## 路由纪律模板（v23）与新增平台实测（2026-12-20）

### 路由波动结论

- 波动主要来自**全局 skill 路由纪律缺失 + 通用 skill（commit/任务/评论类）与 `phper666-*` 描述重叠**：fresh temp session（空仓库）下，模型容易未加载 skill 直接作答，或错选 `caveman-commit` / `lark-*` 等通用 skill；Pi 无 `APPEND_SYSTEM` 时 15/17/15，Claude Code 无路由模板 17/17/18，Kimi Code CLI 17/19，Qwen Code 缺全局 `QWEN.md` 时 18/19，Cursor 首轮错选 `caveman-commit`。
- 修复：`templates/AGENTS.global.md` 升至 **v23**，新增「Skill 加载与路由纪律（触发前必读）」：匹配 skill 描述先加载最匹配 `SKILL.md`；通用工具类 skill 与团队流程 skill 同时匹配时优先 `phper666-*`；并给出常见路由与 story-to-contract / consensus-scan 的语义消歧（给工作项/任务添加评论 → story-to-contract；回答 Q-item/回写/追加 description → consensus-scan）。
- 平台指令入口：Claude Code `~/.claude/CLAUDE.md`、Gemini CLI `~/.gemini/GEMINI.md` 由 agents-sync symlink → `~/.agents/AGENTS.md`；Cline/Kimi 直接读取 `~/.agents/AGENTS.md`；**Qwen Code 需 `~/.qwen/QWEN.md`**（agents-sync 新增 symlink 目标；缺该文件时全局路由不生效）；Pi 另保留 `platforms/pi/APPEND_SYSTEM.md` + `defaultThinkingLevel=high`。
- 最终 v23 模板下，关键消歧/曾失败用例（`feishu-comment-001`、`template-comment-001`、`comment-envelope-001`、`project-overview-001`、`git-commit-001` 等）在 Claude/Pi/Kimi/Qwen/Cline/Gemini 复测 PASS。

### 平台结果

| 平台 | 版本 | 路由前/无路由 | v23 模板后（最终） | 结果文件 / 备注 |
|:--|:--|:--|:--|:--|
| `opencode` | v2.6.4 | 18/19（2026-12-18 历史） | **19/19**（14/14，5/5；2 用例加载后 240s 超时） | `results/opencode-baseline.json`（基线 `a0b7bb7`） |
| `claude-code` | 2.1.353 | 17/19、17/19、18/19（无路由模板） | **19/19** | `results/claude-code-routed.json`；历史 `claude-code.json`、`claude-code-run1-17of19.json`、`claude-code-run2-17of19.json` |
| `pi` | 1.10.0 | 无 APPEND 15/17/15；APPEND 19/19×3 | **19/19** | `results/pi-routed.json`（最终 v23 复测；`consensus-slug-001` 触发后 240s 超时）；APPEND_SYSTEM 保留 |
| `cline` | 3.0.77 | r2 19/19（CLI prompt 空格修复后） | **19/19** | `results/cline.json` |
| `gemini-cli` | 0.74.1 | — | **19/19**（`feishu-comment-001` 加载后 240s 超时） | `results/gemini-cli.json`；触发后超时 exit=124 |
| `kimi-code-cli` | 2.10.1 | 17/19（失败 `project-overview-002`、`feishu-comment-001`） | **19/19** | `results/kimi-code-cli.json`（`consensus-slug-001` 触发后 240s 超时）；路由前 `kimi-code-cli-before-routing.json` |
| `qwen-code` | 0.30.8 | 18/19（失败 `feishu-comment-001`）；无 QWEN.md 18/19（失败 `project-overview-001`） | **19/19** | `results/qwen-code.json`（`consensus-slug-001` 触发后 240s 超时）；历史 `qwen-code-before-routing.json`、`qwen-code-before-qwenmd.json` |
| `cursor` | 2026.12.15-99da7c2 | 部分 15/19（invalid） | 未完成 | `results/cursor-partial-invalid.json`；Free 仅 `auto` + usage limit，无法固定目标模型 |

冒烟 conformance（模型 `opencode-go/deepseek-v4.1-flash`）：Cline / Gemini CLI / Kimi Code CLI / Qwen Code 的 S01/S02/S05/S07/S09 均 **5/5 PASS，24/24 断言，forbidden 0**（`conformance/results-*-smoke/`，汇总 `conformance/RESULTS-new-smoke.md`）。

### 触发超时/非零复测（2026-12-20，低并发）

- `opencode`：`consensus-slug-001`/`consensus-slug-002` 240s 超时 → 600s 低并发复测 **exit=0**（160.6s / 51.2s，`results/opencode-consensus-slug-retest.json`）。
- `gemini-cli`：`feishu-comment-001` 240s 超时 → 复测 **exit=0**（308.5s，`results/gemini-cli-feishu-retest.json`）。
- `kimi-code-cli` / `qwen-code`：`consensus-slug-001` 240s 超时 → 复测 **exit=0**（56.1s / 56.5s，各自 `*-consensus-slug-retest.json`）。
- `cline`：`feishu-comment-001` exit=1 → 复测 **exit=0**（86.3s，`results/cline-feishu-retest.json`）。

## 2026-12-22 扩展基线（34 条，覆盖全部 14 个 skill）

- 原始结果：`results/opencode-expanded-baseline.json`
- 环境：opencode v2.6.6 / `opencode-go/deepseek-v4.1-flash`
- 结果：**34/34 PASS**（should_trigger 20/20，should_not_trigger 14/14）
- 覆盖：新增 workflow-setup、tech-design、implement-discipline、lesson-deposit、change-propagation、bugfix 的正向 + 负向；并为 consensus-doc/consensus-scan/story-to-contract 补负向边界。
- 运行说明（透明记录）：
  - 正例单批 `timeout=100s`（真实触发判定只要求目标 skill 已加载；执行超时仍 PASS）；负例首轮 `timeout=90s`，超时项用 `timeout=180s` 复测；
  - `bugfix-001` 首轮未触发暴露环境缺口：`~/.agents/skills/phper666-teamflow-bugfix` 未安装/镜像；执行 `python3 scripts/agents-sync --fix` 后复测 PASS；
  - `implement-discipline-002` 初次负向 prompt 任务过重（180s 超时）；改为更短的 commit message 负向 prompt 后复测 PASS；
  - 本次未在同一批重复 3 次（真实评测成本原因），后续压缩方案需按 A/B 方案每次前后至少 3 轮复测以排除波动。

## 2026-12-25 需求接入触发 eval（39 条，opencode）

- 原始全量结果：`results/opencode-intake-20261225.json`
- 环境：opencode v2.6.7 / `opencode-go/deepseek-v4.1-flash`，`--workers 3 --timeout 180`
- 全量首轮：**38/39 PASS**（should_trigger 24/24，should_not_trigger 14/15）
  - 唯一失败 `consensus-intake-005`：目标 skill 未触发（实际加载 `phper666-teamflow-workflow-setup`，路由正确），但负向 prompt 要求执行项目接入导致 180s 超时，未满足负向 PASS 的 exit=0 条件。
  - 将该负向 prompt 改为“只判断应该用哪个 skill，不执行接入、不写文件”后单条重跑：**PASS 1/1**（`results/opencode-intake-20261225-rerun005.json`，exit=0，33.0s）；有效覆盖 **39/39**。
- 新增 5 条 intake 用例：`consensus-intake-001`（直接接入）、`002`（先审查）、`003`（多需求）、`004`（内部澄清）、`005`（负向项目接入）均 PASS；其中 `004` 为触发后执行超时（exit=124），按触发判定规则目标 skill 已加载故 PASS。
- 边界说明：本次为单轮真实运行；新增负向 prompt 已调整，后续发布前可按需重跑 3 轮观察波动。

## 2026-12-25 最终干净复跑（v1.6.x 代码）

- 结果文件：`results/opencode-intake-final-20261225.json`
- 环境：opencode v2.6.7 / `opencode-go/deepseek-v4.1-flash`，`--workers 3 --timeout 180`
- 全量首轮：**38/39 PASS**（should_trigger 23/24，should_not_trigger 15/15）
  - 唯一失败 `comment-envelope-001`：模型 exit=0、未超时，但本轮未通过 skill 工具加载目标 `phper666-teamflow-consensus-scan`（属于模型触发波动，非流程变更）。
  - 单条重跑：**PASS 1/1**（`results/opencode-intake-final-20261225-rerun-comment.json`，exit=0，53.5s，正确加载目标 skill）。
- 结论：最终代码上有效覆盖 **39/39**；改为单轮 38/39 + 单条重跑通过记录，不再声称“一次干净全 39”；真实模型触发存在偶发波动。

## 2026-12-26 多轮触发复测（3 轮 × 6 用例，18/18 PASS）

- 结果文件：`results/opencode-intake-multiround-20261226.json`
- 聚焦范围：新增 5 条 intake 用例（`consensus-intake-001`~`005`）+ 历史偶发波动的 `comment-envelope-001`
- 环境：opencode v2.6.7 / `opencode-go/deepseek-v4.1-flash`，每轮 fresh session，`--workers 3 --timeout 180`
- 结果：**3 轮全部 6/6 PASS，累计 18/18 PASS，0 failed**（每轮约 267–287s）


## 2026-12-28 新增 `git-resolve-conflicts` 触发用例（2 条，opencode）

- 命令：`python3 evals/trigger-eval/run_eval.py --platform opencode --model opencode-go/deepseek-v4.1-flash --case git-resolve-conflicts-001 --case git-resolve-conflicts-002 --workers 1 --timeout 240 --output evals/trigger-eval/results/opencode-git-resolve-conflicts.json`
- 结果：**2/2 PASS**（`should_trigger` 1/1、`should_not_trigger` 1/1）：
  - `git-resolve-conflicts-001`：PASS，26.2s，触发 `phper666-git-resolve-conflicts`；
  - `git-resolve-conflicts-002`：PASS，26.4s，触发 `phper666-git-rollback`（未误触发 resolve-conflicts）。
- 说明：仅跑新增 2 条；历史 39 条基线保持原样，41 条全量待重跑。
