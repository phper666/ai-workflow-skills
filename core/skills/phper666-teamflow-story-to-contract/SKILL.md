---
name: phper666-teamflow-story-to-contract
metadata.source: https://github.com/phper666/ai-workflow-skills
description: 从项目管理工具的工作项（Story/Task/Bug）和仓库共识文档+现有代码生成或更新前后端共享的接口契约文档。支持对同一工作项重复执行并按当前共识、待确认项决策、代码、OpenAPI 和其他契约增量收敛已有文档。没有未关闭 P0 时询问是否创建后端实现子任务。用户明确要求创建时，即使存在 P0 也可在风险预览和二次确认后创建一个受阻子任务。默认不修改工作项状态、不提交或推送 Git（**例外**：上线验收通过且用户明确确认后，将工作项从 Verify 移到 Done——核验落地动作，非随便改状态；交付就绪核验不改 Done）。支持多种 PM 载体与工作项/Q-item 评论回写（载体与评论工具映射见 adapters/carrier/）。也用于契约复核模式（用户说"复核这个契约，我是 FE/QA"）、交付就绪核验（用户说"XX 开发完了，核验"/"准备提 PR"）和上线验收（"提测/QA 测试完/上线验收"）。
---

# 工作项转前后端接口契约

以工作项为范围锚点、共识为业务事实源、代码/migration 为实现证据，生成前后端与测试共用的接口契约。

## 固定边界

- 工作项只负责范围、导航、验收，不得覆盖共识；`TBD`、开放问题、建议基线不得固化为契约。
- 默认只读 PM、只写本地文档；扫描阶段发现模糊点并登记 Q-items，本技能消费当前共识/待确认/决策，不重复建同一项。
- 无未关闭 P0 且契约验证完成时主动询问后端是否建子任务；P1/P2 不阻止提示；有未关闭 P0 默认不主动提示，先报告对应待确认项/开放问题。
- 用户明确要求创建（含 `--create-task`）可越过 P0 提示门禁：先展示 P0 风险/受阻范围，再独立确认；创建不代表 P0 关闭，不得固化待确认内容。
- 仅预览后用户明确确认才调用 PM 写操作；经办人=当前已认证用户，不改父工作项状态，不自动建成员账号或分配给父工作项经办人/其他成员，不替 FE/QA 等角色创建子任务。
- 仅用户明确要求 `--sync-pm` 或回写 PM 时，预览评论并确认后再写。
- 不执行 `git commit`/`git push`、分支操作或部署，除非用户单独明确要求并完成风险确认。

## 参数语义

- **工作项 URL/Key**：平台 URL/Key（如 `DH-12`）；识别规则与环境变量见 `adapters/README.md` 与对应 carrier adapter。
- `--dry-run`：分析并预览，不写文件、不回写 PM。
- `--ask-only`：只扫描模糊点/阻塞项，不生成契约。
- `--sync-pm`：契约后预览确认，再写文档路径/摘要/阻塞项到工作项评论。
- `--create-task`：明确要求创建后端子任务；无论有无 P0 先预览+风险说明并请求明确确认，不能跳过。
- 未传该参数但无未关闭 P0 且验证完成，也在末尾主动询问；用户拒绝或未明确确认时不调用 PM 写操作。

## 重复执行语义（幂等当前态收敛）

1. 固定输出路径定位已有契约；禁止 `-v2`、`-final`、日期副本或第二份同工作项契约。
2. 先读已有契约，再重读工作项/评论/Q-items/共识/决策/代码/测试/Flyway/OpenAPI/相关契约；不得用缓存替代当前事实。
3. 计算变化：Q-items 关闭/新增/优先级、接口增删改、字段/枚举、错误语义、实现与契约冲突。
4. 已关闭项核对可引用决策/共识来源，合入 Schema/接口/状态/错误/测试并删除关联 `TBD`/开放问题行。
5. 仍开放项保留优先级/影响，不因代码先行实现视为已回答；**代码不能覆盖更高优先级共识**。
6. 代码/Flyway/OpenAPI 新增未记录行为按事实优先级更新或报冲突；破坏兼容单独提示。
7. 只保留当前有效契约；变更记录一行摘要，不累积旧审查/删除线/已关闭清单。
8. 所有来源未变时再次执行不得有语义或格式 diff。
9. 已有对应 `BE` 子任务不重复建；需同步新路径/阻塞项/范围时先预览 PM 更新并独立确认。

## Phase 0：项目任务盘点（无 URL/Key 时）

触发：「分析项目」「看看看板有什么任务」「列出当前任务」「识别看板任务」等，未给具体 URL/Key。

