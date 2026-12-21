---
name: phper666-teamflow-story-to-contract
metadata.source: https://github.com/phper666/ai-workflow-skills
description: 从项目管理工具的工作项（Story/Task/Bug）和仓库共识文档+现有代码生成或更新前后端共享的接口契约文档。支持对同一工作项重复执行并按当前共识、待确认项决策、代码、OpenAPI 和其他契约增量收敛已有文档。没有未关闭 P0 时询问是否创建后端实现子任务。用户明确要求创建时，即使存在 P0 也可在风险预览和二次确认后创建一个受阻子任务。默认不修改工作项状态、不提交或推送 Git（**例外**：交付核验通过后按核验结论把工作项移到 Done/留在 Verify——核验落地动作，非随便改状态）。支持多种 PM 载体与工作项/Q-item 评论回写（载体与评论工具映射见 adapters/carrier/）。也用于契约复核模式（用户说"复核这个契约，我是 FE/QA"）和交付核验模式（用户说"XX 开发完了，核验"、"提测，按契约核验"）。
---

# 工作项转前后端接口契约

以工作项为范围锚点、仓库当前共识文档为业务事实源、代码和数据库迁移为实现证据，生成可供前端开发、后端实现、联调和接口测试共同使用的契约。

## 固定边界

- 工作项只负责范围、文档导航和验收目标，不能覆盖共识文档。
- 标记为 `TBD`、开放问题或建议基线的内容不得擅自固化为契约。
- 默认只读 PM 工具，生成或更新本地文档。
- 共识扫描阶段负责发现模糊点并同步 Q-items；本 Skill 消费当前共识、开放问题登记和决策结果，不重复创建同一待确认项。
- 没有未关闭 P0 且契约验证完成时，主动询问当前后端开发者是否按契约创建后端实现子任务；P1/P2 不阻止提示。存在未关闭 P0 时默认不主动提示创建，先报告对应待确认项/开放问题。
- 用户明确要求创建子任务时可越过 P0 自动提示门禁；必须先展示 P0 风险和受阻范围，再执行独立确认——创建不代表 P0 已关闭，不得把待确认内容固化为实现。
- 仅用户看到子任务预览并明确确认后，才调用 PM 工具写操作创建；经办人设为当前已认证用户；不修改父工作项状态，不自动建成员账号，不分配给父工作项经办人或其他成员。
- 不替前端、测试或其他角色创建子任务；各角色用自己的流程在父工作项下创建并认领任务。
- 仅在用户明确要求 `--sync-pm` 或明确要求回写 PM 工具时，预览评论内容并确认后调用 PM 写操作。
- 不执行 `git commit`、`git push`、分支操作或部署，除非用户单独明确要求并完成风险确认。

## 参数语义

- **工作项 URL/Key**：平台工作项 URL 或 Key（如 `DH-12`）；URL 识别规则与所需环境变量见 `adapters/README.md` 与对应 carrier adapter。
- `--dry-run`：分析并预览契约，不写文件、不回写 PM 工具。
- `--ask-only`：只扫描模糊点和阻塞项，不生成契约。
- `--sync-pm`：契约完成后，预览并确认，再把文档路径、摘要和阻塞项写入工作项评论。
- `--create-task`：用户明确要求创建后端子任务；无论是否存在 P0，都先生成预览和风险说明并请求明确确认，不能跳过确认。

未提供 `--create-task` 时，只要没有未关闭 P0 且文档验证完成，也要在交付末尾主动询问是否创建后端子任务；用户拒绝或未明确确认时，不调用 PM 写操作。

## 重复执行语义

同一工作项可重复执行，本 Skill 必须表现为幂等的当前态收敛流程：

