---
name: phper666-teamflow-tech-design
metadata.source: https://github.com/phper666/ai-workflow-skills
description: PRD/共识后、实现前的 Design Review 技术方案设计：所有产品需求（含小需求/单模块/复用现有模式）都必须产出 docs/design/<id>-<module>-{prd_slug}-design.md 一份 Design Review 文档；默认 Design-first（技术评审通过/文档 frozen 后再收敛冻结契约；外部接口已固定可 Contract-first）；开发开始前 Design Review 文档与契约文档均须 frozen；复杂/高风险完整版并建议开会（团队决定），常规/小需求精简版；含流程图/数据库表字段/API/接口/依赖服务/工程基线/评审问题闭环。当用户说"技术方案"、"设计文档"、"设计方案"、"design review"、"怎么实现"、"02-design"、"先设计再开发"时使用。角色中立。
---

# Design Review 技术方案设计（全量产出 · 深度分级）

PRD/共识后、实现前：把共识（业务事实）与接口/数据设计之间的 "how" 落成一份可评审、可追溯、可对照、可传播的 **Design Review 文档**。

**核心规则：所有产品需求都必须产出这份 Design Review 文档；深度按复杂度分级，不按需求大小跳过。默认 Design-first：技术评审通过（或团队决定不开会 + 自检）/文档 frozen 后才收敛冻结契约并进入开发；契约与 Design Review 文档均 frozen 才可开始开发。是否召开 design review 会议只给建议，由团队决定并写入文档。**

## 顺序模式（Design-first 默认 / Contract-first 可选）

| 模式 | 适用场景 | 顺序 |
|:-----|:---------|:-----|
| **Design-first（默认）** | 内部常规需求；后端设计定义 API/表结构/依赖 | PRD + 共识 → ticket → 产出 Design Review 文档（draft；含流程图/表字段/API 草案/依赖）→ 技术评审（团队决定是否开会；问题闭环）→ Design Review 文档 frozen → 契约 + OpenAPI 定稿并冻结（FE/QA 复核）→ 开发 |
| **Contract-first（可选）** | 外部接口已固定、跨团队契约已锁定或先有接口约定 | 外部契约先冻结 → 按已冻结契约产出 Design Review 文档 → 评审/自检 frozen → 开发 |

- **硬门禁**：进入开发前，Design Review 文档必须 `frozen`（技术评审通过或团队决定不开会+自检），且契约文档必须 `已冻结`；缺一不得开发（含创建实现子任务）。
- Design-first 下契约可先有 `草案/待评审` 版本供设计参考与 FE/QA 预 mock；技术评审改动接口/数据/依赖时，必须同步更新契约草案 + QA + Design，评审通过后再冻结契约。
- 契约/OpenAPI 是接口字段结构的唯一权威；Design Review 文档写设计摘要与契约链接，避免重复字段表漂移。

## 判级矩阵

| 级别 | 触发条件 | 文档要求 | 会议建议（团队决定） | 实现纪律 |
|:-----|:---------|:---------|:---------------------|:---------|
| **复杂** | 跨模块协作、新架构/greenfield、契约变更、状态机、外部系统集成、需求探索判定复杂 | 完整 Design Review 文档：备选方案、接口/数据、关键流程、权限/安全/兼容、回滚、测试、风险、评审问题表 | 建议开会评审 | 完整实现纪律（TDD + 可选工具检查/质量审查 + QA 验收用例） |
| **常规 / 小需求** | 单模块改动、CRUD、纯 UI、已有模式的简单延伸、小改动 | **仍必须产出精简版 Design Review 文档**（1 页左右，模板字段保留；不适用字段写“不适用”，不得跳过文档） | 不强制开会，团队可决定是否需要文档走查/会议 | 轻量实现纪律（必要测试 + 已配置工具记录/未配置风险 + 工程基线三问复核） |
| **安全敏感** | 密钥/权限/支付/资金/数据（叠加在任一级之上） | 完整 Design Review 文档 + 明确权限/安全/回滚/风险 | 建议开会评审 | 若配置 `security_scan` 必须运行并记录/处置 findings（不得静默忽略）；未配置记录“安全未本地验证风险”，不阻断流程（客户可在 CI 强制） |

无法判断 → 按「有没有实现形态的选择 / 是否跨边界」判断：有则按复杂写完整版并建议开会；没有则按常规写精简版，仍必须产出文档。