1. 读仓根 `AGENTS.md` 导航找载体位置（通常 `docs/spec/团队配置.md`）；读「项目载体」得 `platform` + ticket 载体标识 `{idType, id}`（作用域必须取自此处）。
2. 按 platform 加载 carrier adapter（`adapters/README.md`），调 `adapter.listItems(载体标识, filter)` 只列该看板任务——**禁止无过滤全量查用户所有任务**（各载体禁止项见 `adapters/README.md`）。
3. 输出任务清单摘要（key/title/status/type），不修改 PM。


## Phase 0.5：ticket 收尾检查（主动扫描未收尾 ticket）

触发：「检查收尾」「收尾检查」「哪些 ticket 没收尾」「扫一下看板收尾情况」等。只读扫描 + 明确确认后才更新：

1. 复用 Phase 0：团队配置→载体标识→`adapter.listItems` 列**所有非 Done**（Backlog/Todo/In Progress/Verify/Blocked，排除 Done）。
2. **A 类（上线验收通过候选）**：有上线验收通过证据（`docs/records/<模块>-<需求标识>-record.md` 含「上线验收」通过结论，或 `M2-交付核验.md`/变更摘要的明确「验收通过」及发布证据）→ 列出候选及证据；**不自动移 Done，需用户明确确认后才按载体映射更新**；不能因「代码存在」或「已合并」臆断。
3. **C 类（缺上线验收）**：其余非 Done 列清单（key/title/状态/缺失），标注「**开发完成但缺上线验收**」→ 提示需上线验收；不擅自移 Done。
4. 输出收尾清单（待确认候选/A 类已确认更新）+ 待确认清单（C 类含分类）+ 正常清单；只改确认项，不改未确认 ticket。

## Phase 1：定位工作项

1. 按 URL/Key 识别 PM 平台并加载 carrier adapter（URL 规则/环境变量见 `adapters/README.md` 与 adapter）；`adapter.parseUrl(url)` → `ItemRef { workspaceId?, projectKey?, itemId, itemKey, itemType }`，仅 Key 时从对话/项目配置取平台上下文。
2. `adapter.readItem(ref)` → `ItemDetail { key, url, title, description, status, type, assignee, parent, children, comments, labels }`。
3. `adapter.getCurrentUser()` → `{ id, name }`；**不得用父工作项经办人代替当前用户**。
4. 类型优先 Story；Task/Epic/Bug 说明差异，范围/验收足够明确仍可继续。
5. 记录 `ItemRef`+当前用户；输出工作项摘要与文档引用清单，不改 PM。

## Phase 2：读取仓库治理与共识

先读仓根 `AGENTS.md` 及入口文档（无则 README/索引/开发规范），解析 Story 的仓库路径/网页链接、业务域/规则/场景/验收编号、契约、开放问题、决策、非功能规范、原型/附件/外部链接。逐项：

1. 验证文件存在且引用有效；读当前版本，**不用历史聊天或旧 RSD 覆盖当前共识**。
2. 建追踪表：`Story 范围 -> 共识规则 -> 验收标准 -> 开放问题`。
3. 查变更摘要：grep/ctx_search 按版本/规则号定点读 `docs/spec/变更摘要-<模块>.md`，**禁全文加载**。
4. 记待确认项优先级与契约影响：**P0**=自动提示创建子任务的阻塞项；**P1/P2**=不阻止提示/创建，但写入依赖/限制/验收风险；**未标优先级**=按 P0 处理到 scan 补齐；**Blocker**=会改字段/状态机/鉴权/幂等/事务/数据隔离/外部契约；**Major**=可搭框架但不能宣告验收通过；**Minor**=用既有约定且不改业务语义。
5. 引用 Q-items 时读当前工作项/模块记录并按编号去重；仅本地相对路径且环境不可访问仓库 → 停止并要求仓库/文档链接，不得凭摘要生成正式契约。

## Phase 3：提取用户操作与数据流

从 Story/共识/原型提取结构化清单（actor/action/preconditions/success/failures/consensus_refs）：页面查询/创建/编辑/启停/触发/导出；状态及合法转换；字段来源/必填/枚举/格式/敏感性；分页/排序/筛选/时间；鉴权/租户隔离/幂等/审计；外部调用及失败恢复。纯 UI 标 `frontend-only`，不得编造后端接口。

## Phase 4：扫描模糊点

按维度扫描去重：范围（做/不做）；状态（合法转换/触发/冲突）；字段（类型/必填/枚举/来源/默认/敏感）；接口（鉴权/分页/错误/幂等/异步）；数据（唯一/删除/版本/事务/保留/隔离）；外部系统（认证/超时/重试/限流/部分失败）；验收（成功/失败/安全/兼容可观察）。