1. 用固定输出路径定位已有契约，不创建 `-v2`、`-final`、日期副本或第二份同工作项契约。
2. 先读已有契约，再重新读工作项、评论、Q-items、共识文档、决策记录、代码、测试、Flyway、OpenAPI 和相关模块契约；不得沿用上次缓存代替当前事实。
3. 计算当前来源相对已有契约的变化：Q-items 关闭/新增/改优先级、接口增改删、字段/枚举变化、错误语义变化、实现与契约冲突。
4. 已关闭待确认项必须核对可引用决策或共识来源，再把结论合入对应 Schema、接口、状态、错误和测试场景；删除关联 `TBD` 和开放问题行。
5. 仍开放的问题保留当前优先级和影响，不因代码已先行实现而自动视为已回答；**代码不能覆盖更高优先级的共识**。
6. 代码、Flyway 或 OpenAPI 新增契约未记录行为时，按事实优先级更新契约或报告冲突；破坏兼容的变化单独提示。
7. 只保留当前有效契约；更新变更记录的一行摘要，不累积旧审查过程、删除线或已关闭问题清单。
8. 若所有来源均未变化，再次执行不得产生语义或格式 diff。
9. 父工作项已有对应 `BE` 子任务时不创建重复任务；需同步新契约路径/阻塞项/范围时，先预览 PM 更新内容并独立确认。

## Phase 0：项目任务盘点（无 URL/Key 时）

触发：用户说「分析项目」「看看看板有什么任务」「列出当前任务」「识别看板任务」等，未给具体工作项 URL/Key 时。

1. 读仓库根 `AGENTS.md` → 导航段找载体位置（通常 `docs/spec/团队配置.md`）。
2. 读团队配置「项目载体」段 → `platform` + `ticket 载体标识`（`{idType, id}`）。
3. 按 platform 加载对应 carrier adapter（见 [adapters/](adapters/) 与 `adapters/README.md`）。
4. 调用 `adapter.listItems(载体标识, filter)` 只列该看板任务——**禁止无过滤全量查用户所有任务**（各载体禁止项见 `adapters/README.md`）。
5. 输出任务清单摘要（key/title/status/type），不修改 PM 工具。

> 载体作用域必须来自团队配置声明的 ticket 载体标识，禁止用「当前用户所有任务」替代。

## Phase 0.5：ticket 收尾检查（主动扫描未收尾 ticket）

触发：「检查收尾」「收尾检查」「哪些 ticket 没收尾」「扫一下看板收尾情况」等。机制（A + C 两路）：

1. 复用 Phase 0 的读载体能力：读团队配置 → ticket 载体标识 → `adapter.listItems` 列**所有非 Done** ticket（Backlog/Todo/In Progress/Verify/Blocked，排除 Done）。
2. **A 类（自动收尾）**：对每个非 Done ticket 查「交付核验通过」证据（`docs/records/<模块>-<需求标识>-record.md` 的实现/核验记录，或 `M2-交付核验.md`/变更摘要中的核验结论）→ **有明确「核验通过/验收通过」证据** → 调用 adapter 移 Done；证据必须明确（record 有核验通过结论/验收记录），不能因「代码存在」臆断收尾。
3. **C 类（列清单确认）**：其余非 Done ticket（无核验通过证据/进行中/未开发）→ 列清单（key/title/当前状态/缺失什么），特别标注「**开发完成但缺核验**」（停在 Todo/In Progress 但代码/契约已落地）→ 提示需跑交付核验才能收尾；不擅自移 Done，等用户确认。
4. 输出：收尾清单（A 类已移 Done）+ 待确认清单（C 类含分类）+ 正常清单；约束：不修改未确认 ticket，只移 A 类到 Done。

## Phase 1：定位工作项

