---
name: phper666-teamflow-consensus-doc
metadata.source: https://github.com/phper666/ai-workflow-skills
description: 团队 AI 研发工作流中 PM 侧的共识文档生命周期管理：需求输入接入（外部 PRD/原型基线、可选 R-xxx 审查、多需求批量、无 PRD 内部澄清）、建立模块共识文档、发布共识基线版本、评审就绪检查（Gate A）、拆解模块子需求。当用户说“接入需求”“接入 m1”“接入 PRD 和原型”“先审查 PRD 和原型再建共识”“只有想法帮我出 PRD 和原型”“建立XX模块的共识文档”“发布共识基线”“评审前检查”“评审结论回写”“拆解XX模块子需求”“共识文档更新了”“给规则建编号/规则编号”时使用。共识文档是业务事实源，下游的扫描、待确认闭环、契约生成、变更传播都引用它。正式 Q-item 在共识基线发布后由 consensus-scan 创建；项目接入走 phper666-teamflow-workflow-setup；规则变更走 phper666-teamflow-change-propagation。
---

# 共识文档生命周期（PM 侧）

管理模块共识文档的完整上游生命周期：**建立 → 发布基线 → 评审就绪 → 拆解子需求**。共识文档回答"业务应该是什么"，是唯一的业务事实源；下游所有产物（待确认项、子需求、契约、测试）都必须绑定它的版本和规则编号。

模板见 `references/模板-共识文档.md`（15 节骨架，含第 3 节领域术语表）；变更摘要模板在 `phper666-teamflow-change-propagation/references/模板-变更摘要.md`（单一源）；多版本迭代/归档/分支约定见 `references/多版本策略.md`（正常迭代不归档，归档只在替换式大变更）。

## Phase 0：需求输入接入与需求探索（复杂任务前置，必产）

**输入**：已有外部 PRD/原型链接或文件、部分输入、只有模糊想法。完整 SOP 见 `references/需求输入接入.md`；元数据/审查/原型 README 模板见同目录 `input-metadata-template.json`、`input-review-template.md`、`prototype-readme-template.md`。

**触发**：语义触发与固定口令进入同一 SOP。产品主入口用自然语言（“接入需求，PRD 在……，原型在……”）；内部/批量可用固定口令：
```text
接入需求：
- 名称/slug：订单取消 / order-cancel（可省略）
- PRD：<链接或文件>
- 原型：<链接或文件；无>
- 模式：直接建共识 | 先审查再建共识 | 只有想法
```
“项目接入/初始化工作流”走 `workflow-setup`；“出技术方案”走 `tech-design`；“生成契约”走 `story-to-contract`。模式不清只问一句（直接建共识还是先审查），不默认切到审查。

1. **判级**：按 phper666-teamflow-tech-design 判级矩阵判定复杂/常规（跨模块、新架构、契约变更、状态机、外部系统集成 = 复杂）。
2. **入口分流**：
   - 外部 PRD + 原型，只说接入/建共识 → 模式 A 直接接入；明确“先审查/拷打/红队” → 模式 B；
   - 只有 PRD 或只有原型 → 模式 C 补缺；只有模糊想法 → 模式 D 内部需求澄清；多个编号需求 → 模式 E 批量拆分。
