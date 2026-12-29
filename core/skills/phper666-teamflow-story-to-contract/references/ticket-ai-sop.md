# AI 工单拆解 SOP（产品 ticket + BE/FE/QA 子任务）

> 目标：让 AI 读取已确认的 PRD/共识/Design/契约/QA，自动生成并（在授权与 adapter 就绪时）创建**产品需求 ticket + BE/FE/QA 子任务**，并回读校验、防重复、留链接。
>
> **当前实现状态（2026-12-28，schema v2）**：
> - 已实现 `scripts/ticket_ai.py` + `scripts/workflow_config.py`：支持方案 A 多业务文档仓（根 `团队成员目录.json` + `workflow.config.json` + 各业务 `docs/spec/团队配置.md`，ticket/q-item 目标按业务配置与白名单；预览输出 target 含 business/site/project_key/ticket/q_item）；
> - 负责人来源：`inputs/<slug>.json`（schema 2）的 `owners`（成员 id）+ `workstreams`；平台账号由 `团队成员目录.json` 的 `accounts[platform]` 解析（`local-file` 用姓名）；非 local-file 缺平台账号报 `MISSING_PLATFORM_ACCOUNT`，离职成员报 `MEMBER_LEFT`（`status=left` 拦截新分配）；不再从团队配置 `roles` 取姓名/账号；
> - `local-file` 载体已实现产品 ticket + BE/FE/QA 子任务的 `plan` / `apply`（预览、confirm/auto 策略、`createItem` 落盘、回读、防重复；重复 apply 全量复用）；
> - 其他载体（Jira/TAPD/飞书任务/GitHub/Linear/OpenProject）：带 `--adapter-command` 时 `plan` 先 `listItems`（按 business/module/slug 过滤并校验 key 属于目标项目）复用已有产品/子任务（重复执行不重复建单），`apply` 执行 `createItem` 并逐项 `readItem` 回读 key/parent（不匹配报 `READBACK_MISMATCH`）；无 adapter 时 apply 明确拒绝（禁止无 adapter 直接建单）；
> - ticket 映射：产品 ticket 创建/复用成功后，`apply` 将 `ticket:{platform,canonical_ref,short_id,url}` 写入 `docs/spec/inputs/<slug>.json`（方案 A 可选字段，不新建文件）；`short_id` 由 `scripts/ticket_identity.py` 按平台规范化（GitHub `issue-N`、Jira/Linear 原生键、OpenProject `wp-N`、TAPD `tapd-<id>`、飞书 `lark-<task_id>`、local-file `T-NNN`）；commit/PR 必须以 `Refs: <url>`（local-file 用 canonical_ref）强关联，禁止产品 ticket 用 `Closes/Fixes`；
> - `团队配置.md`（`ticket_automation` 策略）可解析 `product_ticket / subtasks / close_ticket`（缺省 confirm/confirm/never；close 固定 never）；`story-to-contract` 内置仅 BE 子任务预览/确认仍保留，统一入口用 `ticket_ai.py`；
> - q-item 目标：local-file 用 `qitem_local.py --repo docs-repo --business <business>` 从业务团队配置 `q-item 载体` 解析目录并默认 `Q-<business>-001` 前缀；非 local-file 载体拒绝（由对应平台 adapter 写入）；
> - 拆票规则：产品 ticket（PM）+ 按 `workstream × 角色 × owner` 各建 1 张子任务（无 workstream 则 `角色 × owner`；无 owner 的角色不建票）；同角色多人由 `workstreams` 分工覆盖每位 owner；仅 `owners` 中存在该角色才建对应子任务；
> - 换人同步：`ticket_ai.py apply --sync-assignees [--confirm]` 按最新 `inputs` 的 `owners/workstreams` 只更新**未完成** ticket 的负责人（`Done/Closed` 保留历史；同工作流命中多候选标 `skipped_ambiguous` 不猜）；local-file 直接改文件并回读；

## 0. 前提与安全边界