格式：`[BLOCKER][Q-012][后端/产品] RI+ <问题与影响，如超时后无法判断成功，不能冻结重试契约>`

- 共识/决策/代码已明确回答 → 记来源并关闭候选。
- Blocker：契约标 `TBD`、禁止编造，关联开放问题或 Q-items；是否自动提示创建子任务由 P0/P1/P2 决定，不由 Blocker/Major/Minor 决定。
- 新发现未登记问题：报告缺口交回共识扫描写 Q-items；本技能默认不直接新增记录，避免双入口/重复。
- `--ask-only`：输出候选问题后结束；要求回写时只以父工作项评论提出，不创建子任务；只陈述事实与缺口，不诱导技术方案。

## Phase 5：分析现有代码与契约

目标：增量契约，不重复定义已存在能力。

1. 用 `rg` 定位模块/Controller/DTO/领域模型/外部适配器/Repository/migration/已有 OpenAPI；先定位字段/业务对象宿主模块再反推接口，不按按钮名猜 Controller。
2. 记录已有接口真实路径/方法/字段/校验/错误映射/调用方；DB 行为读 Flyway 或实际 migration，不用 H2/旧 schema 快照替代 PostgreSQL 证据。
3. 扫其他模块契约，识别共享 Schema/可复用接口/跨模块冲突；分类**必须**使用 `UNCHANGED` / `NEW` / `MODIFIED` / `REMOVED`，删除/破坏兼容须单独提示。
4. 已有契约逐项对比路径/请求响应字段/公共与特有异常/状态/权限/事务/外部调用/测试场景，形成仅用于本次更新的差异清单。

任何“参照/复用/沿用现有模式”结论必须附 `文件:行号` 证据；入库/状态转换/权限至少核对代码与 migration/配置两层证据。

## Phase 6：生成契约

**契约前 lessons 检索（P0）**：按 `references/generation-rules.md` 运行 `lessons_tool.py find`；只读 0–3 条 active（查 `applies_to/not_applicable`；`promoted_to` 非空优先读目标规则/测试）；**必须**写 `参考 lessons: L-xxxx` 到契约追踪/兼容说明或 `lessons_checked: 0`（无命中）；禁全量加载。

参考：[接口契约模板](references/api-contract-template.md)、[生成规则](references/generation-rules.md)、[审查规约](references/review-rubric.md)、[复核 SOP](references/contract-review-sop.md)、[工单 SOP](references/ticket-ai-sop.md)。生成**必须**覆盖追踪矩阵、前后端接口/Schema/枚举/状态/错误、鉴权/事务/幂等/外部调用/持久化、可执行测试场景、示例/兼容与协调事项；DB 变更仅附录，不暴露 Entity/表结构；OpenAPI 同步生成/更新且不与 Markdown 字段漂移。
命名：优先既有规则；否则 `docs/api/{platform}-{item_id}-{prd_slug}-api-contract.md`（item_id 小写；示例 `docs/api/{platform}-scrum-5-m1-api-contract.md`）。`{prd_slug}`=需求标识（如复杂 `2026-08-14-m1-prd.md`→`m1`，常规 `login`），**必填不留空**；共识用 `共识-{模块}-{需求标识}.md`。**跨期**：item_id 必须含期维度，多期禁止跨期复用；链路示例 `{platform}-b1-m2-api-contract.md`/`B1-看板-m2-design.md`/`B1-m2-record.md`/`2026-08-16-b1-xxx-m2-lesson.md`；`{platform}` 必须保留。已有文档按「重复执行语义」原路径更新。

## Phase 7：验证

按 `references/review-rubric.md` 最多两轮：① 修正问题；② 复核旧/新 Blocker，仍有则停止报告（Blocker ≠ P0，不禁止创建受阻子任务）。必须验证追踪链、失败场景、CONS-02 双文件一致（md 接口清单行与 yaml paths 双向相等，含完整前缀）、Schema 无模糊 `Map<String,Object>`/占位、错误/分页/时间/幂等、敏感字段、`TBD` 关联、链接与 `git diff --check`；纯文档不要求 Maven，改代码/OpenAPI 按仓库规范。**非 HTTP 契约**：library/CLI 写 `- 接口形态：library` 或 `cli`，接口清单用 `接口标识 | 入口/导出`，OpenAPI 可省略（`validate-contract.sh <md>` 单参数），不得伪造 `POST /xxx`。