3. **外部输入处理**：读取/解析 PRD/原型，只做规范化落盘，不重写业务语义；不要求产品放目录/填 JSON。模式 B 只写 `docs/spec/inputs/<slug>-review.md` 的 `R-xxx` 问题清单；审查未通过/未确认不落基线，实质变更由产品在原平台修改后重新提供，不保存历史快照目录。
4. **内部需求探索（仅模式 C 补缺 / 模式 D）**：先查仓库/文档/代码，按决策树/frontier 只问决策问题（目标/边界/约束/验收）；产出内部 PRD + 基线原型（UI 类）。已有外部 PRD 不默认强制重做。
5. **负责人确认（schema 2，必填 owners）**：PM = PRD 作者 / `accepted_by`（成员 id，来自文档仓根 `团队成员目录.json`）；BE/FE/QA = AI 读需求内容 + 该角色候选名册（`团队配置.md` 的 `roles[role]`）**提议**候选，由用户确认后写入 `owners`（AI 不自动拍板）。同角色多人默认先判断是否应拆两个 slug；确需同 slug 多人 → 写 `owners` 全部 id + `lead`（owners 内技术负责人）+ `workstreams`（`{id,name,scope,owners}` 覆盖每位 owner），详见 SOP §3.5。跨团队/跨服务：主需求 A + 对方业务子需求 B（B 写 `parent`，A 写 `cross_team`）；一份 PRD 多需求用 `kind: shared` + `business` + `sections` 切片，不复制 PRD。
6. **接受确认与唯一基线**：产品/PM 确认后（`accepted_by`/`confirmed_at`/`confirmation_ref`）保存当前 accepted 基线：`docs/spec/inputs/<slug>.json`（schema 2）、`docs/prd/<首次日期>-<slug>-prd.md`、UI 类 `docs/prototype/<首次日期>-<slug>-prototype/`（README+屏幕映射）。同一 slug 更新覆盖同一路径（不因日期改名），禁止 `snapshots/<时间戳>/` 历史快照目录。PRD 管业务规则/范围/字段/AC，原型管页面/交互/视觉；冲突记 `R-xxx`，阻断项未解不得接受。
7. **UI 类需求**：`ui_impact=true` 时 accepted 原型不能 `not_applicable`；缺原型则生成内部基线原型或要求补原型。提取/更新 `docs/ui/UI规范.md`（配色/字体/组件/布局，模板 `core/templates/UI规范模板.md`），写版本/来源（哪期/哪个需求）并绑定共识版本，供变更传播和前端验收。非 UI 需求原型写 `not_applicable`。只有原型无 PRD 时，以原型为输入补内部 PRD。
8. **输入元数据与索引**：`scripts/validate/validate-intake.sh` 校验基线/哈希/状态/审查记录；`scripts/intake-index.py` 生成/校验 `docs/spec/输入索引.md`，禁止手工维护第二事实源。外部输入格式/安全边界/原型平台适配见 SOP：Figma/墨刀/其他平台按导出物、截图或可访问链接处理；不写回 Figma。可选适配器/转换/视觉辅助（均只写 staging 或不覆盖基线，不阻断主线）：`adapters/source/` + `scripts/intake-source.py`（只读拉取与 refresh 差异检测）、`scripts/intake-convert.py`（PDF/Word/PPT/图片转 staging Markdown/原型资产）、`scripts/ui-spec-extract.py propose`（含 `scripts/ui-vision-extract.py` 截图 OCR/精确取色/组件候选，仅建议，需人工确认后更新 UI 规范）。
9. **接受后**：从 accepted 基线提取共识进入 Phase 1；旧项目已有 `docs/prd`/`docs/prototype` 无 inputs 元数据时兼容原路径提取。共识发布后外部输入再变化走 `phper666-teamflow-change-propagation`，不静默覆盖。

**回溯链**：accepted 基线（PRD + UI 类原型）→ Phase 1 建共识（绑定 `inputs/<slug>.json` 与基线路径/版本）→ 契约 → 技术方案 → 实现 → 交付就绪核验 → 上线验收（含 PRD+原型落实核对）。复杂任务仍须可回溯到 accepted PRD；UI 类不得缺失原型或显式风险记录。

**Phase 0 完成后**：基线确认后直接进入 Phase 1 建共识；不要问「下一步跑扫描还是发布基线」——固定顺序：建共识 → 用户确认 → 发布基线 → 扫描（用户问顺序也按此答，不给并列选项）。

## Phase 1：建立共识文档

**输入**：accepted 输入基线（`docs/spec/inputs/<slug>.json` + PRD/原型路径；兼容旧项目无 inputs 元数据的 PRD/原型）、已有共识（更新场景）、或仅口头业务描述（按 Phase 0 模式 D 补齐）。

**业务类 lessons 参考（P1，模块已有 lessons 时）**：运行 `lessons_tool.py find --repo . --module <模块> --text "<需求/PRD 摘要>" --tags state-machine,validation,auth,api-contract --limit 5 --json`；只采用 `type: domain-rule/decision` 且 `applies_to` 适用、非 `not_applicable` 的条目（工程实现坑不进共识）；记录 `参考 lessons: L-xxxx` 或 `lessons_checked: 0`；不全量加载。

