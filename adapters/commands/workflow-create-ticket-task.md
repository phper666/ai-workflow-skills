---
description: 创建单个任务/子任务 ticket（Task/Subtask；按团队载体配置收集字段→预览→确认→创建；不拆整套需求）
---
用户通过 `/workflow-create-ticket-task` 或自然语言「创建任务 ticket / 建个任务」触发。参数：`$ARGUMENTS`

本命令只创建一个 Task/Subtask ticket，不代替 `/workflow-create-ticket-story` 的需求拆单，不自动 commit/push/关单/指派。

1. 加载 `phper666-teamflow-story-to-contract` 的载体适配说明（`adapters/carrier/README.md` 与目标平台 adapter）与 `core/templates/ticket.md`；若需要 bug ticket，改用 `/workflow-create-ticket-bug`。
2. 定位文档仓与业务：
   - 当前目录或父目录含 `workflow.config.json`/`docs/spec/团队配置.md` → 文档仓；当前是代码仓时用 `.workflow/local-docs.json` 或 `layout_setup.py where` 找；找不到/多业务歧义时用提问工具问，不猜。
   - 读 `docs/spec/团队配置.md` 的 `platform`、`ticket 载体`；按成员目录/roles 仅提供负责人候选，不拍板。
3. 从 `$ARGUMENTS` 解析字段；缺失关键项逐项用提问工具问（一次只问缺的，不猜）：
   - 标题（一句话，≤50 字）
   - 模块、需求标识（slug；关联需求时填）
   - 父 Story / 父 ticket（`--parent-story <STORY-KEY 或 URL>`；**Subtask 必填**，Task 可选）；若给了需求标识且未显式给父 Story，先读 `docs/spec/inputs/<slug>.json` 的 `ticket` 映射（`short_id`/`canonical_ref`/`url`）向用户展示建议并确认，不猜
   - 类型：`Task` 或 `Subtask`（按载体类型映射，默认 Task）
   - 描述/验收要点（DoD）
   - 优先级（可选，未给写「待确认」）
   - 负责人（可选；未指定保持未指派/待确认，不自动指派）
4. 生成完整 ticket 草稿（含类型/标题/描述/验收/父 Story/模块/需求标识（slug）/优先级/负责人），展示目标载体与将执行操作，要求用户明确确认（如回复 `y`）后才创建。
5. 创建：
   - **local-file**：使用确定性脚本（先不带 `--confirm` 预览，用户确认后加 `--confirm`；Subtask 缺 `--parent-story` 会被脚本拒绝）：
     ```bash
     python3 <ai-workflow-skills>/scripts/ticket_create.py create --repo <docs-repo> \
       [--business <id|alias>] --type Task|Subtask --module <模块> --slug <需求标识|—> \
       --title "<标题>" [--parent-story <STORY-KEY 或 URL>] [--description "<描述>"] \
       [--acceptance "<验收/DoD>"] [--priority <优先级>] [--assignee <成员id>] [--confirm]
     ```
     脚本自动生成不重复编号（`T-<business>-NNN`，与 `ticket_ai.py next_local_key` 同规则）、写 `<docs_root>/<ticket 载体 id>/<KEY>.md`（`父 ticket` 字段记录父 Story）并回读；不覆盖已有文件。不要在命令里手工拼文件。
   - **外部 PM 载体**：按目标平台 carrier adapter 的 `createItem` 语义创建（传 title/description/type/assignee/parent 等字段，按平台映射）；支持父项的载体（如 Jira Sub-task / TAPD 子需求 `parent_id`）传 parent；不支持父 Story 层级的载体（如飞书任务清单当前 createItem 只按 tasklist 建任务）把 `关联 Story: <key/url>` 写入 description/extra/custom_fields 并在汇报中说明，不得静默丢弃 `--parent-story`；创建前用 `listItems`/搜索防重复；创建后回读 key/URL；失败输出载荷/错误，不盲重试。
6. 汇报 ticket key/URL/路径、创建/跳过原因、待确认项；不自动改父状态/关单/commit/push。