## 复核模式：FE/QA 契约复核（步骤 8）

FE/QA 复核契约**必须**按 `references/review-feqa.md`（`review-feqa.md`）与 `references/contract-review-sop.md`；只查实现契约，**不重猜产品规则**，疑点转 `phper666-teamflow-consensus-scan`。

- **QA 复核前 lessons（P0）**：生成用例前运行 `lessons_tool.py find --repo . --module <模块> --text "<需求/验收摘要>" --tags testing,api-contract,ui,error-handling --limit 10 --json`，读 0–3 条 active；**必须**记 `参考 lessons: L-xxxx` 或 `lessons_checked: 0`，失败模式写入用例/缺口。
- **QA 用例矩阵**：产出 `docs/qa/<id>-<slug>-test-cases.md`（旧 `docs/qa/<id>-test-cases.md` 兼容；模板 `references/qa-test-cases-template.md`），按模板含 `TC-{需求标识}-{序号}`、需求/共识版本/验收/规则/契约场景绑定、结果证据、覆盖矩阵与缺口；复核时草稿，**通过/冻结时定稿**。
- **复核记录**：轮次/角色/结论/意见/关闭写 `docs/records/<id>-<slug>-contract-review.md`（旧 `<id>-contract-review.md` 兼容；简单需求并入 `<id>-record.md` 核验记录节）。
- **结论**：通过（接口清单全行已冻结+CONS-02 一致 → 契约已冻结）/退回（意见清单，BE 重审）/阻断登记开放问题。
- **冻结回写（必须）**：复核通过/冻结时同步更新 ① 契约状态=`已冻结`、接口清单全部行=`已冻结`、清理需求追踪/协调事项等处的“草案/待评审”残留；② QA 用例矩阵定稿并更新元信息“契约冻结状态=已冻结”；③ 复核记录写通过结论与关闭项；**不得只改复核记录而留下契约/QA 元信息滞后**。
- **通过后衔接**：所有产品需求按 `phper666-teamflow-tech-design` 产出 `docs/design/<id>-<module>-{prd_slug}-design.md`（旧 `docs/design/<id>-<module>-design.md` 兼容）。**Design-first**：契约可先草案，Design Review 通过/`frozen` 后收敛契约+OpenAPI、FE/QA 复核 → `已冻结` → 开发；**Contract-first**：外部接口锁定先冻结契约 → 再产出并 `frozen` Design → 开发。**硬门禁**：进入开发前 Design Review 文档与契约必须均为 frozen/已冻结（缺一不得拆实现子任务/开发）；未满足不得进入实现子任务创建；共识/契约/QA 四件套完整。

## Phase 8：交付与可选 PM 回写

输出：契约路径；新增/变更/复用接口数量；P0/P1/P2 与 Blocker/Major 契约影响；子任务门禁状态；验证结果。
默认不改 PM。`--sync-pm` 或用户明确要求时：① 展示拟写评论全文 → ② 确认后 `adapter.addComment(ref, body)` → ③ 仅含文档路径/链接、契约摘要、开放问题、验证状态 → ④ 评论回写与子任务创建独立确认，不得互相替代。

## Phase 9：提示或按明确要求创建后端实现子任务

> 细则/模板/prompt 见 `references/ticket-ai-sop.md` §6；自动入口 `scripts/ticket_ai.py`（方案 A/白名单/回读/防重复/确认策略见 SOP）；本技能保留单 BE 子任务预览/确认。

自动提示条件：范围/共识规则/验收可追溯；未关闭 P0=0（P1/P2 保留）；Markdown/OpenAPI 两轮内验证；**Design Review 文档已 frozen 且契约已冻结（Design-first 先设计评审冻结契约；Contract-first 先冻结契约再产出并 frozen Design；缺一不得提示创建实现子任务/开发）**；父工作项支持子任务（见 `adapters/README.md` 与 adapter）。Design 未通过/frozen → 停留评审/设计，不进入实现子任务创建。

用户明确要求创建（“创建子任务”/`--create-task`/同义）时即使有 P0 也进入：必须把任务标记受阻，顶部列未关闭 P0、受影响接口/字段和“不得实现未决部分”限制；创建不代表 P0 关闭。标题**必须**为 `后端：<模块能力>`（最小完整后端范围：API/应用领域/持久化/外部适配/安全/后端测试；契约是输入与交付物，不另拆“契约”任务）；描述按 `core/templates/ticket.md`、评论协议 `core/templates/comment.md`，含父 Key+契约路径、范围/非目标、接口/场景、规则/验收、DoD/验证、依赖与全部 P0/P1/P2 影响。
执行：预览（标题/类型/当前已认证用户经办人/摘要/依赖/待确认；有 P0 标“任务可创建但当前受阻”）→ 危险操作确认要求明确回复 `y` → `adapter.createItem(parentRef, { title, description, type, assigneeId })`（差异见 adapters）→ 不改父状态/不分配他人 → 创建后重读核对（失败报原因，不换标题重试）→ 创建前查同模块 `BE`（有则停止报 Key，除非用户要求更新）。有 P0 的自动流程输出“当前存在 P0，默认不主动创建后端子任务”并列待确认项/开放问题；P1/P2 不阻止提示。

