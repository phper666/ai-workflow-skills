---
name: phper666-teamflow-tech-design
metadata.source: https://github.com/phper666/ai-workflow-skills
description: 契约冻结后、实现前的技术方案设计（分级）：复杂/高风险需求产出 docs/design/<id>-<module>-{prd_slug}-design.md 技术方案文档供评审与回验对照；常规/简单需求跳过；复杂任务前置需求探索（PRD+原型必产）；含工程基线三问检查与技术栈决策。当用户说"技术方案"、"设计文档"、"设计方案"、"怎么实现"、"02-design"、"先设计再开发"、或实现前需要架构决策/模块划分/关键机制设计时使用。也用于交付核验时的设计对照（实现 vs 设计方案）。角色中立：不绑定任何具体 agent/平台角色。
---

# 技术方案设计（分级）

契约冻结后、实现前：把共识（业务事实）与契约（接口依赖）之间的 "how" 落成可评审、可对照、可传播的方案。**判定标准一句话：有没有「实现形态的选择」（多条路要选 = 要方案；唯一做法 = 不要）。**

## 判级矩阵

| 级别 | 触发条件 | 要求 |
|:-----|:---------|:-----|
| **复杂** | 跨模块协作、新架构/greenfield、契约变更、状态机、外部系统集成、需求探索判定复杂 | 必出技术方案文档 + 评审；需求探索必产 PRD + 原型（UI 类）；实现走完整实现纪律（TDD + 可选工具检查/质量审查 + QA 验收用例） |
| **常规** | 单模块改动、CRUD、纯 UI、已有模式的简单延伸、无契约变更 | 跳过方案；轻量实现纪律（必要测试 + 已配置工具记录/未配置风险 + 工程基线三问复核） |
| **安全敏感** | 密钥/权限/支付/资金/数据（叠加在任一级之上） | 若配置 `security_scan` 必须运行并记录/处置 findings（不得静默忽略）；未配置记录“安全未本地验证风险”，不阻断流程（客户可在 CI 强制）；见 phper666-teamflow-implement-discipline 工具状态原则 |

无法判断 → 按「有没有实现形态的选择」问一句：有就按复杂出方案，没有就跳过。

## 需求探索（复杂任务前置，必产）

1. 探索式提问：目标 / 边界 / 约束 / 验收标准逐条确认
2. **产出 PRD**：`docs/prd/<date>-<slug>-prd.md`（需求可回溯权威文档）
3. **产出原型**（UI 类）：`docs/prototype/<date>-<slug>-prototype`（与 PRD 同 slug）；**UI 类确认/更新 `docs/ui/UI规范.md`**（配色/字体/组件/布局，从原型提取；前端实现读它做视觉基准）
4. PRD + 原型 → `phper666-teamflow-consensus-doc` 建共识（绑定 PRD/原型链接）→ 契约 → 本方案
5. 回溯链闭合：PRD + 原型 → 共识 → 契约 → 方案 → 实现 → 交付核验（三层含 PRD+原型落实）

常规任务可轻量 PRD（可无原型）；内部小任务可不产 PRD。

## 工程基线三问（并入技术方案入口，非独立 Gate）

1. **git 现场对吗？** 无 git → 标记“未做版本控制”（可引导安装，不强制）；有 git 但现场不对（main 主工作区开发需求 / 混入无关改动）→ 按团队配置 worktree 模式先归位（见 phper666-git-worktree），再进实现
2. **有脚手架吗？**（package.json 等）→ 无：按技术栈搭最小骨架
3. **有测试框架吗？** → 无：按测试分层搭最小框架（单测必选；集成测试跨模块/外部依赖时必选；e2e 可选）