1. 工单平台已写入 `docs/spec/团队配置.md`，且平台 adapter 实现 `readItem` / `createItem` / `listItems` / `addComment`（见 `adapters/carrier/interface.md`）；自研平台需补 adapter；
2. 认证环境变量/凭据由人来配置，不写入仓库、不输出到日志；
3. **可配置策略 `ticket_automation`（已接入解析）**：在业务 `docs/spec/团队配置.md` 写：
   ```yaml
   ## 工单自动创建
   - product_ticket: confirm   # confirm（默认） | auto（显式授权）
   - subtasks: confirm         # confirm（默认） | auto（显式授权）
   - close_ticket: never       # 固定 never，禁止自动关闭/改 Done
   ```
   未配置一律回退 `confirm/confirm/never`；`auto` 仅项目级显式配置且用户授权后生效；任何模式都不自动关闭父 ticket/子任务；
   > 口径区分：`close_ticket: never` 约束拆单/建单自动化阶段**不得自动**关单或改父状态；上线验收通过后（合并后 QA/staging 验证 + 用户明确确认）的 Verify→Done 属于步骤 10 的独立人工确认动作，不属于 ticket automation，且必须留 `--note` 证据，不得在交付就绪核验/合并前调用。
4. **方案 A 多业务解析（已实现）**：文档仓根 `workflow.config.json` 登记 `businesses`（`display_name/docs_root/aliases/owners/code_repos`）；载体配置留在每个业务 `docs_root/docs/spec/团队配置.md`（`platform` + `ticket 载体` + `q-item 载体`）。`ticket_ai.py` 支持 `--business <id|alias>` 或 `--parent CXG-100` 反查业务，未知/歧义/跨业务 parent 前缀直接拒绝；禁止全局默认项目；
5. **禁止猜测负责人、优先级、标签、项目字段**——必须来自团队配置/用户确认；负责人未确定可先留空并标注；
6. 创建前必须先查已有父/子 ticket 防重复；创建后必须回读校验；写操作失败不盲重试。

## 1. 输入

- 需求标识（slug）与产品需求 ticket（可选；不存在则先创建草稿）
- PRD/原型链接
- 共识文档路径 + 版本（Gate A 通过）
- Design Review 文档路径/状态（frozen）
- 契约 md + OpenAPI（冻结或待冻结状态按模式判断）
- QA 验收用例矩阵路径
- `docs/spec/团队配置.md`（载体标识/平台/ticket_automation 策略）与根 `团队成员目录.json`（成员 id/姓名/能力/多平台账号/在职状态）
- `docs/spec/inputs/<slug>.json`（schema 2：`owners`、`lead`、`workstreams`、`cross_team`）
- 代码仓链接（BE/FE 仓库、分支/PR 约定）

## 2. 标准流程

命令入口（方案 A）：
```bash
# 预览（不写平台）；local-file 或外部载体均先输出 operations/草稿
bash scripts/ticket-ai.sh plan --repo docs-repo --business cxg \
  --parent CXG-100 --module coupon --slug m1 --title "优惠券自动选券" \
  --design docs/design/... --contract docs/api/... --qa docs/qa/...
# local-file 确认后创建（需 --confirm；策略 auto 也显式 apply）
bash scripts/ticket-ai.sh apply --repo docs-repo --business internal \
  --module coupon --slug m1 --title "优惠券自动选券" --confirm
# 其他载体：plan 得到 operations；apply 通过外部 adapter 命令执行并回读
bash scripts/ticket-ai.sh apply --repo docs-repo --business cxg ... --confirm \
  --adapter-command "<platform-adapter-command>"
```