1. **命名与需求标识**：`共识-{模块}-{需求标识}.md`（如 `共识-桌面壳-m1.md`、`共识-桌面壳-login.md`）。需求标识：复杂需求=PRD 文件名 slug（如 `2026-08-14-m1-prd.md` → `m1`），常规需求=需求 slug（如 `login`，查 `docs/` 已用避免重复，有则 `login2`）；同模块各需求独立隔离。
2. 有 accepted PRD/原型（或兼容的旧 PRD/原型）→ 读取并按 15 节骨架**提取整理**，不重写、不翻译成新叙事；外部原件不改写，共识是业务事实源。§1 文档元信息记录 `输入基线：docs/spec/inputs/<slug>.json` 与当前基线路径/版本（旧项目无元数据时记录兼容路径）。
3. 纯口头/无输入 → 先按 Phase 0 模式 D 完成内部需求澄清与 accepted 基线，再按 15 节逐节采集确认。
4. 规则编号：为关键业务规则建立稳定编号（`CON-R-{需求标识}-{序号}` 起，如 `CON-R-m1-001`、`CON-R-login-001`——**各需求独立编号域，不撞号**；查 `docs/spec/规则索引.md` 现有编号避免冲突），每条规则记录：描述 / 来源 / 当前结论 / 变更状态。**存量 `CON-R001` 历史编号不重排**（新规则用新格式）。关键验收标准同时编号（`ACC-{需求标识}-{序号}`，如 `ACC-m1-01`）并写入 §8「验收标准（AC）」子表、关联规则。
5. 领域术语表：从 PRD/原型/讨论提取候选词，挑「重要+有歧义风险」的写定义+出处到「领域术语表」；评审发现歧义补条目。**跨模块共享术语**在任一模块共识（主模块）定义，其他模块引用「术语：见 共识-<主模块> §3」，不重复定义；主模块术语变更走 `phper666-teamflow-change-propagation` 跨模块协调通知。
6. 显式记录三样负面清单：**未决项**（PRD 里的"待定/稍后/未确认"字眼自动抓取登记到 §11 `U-xxx`；审查遗留问题由接入记录转 `U-xxx`，不直接建正式 Q-item）、**适用范围**（管哪些模块、不碰哪些）、**不做事项**（明确排除的需求）。没写这三样，别人会默认"没写=可以做"。
7. 检查自相矛盾：同一事实两处说法不一致时，停下来问用户，不自行取舍。

**TBD 纪律**：业务事实不确定就标未决项，**禁止编造**。你追问得越细，共识越准；PRD 有洞，共识就显式标洞，而不是帮你补。

**Phase 1 完成后**：展示摘要（结构/规则编号/未决项/不做事项）并询问确认；确认后进入 Phase 2 发布基线（自动生成扫描通知）→ 扫描。**顺序固定：基线 → 扫描**，不提供「先扫描」（扫描输入必须是基线版本，Q-items 需绑定版本号）。

## Phase 2：发布共识基线

用户确认文档内容后：

1. 升版本号+更新时间（不可歧义，如 v1.0；禁止 `final_v2_最终版` 式命名）。按 SemVer：兼容小变更/新功能 → `vX.Y` 递增；破坏兼容/架构/重构/迁移 → 升主版本（`v1.x → v2.0`），不无限叠加 v1.x。
2. 关联 accepted 输入基线（`docs/spec/inputs/<slug>.json`）、原型、父需求/Epic、来源材料链接
3. 生成扫描通知：范围 + 截止时间（内容：请 BE/FE/QA 在 X 前完成扫描）
4. 版本记录写入 `docs/spec/变更摘要-<模块>.md`（L2 详情：版本行 + 本版本规则变化条目，模板见 phper666-teamflow-change-propagation references），同时双写一行索引到 `docs/spec/变更摘要.md`（L1）——**版本记录的详情事实源在 L2 模块文件**；文档附录版本记录表只留一行指针（`版本 | 日期 | 变更摘要条目引用`），不复制详情

**产出**：共识基线版本 + 扫描通知。后续所有问题必须绑定此版本。

## Phase 3：评审就绪检查（Gate A）

会前模式：用户说"评审前检查"时执行，输出"可以开评审 / 还差 X 项"：

- [ ] 结构完整，无明显自相矛盾
- [ ] 关键规则可被唯一引用（编号存在且索引登记）
- [ ] 未决项有登记（§11 `U-xxx`；不要求清零，但必须显式）
- [ ] 输入基线可追溯（`inputs/<slug>.json` 与 accepted PRD/原型路径；旧项目兼容路径）；R/U/Q 阶段映射无不一致（基线前不出现正式 Q-item）
- [ ] P0 待确认项已清零（查 Q-items 载体，见 phper666-teamflow-consensus-scan）
- [ ] 文档版本可追踪
- [ ] 适用范围 / 不做事项已写
- [ ] 本版本有规则变化时，`docs/spec/变更摘要-<模块>.md` 已生成对应条目（版本行 + 规则条目，见 phper666-teamflow-change-propagation 模板）