1. 按 URL/Key 识别 PM 平台并加载对应 carrier adapter（[adapters/](adapters/)）：URL 识别规则与所需环境变量见 `adapters/README.md` 与对应 adapter。
2. 调用 `adapter.parseUrl(url)` 得 `ItemRef { workspaceId?, projectKey?, itemId, itemKey, itemType }`；只有 Key 时从对话或项目配置取平台上下文。
3. 调用 `adapter.readItem(ref)` 得 `ItemDetail { key, url, title, description, status, type, assignee, parent, children, comments, labels }`。
4. 调用 `adapter.getCurrentUser()` 得 `{ id, name }`；**不得用父工作项经办人代替当前用户**。
5. 校验工作项类型：优先 Story；Task/Epic/Bug 说明差异，但范围与验收足够明确仍可继续。
6. 记录完整 `ItemRef` + 当前用户信息；输出工作项摘要和文档引用清单，不修改 PM 工具。

## Phase 2：读取仓库治理与共识

先读仓库根 `AGENTS.md` 及其要求的入口文档；无 `AGENTS.md` 则读 README、文档索引和开发规范。然后解析 Story 描述中的仓库相对/绝对路径、网页链接、业务域/规则/场景/验收编号、契约、开放问题、决策记录、非功能规范、原型/附件/外部设计链接。

对每个引用执行：

1. 验证文件存在且引用有效；读取当前版本，**不使用历史聊天或旧 RSD 覆盖当前共识**。
2. 建立追踪表：`Story 范围 -> 共识规则 -> 验收标准 -> 开放问题`。
3. 查变更摘要：用 grep/ctx_search 按版本号/规则号定点读 `docs/spec/变更摘要-<模块>.md`，**禁全文加载**。
4. 记录待确认项的业务优先级和契约影响级别：**P0**=自动提示创建子任务的阻塞项；**P1/P2**=不阻止提示/创建，但写入任务依赖、限制和验收风险；**未标优先级**=自动提示门禁按 P0 处理直到 scan 补齐；**Blocker**=会改变字段/状态机/鉴权/幂等/事务/数据隔离/外部契约；**Major**=可先搭框架但不能宣告模块验收通过；**Minor**=用仓库既有约定且不改业务语义。
5. 若 Story 或共识引用 Q-items 载体，读取当前工作项/模块相关记录；以待确认项编号去重，不重复计数。
6. 若工作项只写本地相对路径而环境无法访问仓库 → 停止并要求仓库/文档链接；不得凭摘要生成正式契约。

## Phase 3：提取用户操作与数据流

从 Story、共识和原型提取结构化清单：

```yaml
use_cases:
  - actor: 数据管理员
    action: 测试 Salesforce 连接
    preconditions: [已填写连接参数]
    success: 返回可诊断的成功结果并记录测试历史
    failures: [认证失败, 超时, 地址被安全策略拒绝]
    consensus_refs: [CON-R012, CON-AC001, CON-AC002]
```

记录：页面查询/创建/编辑/启停/触发/导出操作；状态及合法转换；字段来源/必填/枚举/格式/敏感性；分页/排序/筛选/时间语义；鉴权/租户隔离/幂等/审计；外部调用及失败恢复。纯 UI 行为标记 `frontend-only`，不得编造后端接口。

## Phase 4：扫描模糊点

按维度扫描并去重：范围（本期做/不做）；状态（合法转换/触发条件/冲突）；字段（类型/必填/枚举/来源/默认值/敏感性）；接口（鉴权/分页/错误/幂等/异步查询）；数据（唯一性/删除/版本/事务/保留/隔离）；外部系统（认证/超时/重试/限流/部分失败）；验收（成功/失败/安全/兼容可观察）。

格式：

```text
[BLOCKER][Q-012][后端/产品] RI+ 批量写入超时后无法判断是否成功，当前不能冻结重试契约。
```

处理规则：

- 已被共识、决策记录或代码明确回答 → 记录来源并自动关闭候选。
- Blocker：契约中标记 `TBD`，禁止编造；关联仓库开放问题或 Q-items 记录。是否自动提示创建子任务由 P0/P1/P2 决定，不由 Blocker/Major/Minor 决定。
- 新发现且尚未登记的问题：报告缺口交回共识扫描流程写入 Q-items；本 Skill 默认不直接新增记录，避免两套入口和重复问题。
- `--ask-only`：输出候选问题后结束。用户要求回写问题时只以父工作项评论提出，不创建子任务；PM 问题只陈述事实与缺口，不诱导技术方案。