```text
1. 读团队配置 + 工单载体 adapter；确认当前用户/权限
2. 若产品 ticket 已存在：readItem + 读 children，先做去重检查
   若不存在：AI 生成产品 ticket 草稿（标题/描述/AC/文档链接/依赖/优先级）
            → 产品确认（或按已授权策略直接创建）→ createItem → 回读校验拿到 key/url
3. AI 读取 产品 ticket + PRD/共识/Design/契约/QA，生成 BE/FE/QA 子任务草稿表
4. 预览给产品/技术负责人/各角色负责人确认（字段、负责人、依赖、AC）
5. 检查已有同模块子任务，防重复（存在则更新/复用，不重复建单）
6. createItem(parent=product ticket, type=子任务, title/description/assignee...)
7. 回读每个子任务校验：parent 挂载、编号、标题、描述、负责人、文档链接、AC
8. 输出创建结果清单（key/url/parent/role/assignee）+ 失败/跳过项；写入记录/链接

adapter 协议（`--adapter-command`，stdin 单条 operation JSON，stdout JSON）：
- `listItems`: `{"action":"listItems","target":{...},"filters":{"business":"cxg","module":"coupon","slug":"m1"}}` → `{"ok":true,"items":[{"key":"CXG-100","kind":"product_ticket","module":"coupon","slug":"m1","role":"PM","parent":null}]}`
- `createItem`: `{"action":"createItem","kind":"product_ticket|subtask","target":{...},"fields":{...}}` → `{"ok":true,"key":"CXG-101","url":"..."}`
- `readItem`: `{"action":"readItem","key":"CXG-101","target":{...}}` → `{"ok":true,"item":{"key":"CXG-101","parent":"CXG-100"}}`
```

## 2.5 拆票与分派规则（schema v2）

- **票从需求负责人派生，不从团队名册派生**：`build_ticket_specs` 读 `inputs/<slug>.json`；`owners.pm` 建产品 ticket；`owners.be/fe/qa` 建子任务；某角色无 owner 则该角色不建票。
- **单人单票**：`owners.<role>` 单人 → 1 张该角色子任务，标题 `[ROLE·姓名] <module>-<slug>：<标题>`。
- **workstream 拆票**：`workstreams` 中某角色有 `be/fe/...` 时，按「每个 workstream × 该角色每位 owner」各建 1 张子任务；标题 `[ROLE·姓名][<ws_id>] <module>-<slug>：<ws_name>`；描述带工作范围与负责人（`姓名（id）`）；`workstreams.owners` 的 id 必须在 `owners.<role>` 内，且多人角色的每位 owner 都必须被至少一个 workstream 覆盖（`validate-intake` 强校验）。
- **跨团队**：对方业务子需求 B 用其业务 `ticket_ai.py --business <对方业务> --slug <B slug>` 拆票，B 的 `parent` 写回 A 的 slug（`inputs/B.json` 的 `parent`）；A 的 ticket 描述引用 `cross_team` 的 `sub_slug/business/contact/ticket`；A 拆票只在 A 业务内生成 A 的负责人票，不代建 B 票。
- **人员变更**：改 `inputs` 的 `owners`（或 `workstreams`）→ `apply --sync-assignees` 预览待改清单 → `--confirm` 只更新未完成 ticket（`Done/Closed` 不动，保留历史归属）；`lead` 变更时人工同步 Design §0 与工单协调人，不在 sync 自动改文件内容。
- **离职/请假**：`status=left` 成员被 `validate` 报 `MEMBER_LEFT`、`impact` 列出全部引用（团队配置/owners/lead/workstreams/cross_team/ticket），由负责人人工替换（不自动顶替）；请假不改目录，只临时改未完成 ticket 负责人。
- **平台账号**：远端 `assignee` 用 `accounts[platform]`（Jira/TAPD/飞书/Linear 等），缺账号报 `MISSING_PLATFORM_ACCOUNT`（在 `workflow_config.py validate` 中为 warning、在拆票时阻断）；`local-file` 落 `- 负责人：姓名` 与 `- 负责人ID：<id>`。
- **工单模板字段**：本地 ticket 固定含 `编号/标题/类型/角色/父 ticket/模块/需求标识/工作流/状态/优先级/负责人/负责人ID/团队`；远端 fields 含 `assignee/assigneeId/assigneeName/assigneeMemberId/team/workstream/labels: <business>,<module>,<slug>,<ROLE>,member:<id>,workstream:<ws>`。

