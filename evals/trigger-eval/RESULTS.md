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