> 范畴说明：本规则覆盖**所有产品需求**（含小需求/单模块/复用现有模式）。纯 Bug 修复/不改业务语义的技术重构走独立轻量流程（见 `phper666-teamflow-implement-discipline` 散任务路由），不强制四件套；若 Bug/重构改变业务规则或接口契约，则回补共识/契约/QA/Design。

## 需求探索（复杂任务前置，必产）

1. 探索式提问：目标 / 边界 / 约束 / 验收标准逐条确认
2. **产出 PRD**：`docs/prd/<date>-<slug>-prd.md`（需求可回溯权威文档）
3. **产出原型**（UI 类）：`docs/prototype/<date>-<slug>-prototype`（与 PRD 同 slug）；**UI 类确认/更新 `docs/ui/UI规范.md`**（配色/字体/组件/布局，从原型提取；前端实现读它做视觉基准）
4. PRD + 原型 → `phper666-teamflow-consensus-doc` 建共识（绑定 PRD/原型链接）→ 契约 → 本 Design Review 文档
5. 回溯链闭合：PRD + 原型 → 共识 → 契约 → Design Review → 实现 → 交付核验（三层含 PRD+原型落实）

常规任务可轻量 PRD；但所有产品需求的共识/契约/QA/Design 四件套都必须存在（本 skill 负责 Design Review 文档）。

## 工程基线三问（并入 Design Review 文档入口，非独立 Gate）

1. **git 现场对吗？** 无 git → 标记“未做版本控制”（可引导安装，不强制）；有 git 但现场不对（main 主工作区开发需求 / 混入无关改动）→ 按团队配置 worktree 模式先归位（见 phper666-git-worktree），再进实现
2. **有脚手架吗？**（package.json 等）→ 无：按技术栈搭最小骨架
3. **有测试框架吗？** → 无：按测试分层搭最小框架（单测必选；集成测试跨模块/外部依赖时必选；e2e 可选）

- 可选工具检查/质量基线（不计入三问、不阻断）：方案写质量约束/验收关注点；实现阶段读 `docs/quality/`（CQ-Sxxx/CR-xxx，若已建）与按模块检索的 lessons；`docs/spec/tools.json`（模板 `templates/tools.json`）可只配部分/完全不配，缺工具/未配置/无 runtime 只记录未验证风险，不阻断判级/方案/实现；缺能力可回 `phper666-teamflow-workflow-setup` Phase 1.5 补配/补装（合约见 `phper666-teamflow-implement-discipline/references/tool-capabilities.md`）。
- **技术栈决策**：按需求特征推荐候选 1-2 个 + 理由 → 选项（`□ 候选 A（推荐）` / `□ 候选 B` / `□ 其他：____`）→ 客户选择落进方案并搭脚手架；不选不填 → 评审时收敛确认。参考：桌面壳 Electron/Tauri；Web 管理系统 React/Vue + 主流后端；CLI Node/Python/Rust；存量跟随团队既有栈。
- **测试分层**：单元测试必选（核心路径）；集成测试跨模块/外部依赖真实协作（DB/API/文件系统/子进程）必选；e2e 可选（UI 主链路）。框架参考：JS/TS vitest（+Playwright）；Python pytest（+Testcontainers）；Java JUnit（+Testcontainers）；Rust cargo test；Go go test（+httptest）。
- **代码仓开发规范（BE/FE 各自代码仓，不放 docs 仓）**：接入时由 `phper666-teamflow-workflow-setup` **Phase 0.9** 落地（仓根 `AGENTS.md` 指向 `docs/development/backend-development-conventions.md` / `frontend-development-conventions.md`，模板 `templates/后端开发规范模板.md` / `templates/前端开发规范模板.md`）；Design Review §3.8 引用对应规范与构建/测试/lint/PR review 命令，实现纪律与 PR CI 读取执行；规范缺失先回 setup Phase 0.9 补，暂无法补则记录风险，不阻断流程。

## 产出：一份 Design Review 文档