## 3. 工单模板

### 3.1 产品需求 ticket（Story）

```text
标题：<模块>-<需求标识>：<一句话目标>
类型：Story（产品需求）
描述：
  ## 背景与目标
  ## 范围（做） / 非目标（不做）
  ## 验收标准（AC；编号 ACC-<需求标识>-NN）
  ## 文档链接
  - PRD：<链接>
  - 共识：<路径 @ 版本>
  - Design Review：<路径>（frozen）
  - 契约/OpenAPI：<路径>
  - QA 验收用例：<路径>
  ## 依赖与风险
  ## 待确认事项 / Q-items
```

### 3.2 子任务模板

| 子任务 | 标题 | 描述必须包含 | DoD |
|:--|:--|:--|:--|
| BE | `[BE] <模块>-<需求标识>：后端实现` | 范围/接口/数据/逻辑、AC、Design/契约/QA 链接、依赖、风险 | 代码+单测/接口测试通过；实现记录；契约对齐 |
| FE | `[FE] <模块>-<需求标识>：前端实现/对接` | 页面/交互/字段/状态、Design/契约/UI 规范链接、AC、依赖 | 代码+测试/自测；联调通过；视觉规范符合 |
| QA | `[QA] <模块>-<需求标识>：测试与验收` | 测试范围、QA 用例矩阵链接、环境/数据要求、AC/风险、缺陷流程 | 用例执行 PASS/FAIL/BLOCKED + 证据；准出结论 |

## 4. AI 指令模板

### 4.1 产品 ticket 创建（草稿/预览）

```text
你是产品需求整理助手。根据已确认的 PRD <path>、共识 <path @ vX.Y>、Q-items 闭环结果、Design/契约/QA 链接，生成 1 个产品 ticket 草稿。
输出：标题、类型、描述（按 3.1 模板）、建议优先级/负责人/标签（如来源不明确写“待确认”）、所有文档链接、待确认项。
禁止编造未在文档中出现的需求；完成后只输出预览，不要直接写工单平台（除非已明确授权自动创建）。
```

### 4.2 子任务拆解（BE/FE/QA）

```text
你是技术负责人/交付助手。请根据产品 ticket <key/url>、PRD、共识 <version>、Design Review <path/state>、契约 <path>、QA 用例 <path>、团队配置 <path>，按 3.2 模板拆出 BE/FE/QA 子任务草稿。
要求：
- 每个子任务都必须有：标题、范围、依赖、AC、文档链接、DoD、建议负责人（仅用团队配置中已确认映射，否则写“待确认”）
- 检查现有子任务列表避免重复；若已有同模块子任务，输出“复用/更新”而不是新建
- 遵守 Design + 契约 frozen 的实现前置门禁；若文档未 frozen，只输出“尚不可开发”的风险提示
输出：Markdown/JSON 预览表 + 创建顺序；等确认后再调用 createItem。
```

## 5. 幂等、失败与验证

- **幂等**：创建前按父 ticket、标题/模块、现有 children、文档链接查重（外部载体用 `listItems` 的 module/slug 复用；local-file 扫描 ticket 文件）；重复执行应返回已有 key，不重复建单；
- **回读**：创建后必须 `readItem`/`listItems` 回读核对 parent、类型、标题、描述、负责人、链接；
- **失败**：字段/权限/网络失败输出原因与已完成清单，不重复盲重试；已创建项不删除，人工接管补齐；
- **记录**：在 `docs/records/<id>-<slug>-record.md` 或 ticket 评论记录子任务 key/url、创建人、时间、异常项；
- **非目标**：本 SOP 不自动改父 ticket 状态、不自动关闭子任务、不替代产品需求判断。

## 6. story-to-contract Phase 9：单 BE 子任务预览/受阻创建