- 可选工具检查/质量基线（不计入三问、不阻断）：方案可写质量约束/验收关注点；实现阶段读 `docs/quality/`（CQ-Sxxx/CR-xxx，若已建）与按模块检索的 lessons；`docs/spec/tools.json`（模板 `templates/tools.json`）可只配部分/完全不配，缺工具/未配置/无 runtime 只记录未验证风险，不阻断判级/方案/实现；缺能力可回 `phper666-teamflow-workflow-setup` Phase 1.5 补配/补装（合约见 `phper666-teamflow-implement-discipline/references/tool-capabilities.md`）。
- **技术栈决策**：按需求特征推荐候选 1-2 个 + 理由 → 选项（`□ 候选 A（推荐）` / `□ 候选 B` / `□ 其他：____`）→ 客户选择落进方案并搭脚手架；不选不填 → 评审时收敛确认。参考：桌面壳 Electron/Tauri；Web 管理系统 React/Vue + 主流后端；CLI Node/Python/Rust；存量跟随团队既有栈。
- **测试分层**：单元测试必选（核心路径）；集成测试跨模块/外部依赖真实协作（DB/API/文件系统/子进程）必选；e2e 可选（UI 主链路）。框架参考：JS/TS vitest（+Playwright）；Python pytest（+Testcontainers）；Java JUnit（+Testcontainers）；Rust cargo test；Go go test（+httptest）。

## 产出

`docs/design/<id>-<模块>-{prd_slug}-design.md`（与 docs/api/ 平级；不引入第二套文档体系）。`<id>` 优先用后端实现子任务 key（如 `scrum-6-壳骨架-m1-design.md`），无 ticket 用共识拆解的子需求编号；同一子需求的 design 与 `docs/records/<id>-{prd_slug}-record.md` 必须用同一 id 与同一 prd_slug（回溯链：工作项 → 子任务 → 方案 → 记录）。`{prd_slug}` = 需求标识（复杂 = PRD 文件名 slug，如 `2026-08-14-m1-prd.md` → `m1`；常规 = 需求 slug，如 `login`），标识方案由哪个需求生成；**需求标识必填，不留空占位**（`scrum-6-壳骨架-login-design.md`）。**跨期约束**：id 必须含「期」维度——多期项目禁止跨期复用编号（建议 `<期>-<子需求>` 如 `M2-S1` 或模块独立编号段如 `B1-B5`）。

**期编号决策模型**：期编号 = 逻辑分组标识，发布后不重排；排期 = 独立维度，动态调整；分水岭 = 编号是否已锁（共识/契约已生成）——已锁→插入需求新开期/独立段（不重排），未锁→可并入当前/未来期；优先级决定插队/排队；性质决定新期/增补段（独立新需求→新期/独立段；对已发布期增补→`M2-<后缀>`，如 `M2-重构`/`m2refactor`/`m2add`）；产品重构（改行为）挂原 PRD+走 `phper666-teamflow-change-propagation`，技术重构（保行为）独立散任务（`[模块][重构] <描述>`）无契约变更；禁止 `M2.1`/`M2.2` 版本号式命名；新期/增补段可开独立会话做上下文隔离，增补段需读旧期上下文（M2 文档），产出归 `M2-<后缀>`，不污染 M2 主产物。分支模型见全局 AGENTS.md `team-workflow`（主分支共享文档 / `feature/<需求标识>` 需求专属；契约/设计/记录跟 feature 走）。

## 内容骨架

```markdown
# <模块>技术方案

> 状态：draft（撰写中）→ frozen（评审通过·冻结，可进实现）

## 1. 背景与范围
- 关联：共识版本 + 规则编号（CON-Rxxx）、契约路径、PRD/原型链接

## 2. 架构决策（含备选）
- 每项决策：方案 A vs 方案 B → 选谁 + 取舍理由；决策必须给理由

## 3. 模块划分
- 模块清单 + 职责边界 + 依赖方向（复杂需求在此承载依赖结构）

## 4. 关键机制实现形态
- 状态机、原子操作、恢复/重试、并发/事务等高风险点的具体实现方式

## 5. 工程基线
- git/脚手架/测试框架状态 + 技术栈决策结果（三问 + 选择/填空/评审结论）

## 6. 目录/工程结构（如适用）

## 7. 风险与对策
- 已知风险 + 缓解 + 兜底

## 8. 核验记录（交付核验时填写）
- 实现 vs 方案偏离清单 + 处理结论（有意偏离更新方案+记录理由 / 无意偏离修实现）
```