## 交付核验模式（步骤 10）：交付就绪核验与上线验收

**顺序 B**：开发完成 → **交付就绪核验**（合并前，ticket 保持 Verify）→ 提 PR/合并 → test/staging QA + **上线验收**（合并后）→ ticket Done。两阶段均必须按 [交付核验 SOP](references/delivery-verification-sop.md) 执行并分别写入 `docs/records/<id>-record.md` 的 `## 核验记录`。

### 阶段一：交付就绪核验（合并前，PR 门禁）

用户报告开发完成/准备提 PR（“DH-12 开发完了，核验”/“交付就绪核验”）时，执行四层核对 + QA 矩阵就绪检查：① 设计（design 缺失或 draft 阻断）；② 契约（代码+migration 与冻结契约零偏差/显式记录；契约已冻结）；③ PRD/业务（复杂 PRD/原型缺失阻断；核对判级、实现记录、`docs/spec/tools.json`/`security_scan` 风险；语义偏差走 `phper666-teamflow-consensus-scan`，经验走 `phper666-teamflow-lesson-deposit`）；④ UI（`docs/ui/UI规范.md`，缺失跳过记风险）；⑤ QA 用例矩阵就绪（`docs/qa/<id>-<slug>-test-cases.md` 定稿、覆盖矩阵与缺口；**不执行 QA、不写发布结果**）。

- 核验前 **lessons（P0）**按 SOP 运行 `lessons_tool.py find` 并读 0–3 条 active；**必须**记 `参考 lessons: L-xxxx` 或 `lessons_checked: 0`（`promoted_to` 非空优先读目标规则/测试）。
- **回写**：`docs/records/<id>-record.md` 写 `### 交付就绪核验（合并前）` + `结论：通过/不通过`；**ticket 保持 Verify（不移 Done）**；不要求填写发布结果，不改设计/契约/PRD/QA 条款。
- **通过** → 运行 `scripts/merge-readiness.py`，再按 `phper666-git-pr` 提 PR（review 后若代码/契约改动，重跑受影响检查）；**不通过** → 留 Verify + 记录缺口，不合并。
- **工具未配置/未安装/无 runtime 不阻断**，仅记未验证风险。

### 阶段二：上线验收（合并后，最终 Done）

PR 已合并并部署 test/staging，用户报告 QA 已执行/上线验收（“提测/QA 测试完/上线验收”）时，按 SOP ⑥ 执行并回写：

- QA 在集成环境按 `docs/qa/<id>-<slug>-test-cases.md`（旧 `<id>-test-cases.md` 兼容）逐条执行，记录 `PASS/FAIL/BLOCKED`+证据；FAIL → 修复/`phper666-teamflow-bugfix`/Q-item → 重跑回归；**写回 QA 用例矩阵**（环境/构建/统计/缺陷闭环/QA 结论）；无 open blocker/major 且 blocker TC 全 PASS 才通过。
- 通过时回写契约“完成记录”（交付/验证/构建/发布结果及证据）和 `docs/records/<id>-record.md` 的 `### 上线验收（合并后）`；清理残留占位。
- **ticket 仅在用户/产品负责人明确确认上线验收通过后**从 Verify 移 Done：local-file 用 `scripts/ticket_ai.py status --ticket-key <T-xxx> --status Done --confirm --note "上线验收通过"`；外部载体按 adapter 映射、确认后更新；`--confirm` 不替代人工确认。不通过留 Verify + 缺口。
- 写回后跑 `validate-contract.sh`/`validate-record.sh`（有对应校验）并 `git diff --check`。

## 范围收缩门禁

用户要求“不做、去掉、跳过、不校验、不鉴权、不审计、不隔离”等范围收缩时，先回显：受影响接口/Schema/错误场景/测试；兼容性、数据安全、审计、合规风险；仓库中已有代码/migration/配置的反向证据；后续补齐路径。涉及权限、凭据、租户隔离、PII、幂等或事务时，必须等待用户明确确认后才能修改契约。