- 路径：`docs/design/<id>-<模块>-{prd_slug}-design.md`（与 docs/api/ 平级；不引入第二套文档体系）。
- 模板：**`references/design-review-template.md`**（唯一主模板；只产出这一份文档，不再另写第二份“技术方案”）。
- 技术评审通过（或团队决定不开会+自检）/文档 `frozen` 后才进入开发；默认 Design-first 下，此时契约 + OpenAPI 再从评审后的设计收敛并冻结（FE/QA 复核），契约与文档均 frozen 后才可拆实现子任务/开发。Contract-first 时契约先冻结，再产出实现设计；契约冻结后如有接口变更仍须走变更流程同步。
- `<id>` 优先用后端实现子任务 key（如 `scrum-6-壳骨架-m1-design.md`），无 ticket 用共识拆解的子需求编号；同一子需求的 design 与 `docs/records/<id>-{prd_slug}-record.md` 必须用同一 id 与同一 prd_slug（回溯链：工作项 → 子任务 → 方案 → 记录）。`{prd_slug}` = 需求标识；**需求标识必填，不留空占位**。**跨期约束**：id 必须含「期」维度——多期项目禁止跨期复用编号（建议 `<期>-<子需求>` 如 `M2-S1` 或模块独立编号段如 `B1-B5`）。
- 精简版规则（常规/小需求）：保留模板全部标题，不适用节写“不适用（原因）”；内容压到 1 页左右；评审方式写“团队决定不开会/文档走查/自检”等；`文档状态` 仍可在自检后置 `frozen`。
- 最小模板必须包含：评审信息、背景与目标、现状与问题、方案设计（总体方案与流程图、数据库表字段设计、API 接口与数据结构、关键流程与边界、依赖服务与上下游、权限安全兼容、回滚方案、工程约束与基线）、备选方案与取舍、测试与验收重点、风险与未决问题、评审问题与行动项、会议记录、变更记录。
- 流程图、数据库表字段设计、API 接口/数据结构、依赖服务与上下游是设计文档的常规内容：无则在该节写“不适用（原因）”，不得直接删掉章节；详细内容可链接契约/OpenAPI/迁移文件，但不能缺失影响判断。
- 只有确需 UI/架构细节时再展开附录；不得复制 PRD 正文。

**期编号决策模型**：期编号 = 逻辑分组标识，发布后不重排；排期 = 独立维度，动态调整；分水岭 = 编号是否已锁（共识/契约已生成）——已锁→插入需求新开期/独立段（不重排），未锁→可并入当前/未来期；优先级决定插队/排队；性质决定新期/增补段（独立新需求→新期/独立段；对已发布期增补→`M2-<后缀>`，如 `M2-重构`/`m2refactor`/`m2add`）；产品重构（改行为）挂原 PRD+走 `phper666-teamflow-change-propagation`，技术重构（保行为）独立散任务（`[模块][重构] <描述>`）无契约变更；禁止 `M2.1`/`M2.2` 版本号式命名。分支模型见全局 AGENTS.md `team-workflow`（主分支共享文档 / `feature/<需求标识>` 需求专属；契约/设计/记录跟 feature 走）。

## Design Review 会议与问题更新闭环

- 会议是**可选**的：workflow 根据复杂度和触发项给出“建议开会/可不安排会议”的建议，**团队决定是否开会**，结果写入文档 §0「评审方式」/§8「会议记录」。
- 未开会：作者完成自检并记录“团队决定不开会/文档走查”后，文档可置 `frozen`，作为后续追溯与 AI 上下文。
- 开会：沿用团队现有 design review 会议，不新增会议；会后把结论、参会角色、问题行动项写回**同一份文档**，不另建第二份文档。
- **会上有问题的状态流转**：
  - `通过`（无 blocker）→ 文档置 `frozen`；
  - `有条件通过`（存在 blocker）→ 文档保持 `draft`（或评审结论 `有条件通过`），blocker 全部关闭并经复核确认后才 `frozen`；
  - `退回` → 文档保持 `draft`，修改后重新评审/复核，通过后才 `frozen`；
  - 有 blocker 未关闭：不得进入开发拆票/实现。
- **问题行动项表**（§7）字段：`ID（DR-xxx）| 提出角色 | 问题/结论 | 级别 blocker/major/minor | 影响产物 | 处理方式 | 负责人 | 截止 | 状态 open/closed`。
- **按问题类型更新**：
  | 会上问题类型 | 更新动作 |
  |:--|:--|
  | 纯实现方案调整（模块/流程/选型） | 只更新 Design Review 文档 + 变更记录 |
  | 业务规则/边界有歧义 | 建/更新 Q-item → 回答并回写共识 → 共识升版本 → 变更传播（`ref_scan` + 影响清单）→ 契约/QA/Design 同步 |
  | 接口/字段/错误码/数据模型变化 | 更新契约 + OpenAPI（HTTP 时）+ QA 用例 + Design |
  | 验收场景/测试口径变化 | 更新 QA 验收文档并绑定规则/AC |
  | 不阻塞上线的小项 | 可 `frozen`，但行动项保留 owner/截止并跟踪关闭，不得丢失 |