## Phase 5：分析现有代码与契约

目标：生成增量契约，不重复定义已存在能力。

1. 用 `rg` 定位模块、Controller、DTO、领域模型、外部适配器、Repository、migration 和已有 OpenAPI。
2. 先定位字段/业务对象宿主模块，再反推接口；不要仅按页面按钮名称猜 Controller。
3. 记录已有接口真实路径、方法、字段、校验、错误映射和调用方。
4. 数据库行为读 Flyway 或实际 migration，不用 H2/旧 schema 快照替代 PostgreSQL 证据。
5. 扫描其他模块契约，识别共享 Schema、可复用接口和跨模块冲突。
6. 分类：`UNCHANGED` / `NEW` / `MODIFIED` / `REMOVED`；删除或破坏兼容必须单独提示。
7. 已有契约时逐项对比接口路径、请求/响应字段、公共异常集、特有异常、状态、权限、事务、外部调用和测试场景，形成仅用于本次更新的差异清单。

任何“参照/复用/沿用现有模式”结论必须附 `文件:行号` 证据；入库、状态转换或权限至少核对代码与 migration/配置两层证据。

## Phase 6：生成契约

**契约前 lessons 检索（P0）**：生成/更新契约前运行：

```bash
python3 <skills_root>/phper666-teamflow-lesson-deposit/scripts/lessons_tool.py find \
  --repo . --module <模块> --text "<工作项 + 需求摘要>" \
  --tags api-contract,idempotency,error-handling,data-migration,validation \
  [--paths <相关代码路径>] [--deps <依赖>] --limit 10 --json
```

只读命中 0–3 条 active（检查 `applies_to/not_applicable`；`promoted_to` 非空优先读目标规则/测试）；把 `参考 lessons: L-xxxx` 写入契约「需求与共识追踪」或对应兼容性/错误语义说明；无命中写 `lessons_checked: 0`；禁止全量加载。

读取参考：[接口契约模板](references/api-contract-template.md)、[契约生成规则](references/generation-rules.md)、[契约审查规约](references/review-rubric.md)、[契约复核 SOP](references/contract-review-sop.md)、[AI 工单拆解 SOP](references/ticket-ai-sop.md)。

优先用仓库已有契约目录和命名；无既有规则时：`docs/api/{platform}-{item_id}-{prd_slug}-api-contract.md`（item_id 小写）。`{prd_slug}` = 需求标识（复杂=PRD 文件名 slug，如 `2026-08-14-m1-prd.md`→`m1`；常规=需求 slug，如 `login`），**必填不留空占位**；契约与共识 `共识-{模块}-{需求标识}.md` 用同一需求标识；示例 `docs/api/{platform}-scrum-5-m1-api-contract.md`。**跨期约束**：item_id 必须含期维度，多期禁止跨期复用编号；同一子需求契约/设计/记录/经验用同一编号前缀 + 同一 prd_slug（如 `{platform}-b1-m2-api-contract.md` ↔ `B1-看板-m2-design.md` ↔ `B1-m2-record.md` ↔ `2026-08-16-b1-xxx-m2-lesson.md`）；平台前缀 `{platform}` 必须保留。

生成内容必须覆盖：Story/共识规则/开放问题/验收编号的追踪矩阵；前端需要的接口、Schema、枚举、状态、错误；后端必须实现的鉴权、事务、幂等、外部调用、持久化约束；测试可直接执行的成功、参数、权限、冲突、依赖失败场景；请求/响应示例和兼容性说明；协调事项（跨模块/第三方，责任人与截止时间）；数据库变更仅作实现附录，不把 Entity/表结构暴露成外部响应模型。若仓库以 OpenAPI 为正式接口源，同步生成/更新 OpenAPI（Markdown 解释追踪、规则和测试依据，不与 OpenAPI 字段重复漂移）。

