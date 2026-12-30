---
name: phper666-teamflow-tech-design
metadata.source: https://github.com/phper666/ai-workflow-skills
description: PRD/共识后、实现前的 Design Review 技术方案设计：所有产品需求（含小需求/单模块/复用现有模式）都必须产出 docs/design/<id>-<module>-{prd_slug}-design.md 一份 Design Review 文档；默认 Design-first（技术评审通过/文档 frozen 后再收敛冻结契约；外部接口已固定可 Contract-first）；开发开始前 Design Review 文档与契约文档均须 frozen；复杂/高风险完整版并建议开会（团队决定），常规/小需求精简版；含流程图/数据库表字段/API/接口/依赖服务/工程基线/评审问题闭环。当用户说"技术方案"、"设计文档"、"设计方案"、"design review"、"怎么实现"、"02-design"、"先设计再开发"时使用。角色中立。
---

# Design Review 技术方案设计（全量产出 · 深度分级）

PRD/共识后、实现前：把共识（业务事实）与接口/数据设计之间的 "how" 落成一份可评审、可追溯、可对照、可传播的 Design Review 文档。**所有产品需求必须产；深度按复杂度分级，不得跳过。**

## 硬门禁

- **产出**：所有产品需求必须产出 `docs/design/<id>-<模块>-{prd_slug}-design.md`，不得跳过；发布/预发环境 Bug 修复走 `phper666-teamflow-bugfix`；非发布环境纯 Bug 修复/不改业务语义的技术重构走独立轻量流程（见 `phper666-teamflow-implement-discipline` 散任务路由），不强制四件套；若改变业务规则/接口契约，必须回补共识/契约/QA/Design。
- **双 frozen（开发前）**：进入开发（含创建实现子任务）前，Design Review 文档必须 `frozen`（技术评审通过，或团队决定不开会 + 自检），且契约文档必须 `已冻结`；缺一不得开发。
- **顺序模式**：
  - **Design-first（默认）**：PRD/共识 → ticket → Design Review 文档 draft → 技术评审/自检 → 文档 frozen → 契约/OpenAPI 定稿并冻结（FE/QA 复核）→ 开发。
  - **Contract-first（可选）**：外部接口已固定、跨团队契约已锁定或先有接口约定的场景 → 外部契约先冻结 → 按已冻结契约产出 Design Review 文档 → 评审/自检 frozen → 开发。是否切换由团队/架构师确认并记录，AI 只提示不自动决定。
- **草案与契约**：Design-first 下契约可先有 `草案/待评审` 供设计/预 mock；评审改动接口/数据/依赖时，必须同步契约草案 + QA + Design，通过后再冻结契约；契约冻结后接口变更须走变更流程同步。契约/OpenAPI 是字段结构唯一权威；Design 写摘要与契约链接，不重复字段表。
- **命名与追溯**：`<id>` 优先后端实现子任务 key（如 `scrum-6-壳骨架-m1-design.md`），无 ticket 用共识拆解的子需求编号；design 与 `docs/records/<id>-{prd_slug}-record.md` 必须同 id、同 `{prd_slug}`（需求标识，必填不留空）；回溯链：工作项→子任务→方案→记录。分支模型见全局 `team-workflow`（主分支=共享文档，`feature/<需求标识>`=需求专属；契约/设计/记录跟 feature）。
- **期编号**：id 必须含期维度，多期禁止跨期复用；期=逻辑分组发布后不重排，排期独立动态调整；已锁（共识/契约已生成）后插入需求新开期/独立段，未锁可并入当前/未来期；优先级决定插队/排队；独立新需求开新期，已发布期增补用 `M2-<后缀>`；用 `<期>-<子需求>`（如 `M2-S1`）或独立段 `B1-B5`，如 `M2-重构`/`m2refactor`/`m2add`；禁止 `M2.1`/`M2.2` 版本号式命名。产品重构（改行为）挂原 PRD + `phper666-teamflow-change-propagation`；技术重构（保行为）为独立散任务（`[模块][重构] <描述>`），无契约变更。

## 判级矩阵

| 级别 | 触发条件 | 文档要求 | 会议建议（团队决定） | 实现纪律 |
|:--|:--|:--|:--|:--|
| **复杂** | 跨模块协作、新架构/greenfield、契约变更、状态机、外部系统集成、需求探索判定复杂 | 完整版 Design Review 文档：备选方案、接口/数据、关键流程、权限/安全/兼容、回滚、测试、风险、评审问题表 | 建议开会评审 | 完整实现纪律（TDD + 可选工具检查/质量审查 + QA 验收用例） |
| **常规 / 小需求** | 单模块改动、CRUD、纯 UI、已有模式的简单延伸、小改动 | **仍必须产出精简版 Design Review 文档**（1 页左右，保留模板全部标题；不适用字段写“不适用”，不得跳过文档） | 不强制开会，团队可决定文档走查/会议 | 轻量实现纪律（必要测试 + 已配置工具记录/未配置风险 + 工程基线三问复核） |
| **安全敏感** | 密钥/权限/支付/资金/数据（叠加在任一级之上） | 完整版 + 明确权限/安全/回滚/风险 | 建议开会评审 | 若配置 `security_scan` 必须运行并记录/处置 findings（不得静默忽略）；未配置记录“安全未本地验证风险”，不阻断流程（客户可在 CI 强制） |