会后模式：用户说"评审结论回写"时执行：
1. 评审中确定的结论写入正文（不留在会议纪要）
2. 会议新发现的问题 → 走待确认闭环（phper666-teamflow-consensus-scan；已有共识基线版本后才创建正式 Q-item），不例外
3. 升版本 + 输出结构化变更摘要（`docs/spec/变更摘要-<模块>.md` 追加条目，模板见 `phper666-teamflow-change-propagation/references/模板-变更摘要.md`）

**评审的作用是验证已成形共识，不是第一次发现问题**。会前发现问题多，说明 Phase 1 或扫描没做完，先回去补，不硬开评审。

## Phase 4：拆解模块子需求

用户确认基线稳定后（Gate A 通过）：

1. 按模块拆子需求（Story/父需求级），每个子需求绑定：共识文档版本 + 引用规则编号 + 验收标准（可测试）+ 不做事项 + **来源 PRD**（该子需求由哪个 PRD 生成，一期可多个 PRD）
2. 标注依赖：依赖模块 / 第三方 / 跨团队协调项
3. 范围检查：每个子需求可由一个交付周期覆盖
4. **只建 PM 侧的子需求**。BE/FE/QA 各自的交付任务由各角色自己建（BE 用 phper666-teamflow-story-to-contract 的创建流程，FE/QA 用各自流程），不替别人建任务

**产出落地动作（Gate B 通过前必须完成，缺一不得进入契约阶段）**：

1. **子需求清单写入共识文档附录**（§15 附录：编号/验收标准/规则绑定/依赖/顺序/**来源 PRD**）。
2. **PM 侧子需求 ticket 化**：写 ticket 载体（类型按载体映射：Story/User story/需求；字段：优先级/规则编号），ticket id 记入附录。**ticket 命名两类**：子需求类 `[模块][需求标识] <子需求编号> <名称>`（如 `[Hull][m1] S1 壳骨架与进程管理`；需求标识必填=PRD slug 如 `m1` 或常规 slug 如 `login`，不留空）；散任务类 `[模块][类型] <描述>`（如 `[Hull][Bug] 升级回滚后残留检测误判`）。
   **描述=快照+指针**：展开共识关键验收点（2-5 行可测试条目）+「依据：共识 vX.Y §A.B；冲突时以共识为准」；共识变更只改共识正文，不回写历史快照。**共识版本字段=所属共识当前版本**（查 `docs/spec/共识-<模块>-<需求标识>.md` §15 最新一条版本记录；不默认 v1.0、不复制历史、不引旧版本）；共识不存在→标「无共识文档」并提示先建。
3. **自查**：验收可测试 ✓ / 规则绑定 ✓ / 依赖标注 ✓ / 单交付周期可覆盖 ✓
4. **产出确认汇报**：清单表 + 载体位置 + Gate B 就绪

**产出**：模块子需求清单（绑定共识版本+规则编号，ticket 已落载体），满足 Gate B（需求就绪）。

> **下游衔接**：子需求进入契约阶段（phper666-teamflow-story-to-contract）。默认 Design-first：契约可先为草案 → 所有产品需求按 `phper666-teamflow-tech-design` 产出 `docs/design/` Design Review 文档（复杂完整版建议开会；常规精简版；团队决定是否开会）→ 技术评审通过/文档 frozen → 契约+OpenAPI 冻结（FE/QA 复核）→ 开发；外部接口已固定可 Contract-first。开发前 Design 文档与契约均须 frozen。技术方案绑定共识版本 + 规则编号。

## 纪律

- **落载体才算完成**：每个阶段"讨论定稿"不是产出——**落载体（文档/清单/ticket）才是**；未落载体不得进入下一阶段（Gate A/B/C 的落地动作是强制检查点，不存在"讨论完就跳下一步"）
- 共识文档只维护当前有效结论；历史结论进变更记录，不累积删除线
- 任何业务结论变化 = 升版本 + 变更摘要（这是 phper666-teamflow-change-propagation 的输入）
- 问题生命周期分层：共识前输入审查用 `R-xxx`（`inputs/<slug>-review.md`）；共识草稿未定项登记 §11 `U-xxx`；**正式 Q-item（`Q-xxx`）只能在共识基线发布后由 `consensus-scan` 或 PM 反向提问创建，并绑定当前共识版本**；Q-item 闭环后回写共识/§11 `U`，避免 R/U/Q 重复。
- 文档结构以模板为准；确实不需要的章节写"本模块不涉及"，不删除章节（保结构稳定）