已有文档按「重复执行语义」原路径增量更新：已关闭问题决策合入正文，清除对应 `TBD`/开放问题行/临时过程记录；不累积删除线、历次审查日志或废弃方案。

## Phase 7：验证

按 `references/review-rubric.md` 最多两轮：① 第一轮发现问题后修正；② 第二轮验证，仍有 Blocker 时停止修改并报告，不继续自我循环（Blocker ≠ P0，不自动禁止创建受阻子任务）。

至少验证：每个接口可追溯到 Story/共识/验收；每个必填字段、业务规则、权限约束有失败场景；OpenAPI 与 Markdown 一致（CONS-02：md 接口清单行与 yaml paths 集合双向相等，含完整路径前缀）；Schema 不用模糊 `Map<String,Object>`/占位值；状态码、错误码、分页、时间、幂等明确；敏感字段不出现在响应/日志示例/审计差异；所有 `TBD` 关联开放问题或工作项评论；Markdown 链接与引用路径有效；执行 `git diff --check`。纯文档修改不要求 Maven；若同步修改可执行代码或 OpenAPI 生成逻辑，按仓库规范验证。**非 HTTP 契约**：纯函数库/CLI 在契约信息写 `- 接口形态：library` 或 `cli`，接口清单用 `接口标识 | 入口/导出` 列，OpenAPI 可省略（`validate-contract.sh <md>` 单参数即可）；不要伪造 `POST /xxx` HTTP 路径。

## 复核模式：FE/QA 契约复核（步骤 8）

用户以 FE/QA 视角要求复核契约时，按 `references/review-feqa.md` 执行；**标准角色分工、BE 作者自检/独立 BE/架构师复核、FE/QA 复核与可选 AI prompt 见 `references/contract-review-sop.md`**（作者自检不等于独立复核；AI 生成契约时各角色必须独立 prompt/context 复核）：

- FE 视角：联调可用性（字段覆盖、错误处理、示例、Mock/OpenAPI 一致、分页/时间语义）。
- QA 视角：可测试性（成功+失败场景、边界值、验收编号绑定、可直接执行）。
- **QA 复核前 lessons 检索（P0）**：生成用例前运行 `lessons_tool.py find --repo . --module <模块> --text "<需求/验收摘要>" --tags testing,api-contract,ui,error-handling --limit 10 --json`，读 0–3 条 active；历史失败模式写入用例/缺口，记录 `参考 lessons: L-xxxx` 或 `lessons_checked: 0`。
- **QA 复核产出 QA 用例矩阵 `docs/qa/<id>-<slug>-test-cases.md`**（旧 `docs/qa/<id>-test-cases.md` 兼容）（模板 `references/qa-test-cases-template.md`）：基于 PRD/原型 + 共识当前版 + 契约生成/更新；每条用例含 `TC-{需求标识}-{序号}`（稳定不复用）、需求标识、ticket/子需求、验收编号、共识文档+版本、规则编号 `CON-Rxxx`、契约路径/场景 `TS-xxx`、前置/步骤/预期/类型/执行方式/结果/证据；附覆盖矩阵（验收项/关键规则→TC；缺口显式列出；不把契约接口测试场景替代业务验收用例）；QA 复核时生成草稿，**契约复核通过/冻结时定稿**，退回随契约更新；复核通过后才进入执行准备（见 `review-feqa.md`）。
- **复核记录落盘**：轮次/角色/结论/意见清单（问题+位置+必须/建议）/关闭情况写入 `docs/records/<id>-<slug>-contract-review.md`（旧 `<id>-contract-review.md` 兼容；简单需求可写入 `<id>-record.md` 核验记录节）。
- 只查实现契约问题，**不重猜产品规则**；产品规则疑点转 `phper666-teamflow-consensus-scan` 待确认闭环。
- 输出：通过（契约置已冻结；已冻结 = 接口清单全部行已冻结 + CONS-02 双文件一致）/ 退回（意见清单，BE 修改后重新复核）/ 阻断问题登记开放问题。
- **通过后衔接（顺序模式）**：按 `phper666-teamflow-tech-design` 为**所有产品需求**产出 `docs/design/<id>-<module>-design.md` Design Review 文档。
  - **Design-first（团队默认）**：契约可先为 `草案/待评审` 供设计参考；Design Review 技术评审通过/文档 `frozen` 后，再收敛契约 + OpenAPI 并完成 FE/QA 复核 → 契约 `已冻结` → 开发。
  - **Contract-first（可选）**：外部接口已固定/跨团队契约已锁定时，契约可先冻结 → 再产出实现设计文档 → 文档 `frozen` → 开发。
  - **硬门禁**：进入开发前 Design Review 文档与契约必须均为 frozen/已冻结（缺一不得拆实现子任务/开发）；测试与验收保持共识/契约/QA 四件套完整。