无法判断时：按“有没有实现形态选择 / 是否跨边界”判断；有则按复杂写完整版并建议开会，没有则按常规写精简版，但仍必须产出文档。

## 需求输入与技术方案前置

1. **输入基线归 `phper666-teamflow-consensus-doc`**：需求输入接入/内部需求澄清、PRD/原型 accepted 基线（`docs/spec/inputs/<slug>.json`、`docs/prd/<首次日期>-<slug>-prd.md`、UI 类 `docs/prototype/<首次日期>-<slug>-prototype`）与 `docs/ui/UI规范.md` 更新由 `consensus-doc` Phase 0 负责；本 skill 默认消费已接受基线，不再独立生成第二份 PRD/原型。
2. **无 PRD/原型**：先转 `phper666-teamflow-consensus-doc` 走需求输入接入/内部需求澄清并确认 accepted 基线（只有模糊想法走内部澄清；已有外部 PRD/原型默认只做接入，不强制重做）；再回到本 skill 做 Design Review。
3. **回溯链**：accepted PRD/原型基线 → `consensus-doc` 共识 → 契约 → 本 Design Review 文档 → 实现 → 交付就绪核验 → 上线验收；必须以 `docs/spec/inputs/<slug>.json` 为 accepted 基线入口（不兼容无 inputs 元数据的旧路径）。
4. 常规可轻量 PRD；所有产品需求的共识/契约/QA/Design 四件套必须存在（本 skill 负责 Design）。

## 工程基线三问与实现前约束

1. **git 现场？** 无 git → 标记“未做版本控制”（可引导安装，不强制）；现场不对（main 工区开发需求/混入无关改动）→ 按团队配置 worktree 模式归位（见 phper666-git-worktree）再实现。
2. **有脚手架？**（package.json 等）无则按技术栈搭最小骨架。
3. **有测试框架？** 无则按测试分层搭最小框架（单测必选；集成测试跨模块/外部依赖时必选；e2e 可选）。

- **可选工具/质量（不阻断判级/方案/实现）**：方案写质量约束/验收点；实现读 `docs/quality/`（CQ-Sxxx/CR-xxx，若有）与按模块检索 lessons；`docs/spec/tools.json`（模板 `core/templates/tools.json`）可只配部分/不配，缺工具/未配置/无 runtime 只记未验证风险；缺能力回 `phper666-teamflow-workflow-setup` Phase 1.5 补配/补装（合约见 `phper666-teamflow-implement-discipline/references/tool-capabilities.md`）。
- **技术栈决策**：推荐候选 1-2 个 + 理由，客户选择落进方案并搭脚手架；未选 → 评审收敛；存量跟随现有栈，新栈从候选/参考（Electron/Tauri、React/Vue、Node/Python/Rust）选择。
- **测试分层**：单元必选（核心路径）；集成测试跨模块/外部依赖真实协作（DB/API/文件系统/子进程）必选；e2e 可选；框架参考 vitest/pytest/JUnit/cargo/go test。
- **代码仓开发规范**：BE/FE 各自仓根 `AGENTS.md` 指向 `docs/development/backend-development-conventions.md` / `frontend-development-conventions.md`（不放 docs 仓；`phper666-teamflow-workflow-setup` Phase 0.9 落地；模板 `core/templates/后端开发规范模板.md` / `core/templates/前端开发规范模板.md`）。
- Design §3.8 引用规范与构建/测试/lint/PR review 命令；缺失先回 setup 补，暂不能补则记风险，不阻断。

## 产出、模板与校验

- **模板**：`references/design-review-template.md` 是唯一主模板；产出前必须读取并按模板全部章节输出（含方案设计各小节、测试与验收、风险、评审问题、会议记录、变更记录；不得删章节）。只产出这一份文档，不另写“技术方案”。
- **不删章节**：流程图、数据库表字段设计、API 接口/数据结构、依赖服务与上下游等无内容时写“不适用（原因）”，不得直接删掉章节；详细内容可链接契约/OpenAPI/迁移文件，但不能缺失影响判断；不得复制 PRD 正文；只有确需 UI/架构细节时再展开附录。
- **精简版**：常规/小需求保留模板全部标题，内容压到 1 页左右；不适用节写“不适用（原因）”；评审方式写“团队决定不开会/文档走查/自检”；自检后可置 `frozen`。
- **校验**：每次更新后运行 `scripts/workflow-check.py` 或 `validate-workflow-consistency.py`，确保共识版本、规则索引、契约、QA、Design 引用一致；禁止只改 Design 而不更新受影响产物。