- 每次更新后必须跑一致性校验（`scripts/workflow-check.py` 或 `validate-workflow-consistency.py`），确保共识版本、规则索引、契约、QA、Design 版本引用一致；禁止只改 Design 而不更新受影响产物。

## 方案前 lessons 检索（P0）

所有等级在写 Design Review 文档前执行检索（无命中写 `lessons_checked: 0`）：

```bash
python3 <skills_root>/phper666-teamflow-lesson-deposit/scripts/lessons_tool.py find \
  --repo . --module <模块> --text "<需求摘要>" \
  --tags architecture,config,performance,concurrency,data-migration \
  [--paths <相关代码路径>] [--deps <依赖>] --limit 10 --json
```

- 只读命中 0–3 条 active；检查 `applies_to` / `not_applicable`；`promoted_to` 非空优先读目标规则/测试；
- 文档「评审信息 / 背景与目标 / 风险与未决问题」记录 `参考 lessons: L-xxxx`；无命中写 `lessons_checked: 0`；不全量加载；
- 线索不够再读 `docs/lessons/INDEX.md` 或说明性 grep，禁止把整库塞进上下文。

## 流程位置

1. PRD/共识就绪（契约可先有草案；Contract-first 时契约可先冻结）→ 2. 判级（复杂/常规/安全敏感）→ 3.（复杂）需求探索（PRD+原型必产）→ 4. 所有产品需求产出 Design Review 文档 + 工程基线三问/技术栈决策 → 5. 建议是否开会（团队决定）；有会则记录问题并按影响路由更新/review → 6. 文档 `frozen` →（Design-first）契约/OpenAPI 定稿并冻结（FE/QA 复核）→ 7. Design 文档与契约均 frozen 后进入实现（phper666-teamflow-implement-discipline）→ 8. 交付核验对照本方案（设计核验，见 `phper666-teamflow-story-to-contract` 交付核验模式 ①）

## 纪律

- **角色中立**：产出由当前实现角色完成；评审按 `docs/spec/团队配置.md` 的「评审机制」两级表（**需求级覆盖 > 项目级默认 > 默认 self-check**），不绑定平台特定角色。评审机制只决定是否需要外部评审/审批；**Design Review 文档本身所有产品需求必产**。
- **评审机制四选一**（完整语义与修改方法见 `docs/团队AI研发工作流-配置说明.md`）：**self-check**（AI 自查通过即 frozen，默认）/ **review**（先给用户/指定人 review 再 frozen，不表态则阻塞）/ **review-auto**（先给用户 review 给选项，用户跳过则 AI 自查后 frozen，不阻塞也不黑盒）/ **gate**（正式 Gate 评审，留痕：评审人/机制 + 日期 + 结论）。团队决定开 design review 会议时，建议使用 `review` / `gate` 并在文档留痕。
- **review-auto 交互**：方案 draft 产出后 AI 问用户 `[A] 通过（直接冻结）` / `[B] 要改（列问题 → AI 修订 → 再看 → 确认才冻结）` / `[C] 跳过（AI 按评审清单自查 → 通过则冻结）`；只有用户明确选 C 才降级 AI 自查，不默认跳过。
- 方案只写当前变更需要的，不写脚手架式未来设计（YAGNI）；评审不过 → 修订方案再评审，不得带病进实现；技术评审通过/团队决定不开会 → 状态置 frozen 并在文档「评审信息 / 会议记录」留痕，**未 frozen 不得进实现/开发**；Design-first 下契约未冻结也不得进开发。
- 方案随实现演进：有意偏离 → 显式更新方案文档 + 记录理由，不静默漂移；架构/机制级重大偏离 → 回 draft 重新评审；可复用设计决策/取舍 → 候选 lessons（见 `phper666-teamflow-lesson-deposit` 三硬标准）；技术栈/测试框架决策落进方案后即为准，实现不擅自更换。

## 评审指南（人工 review / design review 会议时参考）

reviewer 重点看：是否覆盖契约全部接口/状态/约束（对照 `docs/api/`）；是否遗漏共识规则（CON-Rxxx）；方案边界、备选方案取舍、数据/接口影响、权限安全兼容、回滚与测试是否可执行；是否过度设计（YAGNI）或漏选关键机制；模块划分/扩展点/可测试性是否合理；待拍板问题是否有 owner/截止。

流程：reviewer 列具体可执行问题（写入 §7 行动项表）→ AI/作者修订文档（影响共识/契约/QA 时按上表同步更新）→ 修订后再给 reviewer 复核 → 所有 blocker 关闭后确认 frozen → 结论留痕。会议无法拍板的事项保留 open 并升级负责人，不静默通过。