## Phase 8：交付与可选 PM 回写

输出：契约路径；新增/变更/复用接口数量；P0/P1/P2 待确认项及 Blocker/Major 契约影响；子任务创建门禁状态；实际执行的验证。

默认不改 PM 工具。`--sync-pm` 或用户明确要求时：① 先展示拟写入评论全文 → ② 确认后 `adapter.addComment(ref, body)` → ③ 评论只含文档路径/链接、契约摘要、开放问题、验证状态 → ④ 评论回写与子任务创建是两个独立确认，不得互相替代。

## Phase 9：提示或按明确要求创建后端实现子任务

> 产品 ticket + BE/FE/QA 子任务由 AI 生成/创建的完整 SOP、模板与 prompt 见 [`references/ticket-ai-sop.md`](references/ticket-ai-sop.md)。自动入口：`scripts/ticket_ai.py`（方案 A business 解析 + target 白名单 + local-file apply / 外部载体 operations+adapter-command + 回读/防重复/确认策略）；`story-to-contract` 原有 BE 子任务预览/确认保留。

满足以下条件自动进入提示阶段：工作项范围、共识规则、验收编号可追溯；未关闭 P0 数量为 0（P1/P2 可保留）；Markdown/OpenAPI 已完成两轮内验证；**Design Review 文档已 frozen 且契约已冻结（Design-first 默认：先设计评审通过/frozen，再冻结契约；Contract-first：契约先冻结，再产出并 frozen Design Review 文档；两者缺一不得提示创建实现子任务/开发）**；父工作项平台支持子任务（各平台子任务承载方式见 `adapters/README.md` 与对应 adapter）。若 Design Review 尚未通过/frozen，继续停留在评审/设计阶段，不进入实现子任务创建。

用户明确说“创建子任务”、传 `--create-task` 或同义指令时，即使存在 P0 也进入本阶段：必须把任务标记为受阻，并在描述顶部列出未关闭 P0、受影响接口/字段和“不得实现未决部分”的限制。

根据实际契约为当前后端工作生成一个最小完整子任务：`后端：<模块能力>`（API、应用/领域逻辑、持久化、外部适配、安全和后端测试）。契约文档属于该后端子任务的输入和交付物，不再机械拆独立“契约”子任务。子任务描述必须包含（结构按 `templates/ticket.md`，评论协议见 `templates/comment.md` ticket 注册表）：父工作项 Key 和契约文档路径；范围与非目标；负责接口/场景；共识规则与验收编号；完成标准和验证要求；依赖关系、全部 P0/P1/P2 待确认项及对应契约影响。

执行顺序：