## 会议、评审与问题闭环

- 会议**可选**：按复杂度建议是否开会，**团队决定**并写入 §0「评审方式」/§8「会议记录」；沿用现有 design review 会议，不新增会议；结论与行动项写回同一文档。
- 未开会：自检并记录“团队决定不开会/文档走查”后可 `frozen`。
- 开会状态：`通过`（无 blocker）→ `frozen`；`有条件通过`（有 blocker）/`退回` → 保持 `draft`，blocker 关闭并复核后才 `frozen`；**有 blocker 未关闭：不得进入开发拆票/实现**。
- 问题行动项表（§7）字段：`ID（DR-xxx）| 提出角色 | 问题/结论 | 级别 blocker/major/minor | 影响产物 | 处理方式 | 负责人 | 截止 | 状态 open/closed`。
- 按问题类型更新：
  | 问题类型 | 更新动作 |
  |:--|:--|
  | 纯实现方案调整（模块/流程/选型） | 只更新 Design + 变更记录 |
  | 业务规则/边界有歧义 | 建/更新 Q-item → 回答回写共识 → 升版本 → 变更传播（`ref_scan` + 影响清单）→ 契约/QA/Design 同步 |
  | 接口/字段/错误码/数据模型变化 | 更新契约 + OpenAPI（HTTP）+ QA + Design |
  | 验收场景/测试口径变化 | 更新 QA 文档并绑定规则/AC |
  | 不阻塞上线的小项 | 可 `frozen`，行动项保留 owner/截止跟踪关闭，不得丢失 |

## 方案前 lessons 检索（P0）

所有等级在写 Design Review 文档前执行检索（无命中写 `lessons_checked: 0`）：

```bash
python3 <skills_root>/phper666-teamflow-lesson-deposit/scripts/lessons_tool.py find \
  --repo . --module <模块> --text "<需求摘要>" \
  --tags architecture,config,performance,concurrency,data-migration \
  [--paths <相关代码路径>] [--deps <依赖>] --limit 10 --json
```

- 只读命中 0–3 条 active；检查 `applies_to` / `not_applicable`；`promoted_to` 非空优先读目标规则/测试；文档「评审信息 / 背景与目标 / 风险与未决问题」记录 `参考 lessons: L-xxxx`；不全量加载。
- 线索不够再读 `docs/lessons/INDEX.md` 或说明性 grep；禁止把整库塞进上下文。

## 流程位置与评审机制

PRD/共识 → 判级 →（复杂）需求探索 → Design Review 文档 + 工程基线/技术栈 → 建议开会（团队决定）→ 问题闭环 → 文档 `frozen` →（Design-first）契约/OpenAPI 冻结（FE/QA 复核）→ 双 frozen 后实现（`phper666-teamflow-implement-discipline`）→ 交付就绪核验对照本方案（①设计核验，见 `phper666-teamflow-story-to-contract`）→ 合并后上线验收。

- **角色中立**：产出由当前实现角色完成，不绑定平台特定角色；评审按 `docs/spec/团队配置.md`「评审机制」两级表（需求级覆盖 > 项目级默认 > 默认 self-check）；评审机制只决定是否需外部评审，**Design Review 文档所有产品需求必产**。
- **评审模式**（详见 `docs/团队AI研发工作流-配置说明.md`）：`self-check`（AI 自查通过即 frozen，默认）/ `review`（用户 review 后 frozen，不表态阻塞）/ `review-auto`（方案 draft 后问用户 A 通过 / B 要改 / C 跳过；仅明确选 C 才自查后 frozen，不默认跳过）/ `gate`（正式 Gate 留痕评审人/机制+日期+结论）；开会建议 `review`/`gate`。
- **纪律**：只写当前变更所需，不写脚手架式未来设计（YAGNI）；评审不过 → 修订再评审，不得带病进实现；通过/团队决定不开会须在文档评审信息/会议记录留痕并 frozen，未 `frozen` 不得进开发；Design-first 下契约未冻结也不得进开发；偏离方案须显式更新文档 + 理由，重大偏离回 `draft` 重审；可复用取舍 → 候选 lessons（见 `phper666-teamflow-lesson-deposit` 三硬标准）；技术栈/测试框架决策落方案后不擅自更换。
- **评审指南**：reviewer 看是否覆盖 `docs/api/` 全部接口/状态/约束与 CON-Rxxx、边界/备选/数据接口影响/权限安全兼容/回滚/测试可执行、YAGNI、模块划分/扩展点/可测试性、待拍板有 owner/截止；问题写入 §7 → 修订（影响共识/契约/QA 按上表同步）→ 复核 → blocker 关闭后 frozen 留痕；无法拍板保留 open 并升级，不静默通过。