> 入口/门禁仍写在 `story-to-contract/SKILL.md` Phase 9；本 SOP 承载细则与模板。

- 自动进入提示条件：工作项范围、共识规则、验收编号可追溯；未关闭 P0=0（P1/P2 保留）；Markdown/OpenAPI 已完成两轮内验证；Design Review 文档已 frozen 且契约已冻结（Design-first 默认先设计评审后冻结契约；Contract-first 可选先冻结契约再产出 Design；两者缺一不得提示创建/开发）；父工作项平台支持子任务。Design 未通过/frozen 时停留在评审/设计阶段，不进入实现子任务创建。
- 用户明确说“创建子任务”或传 `--create-task` / 同义指令：即使存在 P0 也进入本阶段；必须把任务标记为受阻，描述顶部列出未关闭 P0、受影响接口/字段和“不得实现未决部分”的限制。创建不代表 P0 已关闭，不得把待确认内容固化为实现；P1/P2 不阻止提示。
- 子任务范围：仅为当前后端工作生成最小完整子任务，标题 `后端：<模块能力>`（API、应用/领域逻辑、持久化、外部适配、安全和后端测试）；契约文档是任务输入和交付物，不另拆独立“契约”子任务；不替 FE/QA/其他角色创建子任务。
- 描述必须含（结构按 `core/templates/ticket.md`，评论协议见 `core/templates/comment.md`）：父工作项 Key 和契约路径；范围与非目标；负责接口/场景；共识规则与验收编号；完成标准和验证要求；依赖关系、全部 P0/P1/P2 待确认项及对应契约影响。
- 执行顺序：
  1. 预览标题、类型、当前已认证用户经办人、描述摘要、依赖和待确认项；有 P0 明确显示“任务可创建但当前受阻”；不得用父工作项经办人或团队成员代替当前用户。
  2. 按仓库要求的危险操作确认格式，要求用户明确回复 `y`。
  3. 收到 `y` 后调用 `adapter.createItem(parentRef, { title, description, type, assigneeId })`；平台差异见 `adapters/README.md` 与对应 carrier adapter。
  4. 不修改父工作项状态，不把子任务分配给其他成员。
  5. 创建后重新读取父工作项和子任务核对结果；失败报告原因，不用不同标题重复创建。
  6. 创建前检查父工作项现有子任务；已有同模块 `BE` 子任务时停止创建并报告其 Key，除非用户明确要求在预览后更新现有任务。
- 自动流程中若存在未关闭 P0：输出“当前存在 P0，默认不主动创建后端子任务”，列出对应待确认项/开放问题；用户随后明确要求时按上述受阻任务流程预览并确认；P1/P2 不阻止提示。

## 7. local-file 工单实体与状态更新

- 创建产品 ticket + BE/FE/QA 子任务实体：
  `python3 scripts/ticket_ai.py plan --repo . --module <模块> --slug <需求标识> --title "<标题>" ...`
  `python3 scripts/ticket_ai.py apply --repo . --module <模块> --slug <需求标识> --title "<标题>" --confirm`（`T-*.md` 落在团队配置的 ticket 载体目录，支持复用/回读防重复）。
- 上线验收状态更新（仅合并后 QA/staging 上线验收通过且用户/产品负责人明确确认，Verify→Done）：
  `python3 scripts/ticket_ai.py status --repo . [--business <id|alias>] --ticket-key <T-xxx> --status Done --confirm --note "上线验收通过"`
  （目前 `status` 仅支持 local-file 载体；多业务文档仓需 `--business`；Done 仅允许从 Verify 流转且必须带 `--note`；`--confirm` 是执行确认标记，不替代人工确认；外部载体仍由平台 adapter 经确认后更新状态）。脚本会原子改状态并回读验证，重复设置为同状态为 noop。
- 交付就绪核验（合并前）阶段 ticket 保持 Verify；不得以“local-file 无 PM adapter”为由跳过状态记录，也不得提前置 Done。