1. 先展示拟创建后端子任务的标题、类型、当前用户经办人、描述摘要、依赖和待确认项；存在 P0 明确显示“任务可创建但当前受阻”。
2. 使用仓库要求的危险操作确认格式，要求用户明确回复 `y`。
3. 收到 `y` 后调用 `adapter.createItem(parentRef, { title, description, type, assigneeId })`：各平台子任务创建差异见 `adapters/README.md` 与对应 carrier adapter。
4. 不修改父工作项状态，不把子任务分配给其他成员。
5. 创建后重新读取父工作项和子任务，核对结果；失败报告原因，不用不同标题重复创建。
6. 创建前检查父工作项现有子任务；已有同模块 `BE` 子任务时停止创建并报告其 Key，除非用户明确要求在预览后更新现有任务。

自动流程中若存在未关闭 P0，输出“当前存在 P0，默认不主动创建后端子任务”，列出对应待确认项/开放问题；若用户随后明确要求，按上述受阻任务流程预览并确认；P1/P2 不阻止提示。

## 交付核验模式（步骤 10）

用户报告开发完成要求核验时（“DH-12 开发完了，核验” / “提测，按契约核验”）：

**核验前 lessons 检索（P0）**：运行 `lessons_tool.py find --repo . --module <模块> --text "<需求摘要>" --tags testing,error-handling,security,rollback --limit 10 --json`，读命中 0–3 条 active 作为已知失败模式/回归 checklist；核验记录写 `参考 lessons: L-xxxx` 或 `lessons_checked: 0`（不全量加载；`promoted_to` 非空优先读目标规则/测试）。

核验分五层，同一趟跑完，顺序固定：

### ① 设计核验（对照技术方案）

所有产品需求均有 `docs/design/<id>-<module>-{prd_slug}-design.md` Design Review 文档（复杂完整版/常规精简版）：用代码证据逐项核验方案设计、决策、接口/数据、关键流程、风险/回滚落地；输出偏离清单（每处差异 + 处理结论：有意偏离 → 更新技术方案 + 记录理由，方案跟随实现合法但必须显式；无意偏离 → 修实现）；结论写入技术方案“核验记录” / 变更记录章节。文档缺失或仍为 draft 未 frozen → 阻断设计核验。

### ② 契约核验（对照契约）

用代码 + migration 两层证据逐项核验接口路径/字段/错误码/权限/幂等/状态机；输出偏差清单（修实现 / 走变更流程更新契约——**不能口头绕过文档**）；QA 按 `docs/qa/<id>-test-cases.md` 执行验收用例（接口级覆盖契约“联调与测试场景”表，核心路径+错误路径+兼容，PASS/FAIL+证据，结果与缺陷链接在 QA 报告/核验记录）；核验通过后填写契约“完成记录”章节（交付/验证/构建/发布结果，要有证据）。

### ③ PRD/业务核验（对照 PRD + 原型）

产品需求产物 = **PRD + 原型**（UI 类），构成需求回溯链起点（复杂任务应在需求探索阶段产出，见 `phper666-teamflow-tech-design` 前置）：复杂任务 PRD/原型缺失 = **阻断**（补产后再核验，不静默放行）；常规/存量需求缺失标记“无 PRD/原型”，不阻塞但记录。

核对清单：① 产物存在性：PRD 存在？原型存在（UI 类）？② **判级匹配**：实际实现复杂度 vs tech-design 判级声明——防“该走复杂的走了常规”（是否跳过本应执行的实现纪律）；③ **实现纪律/质量证据核对（执行钩子）**：检查 `docs/records/<id>-record.md`——测试覆盖核心路径（单测+该有的集成测试）；判级匹配；已配置工具（`docs/spec/tools.json`）结果/证据/问题处置已记录；未配置/未运行/无 runtime 是否如实记录“未验证风险”（**不因未配置/缺工具拒绝 Done**）；配置了 `security_scan` 时是否已运行且 findings 不静默忽略（未配置只记风险）；若执行代码质量审查，findings 是否引用 `CQ-Sxxx/CR-xxx/lesson/工具规则` 且 blocker/major 已处置（fixed 或 accepted with owner/reason）；④ **需求落实核对**：PRD 需求逐项落实 + 原型交互/流程落实（有 PRD/原型时）。