## 方案前 lessons 检索（P0）

判级为复杂/安全敏感、或模块已有 lessons 时，在写方案前执行（常规可跳过）：

```bash
python3 <skills_root>/phper666-teamflow-lesson-deposit/scripts/lessons_tool.py find \
  --repo . --module <模块> --text "<需求摘要>" \
  --tags architecture,config,performance,concurrency,data-migration \
  [--paths <相关代码路径>] [--deps <依赖>] --limit 10 --json
```

- 只读命中 0–3 条 active；检查 `applies_to` / `not_applicable`；`promoted_to` 非空优先读目标规则/测试；
- 方案「背景与范围 / 架构决策 / 风险与对策」记录 `参考 lessons: L-xxxx`；无命中写 `lessons_checked: 0`；不全量加载；
- 线索不够再读 `docs/lessons/INDEX.md` 或说明性 grep，禁止把整库塞进上下文。

## 流程位置

1. 契约冻结 → 2. 判级 → 3.（复杂）需求探索（PRD+原型必产）→ 4. 工程基线三问 + 技术栈决策 → 5. 产出方案 + 按评审机制把关 → 6. 实现（phper666-teamflow-implement-discipline）→ 7. 交付核验对照本方案（设计核验，见 `phper666-teamflow-story-to-contract` 交付核验模式 ①）

## 纪律

- **角色中立**：产出由当前实现角色完成；评审按 `docs/spec/团队配置.md` 的「评审机制」两级表（**需求级覆盖 > 项目级默认 > 默认 self-check**），不绑定平台特定角色。
- **评审机制四选一**（完整语义与修改方法见 `docs/团队AI研发工作流-配置说明.md`）：**self-check**（AI 自查通过即 frozen，默认）/ **review**（先给用户/指定人 review 再 frozen，不表态则阻塞）/ **review-auto**（先给用户 review 给选项，用户跳过则 AI 自查后 frozen，不阻塞也不黑盒）/ **gate**（正式 Gate 评审，留痕：评审人/机制 + 日期 + 结论）。
- **review-auto 交互**：方案 draft 产出后 AI 问用户 `[A] 通过（直接冻结）` / `[B] 要改（列问题 → AI 修订 → 再看 → 确认才冻结）` / `[C] 跳过（AI 按评审清单自查 → 通过则冻结）`；只有用户明确选 C 才降级 AI 自查，不默认跳过。
- 方案只写当前变更需要的，不写脚手架式未来设计（YAGNI）；评审不过 → 修订方案再评审，不得带病进实现；评审通过 → 状态置 frozen 并在「评审记录」留痕（评审人/机制 + 日期 + 结论），**未 frozen 不得进实现**。
- 方案随实现演进：有意偏离 → 显式更新方案文档 + 记录理由，不静默漂移；架构/机制级重大偏离 → 回 draft 重新评审；可复用设计决策/取舍 → 候选 lessons（见 `phper666-teamflow-lesson-deposit` 三硬标准）；技术栈/测试框架决策落进方案后即为准，实现不擅自更换。

## 评审指南（人工 review 技术方案时参考）

reviewer 重点看：是否覆盖契约全部接口/状态/约束（对照 `docs/api/`）；是否过度设计（YAGNI：不需要的抽象/机制）或简单设计（漏选该选的架构决策）；技术栈是否贴合项目现状（跟随团队既有栈，不引入无谓新依赖）；是否违背共识规则（CON-Rxxx）；模块划分/扩展点/可测试性是否合理。

流程：reviewer 列具体可执行问题给 AI → AI 修订方案（更新 `docs/design/` 文档 + 记录理由）→ 修订后再给 reviewer 看 → 确认无误才 frozen → 评审结论留痕（评审人/机制 + 日期 + 结论：通过/修订后通过/否决）。