输出核对清单结果 + 缺口 → 补做或记录偏差；有复用价值的实现决策/踩坑写入“决策与踩坑”章节（可复用才写，不写过程叙述）并同步候选 lessons（`phper666-teamflow-lesson-deposit` 三硬标准）。偏差处理结论必须可追踪：记录在契约变更记录中；涉及共识语义的偏差先升级共识（`phper666-teamflow-consensus-scan` 闭环）再改契约。

### ④ UI 视觉核验（对照 UI 规范）

UI 类需求（有前端实现）增加第 4 层：对照 `docs/ui/UI规范.md`（配色/字体/组件/布局）核验前端视觉实现；偏离 → 记录偏离清单 + 修复（或显式记录理由）；**UI 规范缺失 → 跳过视觉核验 + 记录风险项**（不阻断，留痕给后续建规范）。

### ⑤ QA 验收用例执行核验（对照 `docs/qa/<id>-<slug>-test-cases.md`，旧 `<id>-test-cases.md` 兼容）

1. QA 在集成后的构建/环境按用例矩阵逐条执行，记录 `PASS / FAIL / BLOCKED` + 证据（环境、构建号/commit、日志/截图/命令）。
2. FAIL → 建 Bug/Q-item（关联 TC + 严重度）→ 修复 → 重跑失败用例 + 相关回归 + 冒烟；同一缺陷修复 2 次仍未过 → 停止并升级人工。
3. 覆盖矩阵检查：验收项/关键规则 → TC 无未解释缺口；缺口显式列出并由 QA/PM 确认（接受或补测）。
4. 通过条件：无 open 的 blocker/major 缺陷；blocker 级 TC 全部 PASS（或 blocker/major 经责任人显式接受并记录理由）；覆盖缺口已说明。
5. 结果写入 QA 报告/记录（可合并进 `docs/records/<id>-record.md` 核验记录节）；未通过 → 留 Verify，不 Done。

**核验通过 = 设计核验无偏离（或已显式记录）+ 契约核验零偏差 + ③ 核对清单无阻断项**（复杂任务 PRD/原型已补产、判级匹配、实现/质量证据记录完整；未配置工具的风险已如实记录，不阻断）+ **④ UI 类需求视觉核验无阻断偏离（或已记录）** + **⑤ QA 用例执行满足通过条件**，之后才可宣称交付完成、进入沉淀。

**说明**：工具检查是可选项——`docs/spec/tools.json` 未配置/工具未安装/无 runtime **不阻断 Done**，只记录未验证风险；客户在 CI/提交后钩子设强制门禁则由客户环境决定是否拦截。

**核验通过 → 更新 ticket 状态**：从 Verify 移到 Done（更新载体，按 `phper666-teamflow-consensus-scan/references/载体适配.md` 映射）——核验落地动作，不是随便改状态。**核验不通过 → 留在 Verify + 记录缺口**（偏差清单/待修复项），不移 Done。核验通过后 → 提示用户走 `phper666-git-pr` 提 PR 合并（顺序 A：核验通过才进主分支），合并后按 git-pr 清理分支与 worktree。

## 范围收缩门禁

当用户要求“不做、去掉、跳过、不校验、不鉴权、不审计、不隔离”等范围收缩时，先回显：受影响的接口、Schema、错误场景和测试；兼容性、数据安全、审计和合规风险；仓库中已有代码、migration 或配置的反向证据；后续补齐路径。涉及权限、凭据、租户隔离、PII、幂等或事务时，必须等待用户明确确认后才能修改契约。
