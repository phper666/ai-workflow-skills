# 团队 AI 研发工作流 — Skill 规格文档

> 配套：`ai-team-workflow.html`（流程可视化）· `ai-workflow-scenarios.html` / `ai-workflow-scenarios.svg`（全部支持场景流程图）· `团队AI研发工作流-落地启动文档.md`（落地手册）
> 定位：把 15 环节流程沉淀为 10 个 teamflow skill（workflow-setup 接入 + 7 个核心流程 + project-overview + bugfix）+ 5 个 git 工具 skill（commit/worktree/rollback/pr/resolve-conflicts）= 15 skill + UI 规范 + 验证基线，分角色使用，可插拔接入任意项目。
> 设计原则：每角色最多碰 2 个 teamflow skill，git 五件套全员按需；触发用自然语言短句；写权分区无冲突；覆盖全部 15 环节。

---

## 0. 总览

| # | Skill | 角色 | 步骤 | 写权 | 触发短语 |
|:--|:------|:-----|:-----|:-----|:---------|
| 1 | `phper666-teamflow-workflow-setup` | 初始化者 | 接入 | 模板+AGENTS.md | "给这个项目接入研发工作流" |
| 2 | `phper666-teamflow-consensus-doc` | PM | 0, 1, 2, 5, 6-PM侧 | `docs/spec/` + `docs/spec/inputs/` + `docs/prd/` + `docs/prototype/` | "接入需求 / 接入 m1" / "先审查 PRD 和原型再建共识" / "建立这个模块的共识文档" / "评审前检查" / "拆解子需求" |
| 3 | `phper666-teamflow-consensus-scan` | BE·FE·QA·PM | 3, 4, 12-规则升级 | Q-items 载体 | "扫描共识文档" / "合并扫描报告" / "闭环待确认项" |
| 4 | `phper666-teamflow-story-to-contract` | BE（FE/QA 复核） | 6-BE侧, 7, 8, 9, 10, 12-文档侧 | `docs/api/` | "为 DH-12 生成契约" / "更新契约" / "交付就绪核验" / "上线验收" |
| 5 | `phper666-teamflow-change-propagation` | AI+责任人 | 11, 12-团队侧 | 影响清单 | "共识规则改了，传播一下" |
| 6 | `phper666-teamflow-tech-design` | 实现角色 | 8 后, 10-设计核验 | `docs/design/` | "出个技术方案" / "怎么实现" |
| 7 | `phper666-teamflow-implement-discipline` | 实现角色 | 实现环节（技术方案后/常规直达） | 实现记录 | "开始实现" |
| 8 | `phper666-teamflow-lesson-deposit` | 实现角色 | 10 后, 12 | `docs/lessons/` | "这个坑记一下" / "沉淀" |
| 9 | `phper666-git-commit` | 全员 | 提交时 | — | "commit" / "提交" / "写 commit message" |
| 10 | `phper666-git-worktree` | 全员 | 多需求并行 | — | "worktree" / "多需求并行" / "切换需求" |
| 11 | `phper666-git-rollback` | 全员 | 回滚/撤销时 | — | "回滚" / "撤销" / "撤掉这个需求" |
| 12 | `phper666-git-pr` | 全员 | 合并需求到主分支 | — | "提 PR" / "合并需求" / "合并代码到主分支" |
| 13 | `phper666-teamflow-project-overview` | 全体 | 项目现状/进度定位 | — | "分析项目" / "项目做到哪" |
| 14 | `phper666-teamflow-bugfix` | BE·FE·QA | 发布环境（staging/预发等，按团队）BUG 修复（独立支线；含通用 hotfix 流程与项目定制） | fix/hotfix 分支/PR + 版本 tag | "修 staging bug" / "预发 bug" / "patch 发版" / "hotfix 发版" |
| 15 | `phper666-git-resolve-conflicts` | 全员 | merge/rebase/cherry-pick/revert 冲突解决 | — | "解决冲突" / "rebase 冲突" / "merge 冲突" |

**配套资产**：`docs/ui/UI规范.md`（项目级视觉规范）+ `evals/`（验证基线）——见 §12、§13。

**覆盖矩阵**（15 环节全部有家，无孤儿）：

```
前置0 需求探索 ─1 建共识 ─2 发基线 ─3 扫描 ─4 PM闭环 ─5 评审 ─6 拆解
   [6 复杂必产]   [2]      [2]      [3]      [3]      [2]     [2+4]
7 契约 ─8 复核 ─9 澄清 ─⛔ 实现前置Gate ─★ 技术方案 ─● 实现纪律 ─10 交付就绪核验/上线验收 ─11 传播 ─12 沉淀
  [4]   [4]→[6]   [4]    [判级+基线     [6 方案冻结     [7 分级     [合并前就绪 → PR/QA/上线验收] [5]     [8+4+3+5]
                         三问+复杂       draft→frozen]  执行]       ①设计②契约③PRD④UI⑤QA就绪
                         出方案冻结]
```

**协作方式**：skill 间通过文档路径 + 模板传递上下文；`phper666-teamflow-change-propagation` 编排"重跑"其他 skill 的既有 phase，**不复制逻辑**。

---

## 1. `phper666-teamflow-workflow-setup` — 接入胶水（最薄）

**定位**：把一个新项目或已有项目接入本流程，一次性完成。跑完即"可开工"。

**触发短语**：`给这个项目接入研发工作流` / `接入 workflow`

**Phases**（当前 `workflow-setup/SKILL.md`；确定性部分由 `core/skills/phper666-teamflow-workflow-setup/scripts/setup.py` 与 `template_sync.py` 辅助）：
1. **全局就位（Phase 0.5）**：检查 canonical `~/.agents/AGENTS.md` 的 `team-workflow` 模板段（缺失/版本落后先询问再加载；平台适配层按 adapter 可选同步）
2. **布局模式与多仓检查（Phase 0.8）**：判定 A 独立文档仓 / B 文档放 BE 仓 / C 单项目仓；多业务共享文档仓用 `workflow.config.json`（`businesses`/`docs_root`）与 `--scope`；远程代码仓 URL 仅用户确认后 `layout_setup.py --confirm-clone` clone，本机路径写入 docs 仓 `.workflow/local-repos.json`（git-ignored，共享文件只写 remote URL；解析用 `layout_setup.py where`）；文档仓必须本地 checkout
3. **环境检测（Phase 1）**：识别可用 PM 载体（Jira / TAPD / 飞书任务 / GitHub Issues / Linear / OpenProject，或 `local-file`）→ 决定 Q-items 适配器；确认本地文档仓库
4. **可选工具检查配置（Phase 1.5）**：可跳过；按用户选择默认/自定义/不配置写 `docs/spec/tools.json`（选推荐默认时自动检测并安装缺失默认工具最新版，已有工具不升级；不阻断）
5. **目录与模板（Phase 2）**：`setup.py plan/apply --confirm/verify` 幂等建目录、seed `docs/quality/` 质量基线并写 provenance、缺失时写 `AGENTS.md` 接入标记；其余模板生成时按需读 skill references，**不复制到项目**；无 provenance 副本按 unmanaged 报告并跳过，不覆盖、不迁移
6. **规则索引与载体（Phase 3–4.5）**：建 `docs/spec/规则索引.md`（`CON-R-{需求标识}-{序号}` 起，存量 `CON-R001` 兼容）；初始化 Q-items 载体地址（`docs/spec/团队配置.md`）并按 `adapters/carrier/setup.md` 做状态就绪检查/status_map
7. **角色账号与模式配置（Phase 5–5.7）**：登记角色→账号映射（`roles`）；在 `docs/spec/团队配置.md` 写三张两级表（合并模式 full/semi/manual、评审机制 self-check/review/review-auto/gate、worktree 模式 auto/always/manual）；切模式只改配置
8. **代码仓开发规范与导航（Phase 0.9 / Phase 6 / Phase 7）**：Phase 0.9 用 `layout_setup.py apply` 或 `template_sync.py seed` 把 BE/FE 开发规范落到各自代码仓 `docs/development/` 并在仓根 `AGENTS.md` 链接（拆分仓写 `team-workflow-docs-pointer` 文档仓指针；不复制进共享 docs 仓）；Phase 6 写项目 `AGENTS.md` 的 `team-workflow` 接入短段（模板全文留全局）；`--existing` / 已有存量文档走 Phase 7 增量接入，不重写存量

**产物**：目录结构 + 质量基线 seed + 规则索引 + Q-items 配置 + 团队配置角色/模式 + AGENTS.md 导航 +（BE/FE 代码仓）开发规范；模板源只留 skill references/core templates。

---

## 2. `phper666-teamflow-consensus-doc` — 共识生命周期（PM 侧上游）

**定位**：PM 对需求输入接入 + 共识文档的完整上游生命周期：输入接入/澄清 → 建立 → 发布 → 评审 → 拆解。一个模块一个文档，四件事串成线。

**触发短语**：`接入需求` / `接入 m1` / `接入 PRD 和原型` / `先审查 PRD 和原型再建共识` / `只有想法帮我出 PRD 和原型` / `建立 <模块> 的共识文档` / `发布共识基线` / `评审前检查` / `拆解 <模块> 子需求`；`项目接入` 归 `workflow-setup`，`出技术方案` 归 `tech-design`。

**输入接入（Phase 0，Intake）**：
- 模式 A 外部 PRD+原型直接接入（默认不重做 PRD/原型）；模式 B 可选先审查输出 `R-xxx`（不存旧快照）；模式 C 只有一侧补缺；模式 D 只有模糊想法走内部需求澄清；模式 E 多需求按 slug 拆分。
- 产品/PM 确认后保存唯一当前 accepted 基线：`inputs/<slug>.json` + `docs/prd/<首次日期>-<slug>-prd.md` + UI 类 `docs/prototype/<首次日期>-<slug>-prototype/`；后续接受更新覆盖同一路径，禁止 `snapshots/` 历史快照目录；PRD/原型冲突、不可读或未确认不落基线。
- 触发支持自然语言语义 + 固定口令兜底（同一 SOP）；入口不清只问一句，不默认切审查模式。
- 阶段边界：审查问题 `R-xxx`（`inputs/<slug>-review.md`）→ 共识草稿 §11 `U-xxx` → 共识基线发布后 `consensus-scan`/PM 反向提问创建正式 `Q-xxx` 并绑定当前共识版本；已关闭 R/U 不重复建 Q。
- 校验：`validate-intake.sh` + `intake-index.py` 生成/校验 `docs/spec/输入索引.md`；所有需求必须有 `inputs/<slug>.json`（不兼容无元数据旧路径）。

**Phases**：
1. **建文档**：从 accepted 基线（`inputs/<slug>.json` + PRD/原型）按 15 节模板采集业务事实（流程/状态机/权限/字段/规则/枚举/第三方/未决项/页面/后端任务/端差异）；关键规则建编号+事实来源；显式记录未决项（§11 `U-xxx`）、适用范围、不做事项
2. **需求标识 + 命名规范**：共识文档命名 `共识-{模块}-{需求标识}.md`（如 `共识-桌面壳-m1.md`）。**需求标识** = 复杂需求用 PRD slug（PRD 文件名 slug，如 `2026-08-14-m1-prd.md` → `m1`），常规需求用需求 slug（手给短标识如 `login`）；无 PRD 的常规需求 → 建共识时手给需求 slug，检测 `docs/` 已用 slug 避免重复（有 → 改 `login2`）；intake 自动推导并检查跨 inputs/共识/契约冲突。同模块不同需求文档名不冲突，各需求独立隔离
3. **规则编号**：关键业务规则稳定编号 `CON-R-{需求标识}-{序号}` 起（如 `CON-R-m1-001`——**各需求独立编号域，不撞号**）；查 `docs/spec/规则索引.md` 现有编号避免冲突；存量 `CON-R001` 历史编号不重排（新规则用新格式）
4. **发布基线**：升版本号+更新时间；绑定 accepted 输入基线（`inputs/<slug>.json`）、原型、Jira Epic/父需求、来源链接；生成扫描通知（范围+截止时间）
5. **评审就绪（Gate A checklist 模式）**：会前验证——结构完整无自相矛盾、关键规则可唯一引用、输入基线与 R/U/Q 阶段映射一致、P0 待确认项清零、版本可追踪；会后把评审结论回写正文+输出结构化变更摘要
6. **拆解（PM 侧）**：按模块拆子需求，每个子需求绑定共识版本+规则编号+验收标准+不做事项；标注依赖；**只建 PM 侧子需求**，各角色子任务由各角色自己的 skill 建

**UI 规范联动**：UI 类需求 accepted 原型基线 → 提取/更新项目级 UI 规范（`docs/ui/UI规范.md`，模板见 `core/templates/UI规范模板.md`），写入版本记录（绑定共识版本）；前端实现、交付核验对照 UI 规范与 accepted 原型 —— 供变更传播定位受影响前端实现（见 §12）。

**Phase 2 可选只读增强（不阻断主线）**：
- `scripts/intake-source.py`：Figma REST 只读拉取 + 通用 command adapter（飞书/墨刀/其他平台）只写 staging，不写回、不打印 token；`status`/`refresh` 只检测来源/候选相对 accepted 基线的变化，不覆盖基线，给出 `review_and_accept` 或 `change_propagation`；可选 `source_fingerprint` 写入输入元数据。
- `scripts/ui-spec-extract.py propose`：从原型目录 CSS/HTML/design-tokens 生成 UI 规范建议草稿；拒绝直接覆盖 `docs/ui/UI规范.md`，必须人工评审确认后更新。
- 适配器契约与边界见 `adapters/source/README.md`、`figma.md`、`command.md`；无 token/无 adapter 时回退产品导出物/截图。

**模板源**：`core/skills/phper666-teamflow-consensus-doc/references/模板-共识文档.md`（15 节）+ `references/需求输入接入.md` + `input-metadata-template.json` / `input-review-template.md` / `prototype-readme-template.md` + `core/skills/phper666-teamflow-change-propagation/references/模板-变更摘要.md`（按需读，不复制到项目）

**门禁**：Gate A 就绪 checklist（会前/会后两段）。

---

## 3. `phper666-teamflow-consensus-scan` — 扫描与待确认闭环（团队）

**定位**：步骤 3-4 的执行器：三角色扫描 → 去重聚类 → 待确认项创建 → 闭环回写校验；兼步骤 12 的"重复问题升级为扫描规则"。

**触发短语**：`扫描共识文档`（默认 fast 单人三角色） / `扫描共识文档 --role=BE|FE|QA` / `合并扫描报告` / `闭环待确认项` / `复盘扫描规则`

**Prompt Pack v1**（`references/prompts/`）：
- `wrapper.md`：公共硬规则 / 证据 / 严重度 / 输出格式；`role-be/fe/qa.md`：三视角必查维度与非目标
- `merge.md`：语义去重、交叉引用、保留分歧、不新增发现；`adjudicate.md`：独立证据复核 / 重定级 / 需人工分诊清单
- 扫描前加载规则：项目 `docs/spec/扫描规则.md`（如存在）+ 共享 `references/扫描规则库.md`，报告输出 `RULES-xxx` 命中
- Phase 4–6 的 Q-item 操作步骤见 `references/qitem-lifecycle.md`，只在进入创建/更新/闭环/复盘时按需加载（扫描阶段不读）

**Phases**：
1. **扫描（模式双支持）**：
   - 默认（fast）：单人跑三角色（agent 依次切换 BE/FE/QA，每视角加载 wrapper + 对应 role prompt）
   - `--role=X`：单角色跑；deep（复杂/安全敏感/跨模块）：BE/FE/QA 独立 session（可不同模型）+ 独立 adjudicator
   - 必查维度以当前角色 `role-{be,fe,qa}.md` 为准（问题分类语义沿用 story-to-contract Phase 4）；问题格式 `[BLOCKER][Q-012][Hull][m1][后端/产品] <问题>`
   - 强制输出覆盖清单（covered / N/A / not_covered + 原因）+ 发现表（证据 / 受影响规则字段 / 影响 / 待确认角色 / 建议动作 / 建议测试场景 / 置信度）；无证据不得标 BLOCKER
2. **去重聚类**：按 `merge.md` 语义合并（保留来源 id / 交叉引用 / 分歧，不擅自改定级、不新增发现）；按编号去重；已由共识/决策/代码回答的自动关闭；绑定共识版本 + 章节 + 规则编号；未标优先级按 P0 保守处理，人工分诊可降级并记录理由
3. **merge 收口 / adjudicate**：合并各视角报告并输出视角覆盖确认；独立裁决（复杂/安全敏感/跨模块必跑；fast 至少对 BLOCKER/P0 候选跑）：复核证据、独立重定级、输出需人工分诊清单（P0 候选/安全敏感/资金权限数据/跨模块争议/视角分歧）、保留异议；不新增发现
4. **待确认项创建/更新**：写入 Q-items 载体（适配器层见 §6；Phase 4 按需加载 `qitem-lifecycle.md`）；不重复创建同一编号问题
5. **闭环校验**：PM 回答后三连（已回答 / 已回写共识文档 / 发起人复核）；回写位置为强制字段
6. **复盘升级**：步骤 12 侧——重复出现的问题升级为扫描规则

**规则两级结构**：扫描规则库分"项目规则 + 共享规则"两级——
- 项目规则：本项目反复出现的问题升级而来，存项目内
- 共享规则：跨项目验证有效的经验升级而来，存 **skill 分发仓库**（规则跟随 skill 分发渠道，团队安装/更新 skill 即同步，不依赖任何成员的本机配置）→ 所有项目扫描自动加载
- 经验漏斗：`docs/lessons/` 随手记（被动）→ 第二次出现验证可复用 → 升级共享扫描规则（主动检查，所有项目生效）
- 载体边界：团队经验库 = 团队 git 仓库 `lessons/` 或团队 wiki（全员可达）；agentmemory 仅作个人本地记忆（跨项目回忆个人经历），不作为团队载体

**产物**：扫描报告（覆盖清单 / 发现表 / 待确认问题 / 规则命中）+ 合并问题集 + adjudicate 最终集 / 人工分诊清单 + Q-items 记录（状态可追踪）。

**评测**：`evals/scan-prompt-pack/`（6 个种子缺陷 fixture + 真实案例 `dsh-hull-desktop` 备份共识 v1.0 回归与 3 轮复测报告）；校验 `scripts/validate-scan-prompt-pack.py`、汇总 `scripts/summarize-scan-reports.py`。

---

## 4. `phper666-teamflow-story-to-contract` — 契约枢纽（BE 侧，已存在）

**定位**：已实现的契约生命周期执行器，本方案**保留 + 微调**。核心能力（生成/复核/澄清/幂等更新/子任务创建）不动。

**微调清单**（原缺口，已落地；保留作能力对照）：
| 补什么 | 对应步骤 | 做法 |
|:-------|:---------|:-----|
| FE/QA 复核 checklist | 8 | references 增加 `review-feqa.md`：FE 联调可用性视角（字段覆盖/错误处理/示例自洽）+ QA 测试矩阵视角（边界/异常/权限/兼容）；补"复核通过才冻结"状态 |
| 协调事项机制 | 9 | 模板加"协调事项"表（跨模块问题/责任人/截止时间）；升级 PM 的触发条件明确化 |
| 完成记录章节 | 12 | 模板加"完成记录"（交付/验证/构建/发布/测试结果，要有证据） |
| 决策与踩坑章节 | 12 | 模板加"决策与踩坑"（可复用决策/反例/工程经验；纪律：沉淀不污染当前规格） |
| 交付就绪核验/上线验收模式 | 10 | 阶段一（合并前）：对照契约/设计/PRD/UI + QA 矩阵就绪，ticket 保持 Verify；合并后阶段二：QA 执行用例、回写完成记录/QA 矩阵，上线验收通过且人工确认后 ticket Verify→Done |

**契约防漂移**（双文件单一事实源）：
- **单一事实源**：字段级结构（Schema/参数/响应字段）与示例值的唯一权威为 OpenAPI yaml；md 只写业务语义（错误语义/状态转换/幂等/审计/测试要点）+ 导航摘要表
- **状态三态锁定**：契约状态仅 草案/待评审/已冻结，禁止自创状态词；部分实施受阻走开放问题表（阻塞接口/字段列 + Q-xxx 行级标记）
- **CONS-02 Blocker**（review-rubric）：md 接口清单行与 OpenAPI paths 集合双向相等（(方法, 完整路径含前缀) 精确匹配），不一致 = 打回
- **同生同步**：双文件同一次执行内更新，禁止只改其一

**不改**：适配器层、幂等收敛语义、P0 门禁、TBD 纪律。（review-rubric 仅新增 CONS-02，见上。）

---

## 5. `phper666-teamflow-change-propagation` — 变更传播（AI + 责任人）

**定位**：步骤 11 的执行器 + 步骤 12 团队侧。上游共识变化 → 影响显性化 → 下游收敛 → 复核闭环。

**触发短语**：`共识规则改了，传播一下` / `<R0xx> 变更了` / `影响清单`

**Phases**：
1. **变更摘要**：识别规则编号、旧结论、新结论、生效时间（模板源 `core/skills/phper666-teamflow-change-propagation/references/模板-变更摘要.md`，按需读不复制；详情写 `docs/spec/变更摘要-<模块>.md`，L1 索引只加一行）
2. **影响定位**：沿规则编号用 `core/skills/phper666-teamflow-change-propagation/scripts/ref_scan.py` 扫描 `docs/` 引用（API/QA/设计/记录/共识/子需求；可 `--write-impact` 生成影响清单骨架），再补外部载体引用——子需求、契约（`docs/api/`）、测试场景；引用缺失时退化为全量通知+人工确认（不建图谱系统）
3. **重跑编排**（不复制逻辑）：
   - 受影响契约 → 按 phper666-teamflow-story-to-contract 幂等更新语义重跑收敛
   - 受影响子需求/测试 → 按 phper666-teamflow-consensus-scan 定位待确认/测试影响
4. **影响清单 + 待复核标记**：产出影响清单（产物/责任人/状态），责任人确认后解除待复核
5. **闭环确认**：**复核完成前不可宣称交付完成**；变更完成后更新 Jira 相关条目状态

**产物**：变更摘要 + 影响清单（责任到人、状态可查）。

---

## 6. Q-items 平台适配层

复用 `phper666-teamflow-story-to-contract` 的适配器模式（接口定义 `adapters/carrier/interface.md`：parseUrl / readItem / createItem / addComment / getCurrentUser / listItems）。

| 平台 | 载体 | adapter / 状态 |
|:-----|:-----|:-----|
| Jira | q-item 子任务（字段：共识版本/章节/规则编号/优先级） | `adapters/carrier/jira.md`（已提供） |
| 飞书任务 | Q-items 清单/任务（字段+回写位置必填） | `adapters/carrier/feishu-task.md`（已提供） |
| TAPD | q-item 子需求 | `adapters/carrier/tapd.md`（已提供） |
| GitHub Issues | issue / checklist | `adapters/carrier/github.md`（已提供） |
| Linear | sub-issue | `adapters/carrier/linear.md`（已提供） |
| OpenProject | work package | `adapters/carrier/openproject.md`（已提供） |
| local-file | `docs/spec/q-items/` | `qitem_local.py`（本地文件兜底） |

skill 主体只调抽象操作，平台差异锁在适配器内；载体 setup/状态就绪检查见 `adapters/carrier/setup.md`。

---

## 7. 接入路径

**新项目**：`phper666-teamflow-workflow-setup` 一步完成 → 从第一个共识文档开始走 15 环节。
**已有项目**：`phper666-teamflow-workflow-setup --existing` → 存量不重写、标注未纳入 → 新需求开始走 → 规则编号逐步登记。

---

## 8. 实施顺序（依赖关系）

1. **`phper666-teamflow-workflow-setup`**（地基：模板+规则编号+载体配置，其余 skill 都依赖其产物）
2. **`phper666-teamflow-consensus-scan` + `phper666-teamflow-consensus-doc`**（上游：阶段 1 试点要跑通 Gate A，两 skill 配套）
3. **`phper666-teamflow-story-to-contract` 微调**（补齐 5 项缺口；枢纽已可用，微调量小）
4. **`phper666-teamflow-change-propagation`**（依赖 2/3/4 的引用锚点建立后才有意义，放最后）
5. **`phper666-teamflow-tech-design` + `phper666-teamflow-lesson-deposit`**（新增环节，随首个复杂需求落地时启用）

---

## 9. `phper666-teamflow-tech-design` — Design Review 技术方案（全量产出 · 深度分级）

**定位**：PRD/共识后、实现前，把共识（what）和接口/数据设计之间的 how 落成一份可评审、可追溯、可对照、可传播的 Design Review 文档。默认 **Design-first**：技术评审通过/文档 frozen 后再收敛冻结契约（Contract-first 可选：外部接口固定时契约先冻结再产出实现设计）；开发前 Design Review 文档与契约均须 frozen。**角色中立，不绑定任何平台特定角色。**

**产出规则**：所有产品需求（含小需求/单模块/复用现有模式）都必须产出 `docs/design/<id>-<module>-{prd_slug}-design.md` 一份 Design Review 文档；不按需求大小跳过。
- 复杂/高风险（状态机、安全/资金/数据、多模块、greenfield、外部系统集成）→ 完整版 + 建议召开 design review 会议（团队决定是否开会）
- 常规/小需求 → 精简版（1 页左右，模板字段保留，不适用写“不适用”）+ 不强制开会（团队可决定文档走查/会议）
- 发布/预发环境 Bug 修复（规则/契约正确、代码偏差）→ 走 `phper666-teamflow-bugfix`，不强制四件套；非发布环境纯 Bug 修复/不改业务语义的技术重构 → 走独立轻量流程；若改变规则/契约/DB schema 则回补变更传播/契约+Design frozen

**模板**：`references/design-review-template.md`（评审信息 / 背景与目标 / 现状与问题 / 方案设计（总体方案与流程图、数据库表字段设计、API 接口与数据结构、关键流程与边界、依赖服务与上下游、权限安全兼容、回滚方案、工程约束与基线） / 备选方案与取舍 / 测试与验收重点 / 风险与未决问题 / 评审问题与行动项 / 会议记录 / 变更记录）。只产出一份文档，不再另写第二份技术方案。开发先写文档 draft，团队基于文档开会，评审结论/问题写回同一文档后 frozen。

**方案状态机**：`draft` → `frozen`（评审通过或团队决定不开会 + 自检通过）。评审通过/不开会决定须在文档「评审信息 / 会议记录」留痕；**未 frozen 不得进实现**。会上问题写入评审问题表（DR-xxx），有 blocker 未关闭保持 draft；按问题类型同步更新共识/契约/QA/Design 并跑一致性校验；实现中偏离 → 显式更新方案 + 记录理由。

**与交付核验的关系**：phper666-teamflow-story-to-contract 交付就绪核验（合并前）①设计核验对照本 Design Review 文档；所有产品需求均有方案文档，设计核验不再因“无方案”跳过。

---

## 10. `phper666-teamflow-implement-discipline` — 实现纪律（分级）

**定位**：契约/技术方案就绪后的实现环节。**流程不因缺少工具配置而停步；工具在就检查并留证据，不在就如实记录“未检查/风险”后继续。**

**分级执行**：
- 复杂：TDD 核心路径/测试 →（已配置则运行）lint/typecheck/code_review/security_scan →（可选）单轴代码质量审查（引用 CQ/CR/L/工具规则；最多 2 轮；不做 Spec 审查）→ 交付就绪核验
- 常规：必要测试 +（若已配置）lint 等结果记录 + 工程基线三问复核
- 安全敏感：若配置 security_scan 必须运行并记录/处置 findings（不得静默忽略）；未配置记录“安全未本地验证风险”，不阻断流程（客户 CI 可强制）

**可选工具检查（能力合约）**：`docs/spec/tools.json` 可不存在、可只配部分能力（模板 `core/templates/tools.json`；合约 `references/tool-capabilities.md`；provider/安装提示 `references/tool-providers.md`）。已配置能力用 `core/skills/phper666-teamflow-implement-discipline/scripts/toolchain`（node/bun/python3 任一分发器）best-effort 运行并记证据/摘要；未配置/未安装/无 runtime/exit 2/3 → 如实记录 `未配置/未运行/错误` 与风险，**不阻断流程、不伪造 pass**；默认缺失工具自动安装在 `workflow-setup` Phase 1.5 选择推荐默认时触发（已有工具不升级、不 sudo）；客户想硬门禁可自行在 CI/提交后钩子使用退出码，本流程不接 CI（外部 CI 仅备注）。`security_scan` 若写入配置则发现问题不得静默忽略（修复或记录处置/责任人）；完全未配置只记风险；不需要某项能力直接不配置。Phase 1.5 选择推荐默认时自动检测并安装缺失默认工具最新版（不自动升级已有、不 sudo）。

**质量知识库**：实现前按需读 `docs/quality/代码质量标准.md`（CQ-Sxxx）/ `docs/quality/代码审查清单.md`（CR-xxx）+ 用 `lessons_tool.py find` 按模块+标签/keywords/代码锚点读 0–3 条 `docs/lessons/`（需求标识只做来源追溯）；finding 必须引用 CQ/CR/L/工具规则；重复/高风险经验升级为 CQ/CR/工具规则/测试（`promoted_to`）。

**测试分层**：单测必选（核心路径）；集成测试跨模块/外部依赖时必选；e2e 可选。QA 验收用例矩阵 `docs/qa/<id>-<slug>-test-cases.md` 由 QA 契约复核生成/冻结时定稿；交付就绪核验（合并前）只查矩阵就绪，PR 合并后上线验收阶段执行（PASS/FAIL/证据/缺陷回归/覆盖缺口）。

**留痕**：实现记录与核验记录合并写入 `docs/records/<子需求id>-record.md`，两节：
- **实现记录**：判级结论（复杂/常规/安全敏感 + 一句理由）+ 测试 + 工具检查状态/证据（未配置/错误原因）+ 可选质量审查处置（finding 引用依据）
- **核验记录**：`### 交付就绪核验（合并前）`（设计/契约/PRD/UI/QA 矩阵就绪、偏差/残余风险）+ `### 上线验收（合并后）`（QA 执行摘要/准出、构建/发布证据、残余风险）

**纪律**：原生实现（不调外部编排体系）；不设多轮强制循环（质量审查最多 2 轮；同问题 2 次未决升级人工）；证据供交付就绪核验/上线验收核对（执行钩子）。

---

## 11. `phper666-teamflow-lesson-deposit` — 经验沉淀（自证）

**定位**：事后经验（踩坑/可复用模式），与事前决策（phper666-teamflow-tech-design）是两类产物。**决策让人拍板，沉淀让时间验证。**

**三硬标准**（全中才写）：可复用（换模块/项目还能用）· 非显而易见（读文档查不到）· 有代价（踩过坑）

**自证机制**（不绑人审）：引用计数（写时登记引用位置，复用 +1）→ 90 天无新引用 → archived（降级不删）。价值由复用证明，不由审批证明。

**读取与升级**：`implement-discipline` / `tech-design` / `story-to-contract` 在实现/方案/契约/QA/核验前用 `lessons_tool.py find` 按模块+标签/keywords/代码锚点检索（需求标识只做来源追溯，不全量）；finding/决策引用 lesson；重复 ≥2 次或高风险/高代价 → 升级为 `docs/quality` 的 `CQ-Sxxx` / `CR-xxx`、工具规则（`tools.json`）或测试，并回填 `promoted_to`；纯背景留在 lessons。

**产物**：`docs/lessons/<date>-<slug>-{prd_slug}-lesson.md`（YAML frontmatter 为唯一元数据源：稳定 ID/模块/受控 tags/keywords/anchors/applies_to/promoted_to + `docs/lessons/INDEX.md` 索引；`lessons_tool.py index/lint/refs`）

---

## 12. `phper666-git-commit` / `phper666-git-worktree` / `phper666-git-rollback` / `phper666-git-pr` / `phper666-git-resolve-conflicts` — git 工具五件套（全员）

**定位**：团队分支模型的落地工具，与需求标识机制强绑定。git 场景强制用对应 skill；本地有同类 skill（commitizen 等）时团队模式默认用本仓库的（用户显式指定别的除外）。角色中立。

### 12.1 `phper666-git-commit` — 提交规范（Conventional Commits + 拆分建议 + ticket 强关联）

> 接入 workflow 的项目：当前需求 ticket 映射写入 `docs/spec/inputs/<slug>.json` 的 `ticket` 字段（`canonical_ref/short_id/url`）；feature/fix/hotfix 分支每个 commit 与 PR 必须 `Refs: <url>`（local-file 用 canonical_ref），禁止产品 ticket `Closes/Fixes/Resolves`。`short_id` 只用于分支/文件名。校验器 `scripts/commit_ticket_check.py` + `scripts/install_ticket_hooks.py`（commit-msg/pre-commit hooks）与 CI 检查。

**触发短语**：`git commit` / `提交` / `写 commit message`

**Phases**：
1. **提交前检查**：`git status` + `git diff` 看清改动；**lint/test 前置**——提示跑项目 lint + 测试，不通过不提交（无 pre-commit hook 时口头提示；工具未配置按项目实际能力提示，不伪造通过）
2. **拆分建议（核心能力）**：diff 含多个独立逻辑（bug 修复 + 新功能 + 重构混在一个 diff）→ **必须建议拆分**成多个 commit，按逻辑分组（修复/功能/重构/文档各一 commit）、分批 stage（`git add <file>` 或 `git add -p`）、逐个提交——每 commit 一个逻辑，可独立回滚
3. **commit message 规范**：`<type>(<scope>): <summary>`——type 必选（feat/fix/refactor/perf/docs/test/chore/build/ci/style/revert）；scope 可选（模块/需求标识如 `m1`）；summary 祈使句 ≤50 字符；body 只写非显然的 why；footer 关联 issue/breaking change
4. **极简风格（可选）**：用户明确要简短时用 `fix: 修登录过期`，仍保持 type 前缀

**规范**：commit 在 `feature/<需求标识>` 分支上做，不直接 commit 到主分支共享文档之外的需求代码。

### 12.2 `phper666-git-worktree` — 多需求并行开发

**触发短语**：`worktree` / `多需求并行` / `切换需求` / `多分支同时开发`

**定位**：一个需求一个 worktree = `feature/<需求标识>` 分支，多需求并行各自独立工作区，互不干扰、不切分支。

**操作**：
1. **创建**：`git worktree add <path> feature/<需求标识>`（path 建议仓库同级 `../<repo>-<需求标识>`）；创建前确认分支名 + 需求标识与共识文档一致，不凭空造
2. **列出/删除**：`git worktree list`；`git worktree remove <path>`（删除前检查无未提交改动，有 → 先提交/暂存再删；目录删了分支/提交不丢）
3. **迁移现有目录（可选）**：`git worktree add --track -b feature/<需求标识> <path> origin/main`（先确认目录内改动已提交或备份）

**规范**：一个需求一个 worktree 不跨用；需求不做 → 分支/worktree 留着（下次继续，主分支干净）；需求完成合并后 → 清理 worktree + 分支（`git branch -d` + `git worktree prune`）；主分支（共享文档）改动 → 在主仓库 worktree 操作，不在需求 worktree 混改。

### 12.3 `phper666-git-rollback` — 安全回滚

**触发短语**：`回滚` / `撤销` / `撤掉这个需求` / `回退` / `误操作`

**定位**：回滚是高风险破坏不可逆操作。核心原则：**先看清，再备份，后动手；合并过的改动绝不 reset，只 revert。**

**操作顺序（固定三步）**：
1. **先列历史看清再动**：`git status` / `git log --oneline -10` / `git branch -a` / `git log --graph --oneline main feature/<需求标识>`——不看清不动手
2. **双重确认（执行前）**：复述「将执行什么、影响什么、是否可恢复」，得确认再执行
3. **自动备份（回滚前）**：`git branch backup/<原分支>-<时间戳>`（或未提交改动 `git stash`）

**安全模式（合并后撤需求，默认）**：合并到主分支的改动撤销 = 必须 `git revert <commit>`（新增反向 commit，保留完整历史、不重写、不破坏他人）；撤销后确认 `git log --oneline` 看到反向 commit。

**危险模式（`git reset --hard`，仅限本地未推送）**：仅限目标分支未推送远程或纯本地实验分支；**禁用**：已推送/他人已拉取的分支（reset 重写历史破坏他人，此场景必须 revert）；双重确认前置。

**规范**：回滚后确认结果不静默完成；回滚了已合并需求 → 需要时走 phper666-teamflow-change-propagation 更新变更摘要（回滚也是变更）。

### 12.4 `phper666-git-pr` — PR 合并流程（三模式）

**触发短语**：`提 PR` / `合并需求` / `合并代码到主分支` / `merge`

**定位**：feature 分支开发完要合主分支的落地工具，按团队配置合并模式自动走对应流程。**三模式区别只在「merge 按钮谁按」**；「检测合并」是 semi/manual 的通用能力（merge 非 AI 自做时 AI 无法自知结果），full 不需要（AI 自己合，结果自知）。

**合并模式两级配置**（`docs/spec/团队配置.md`）：
- 项目级默认：`项目 | 默认模式 | 说明`（不配默认 full）
- 需求级覆盖（可选）：`项目 | 需求标识 | 模式 | 说明`
- 查找顺序：**需求级覆盖 > 项目级默认 > 问用户**；切换 = 改团队配置一行，不改 skill 代码

**三模式流程**：
| 模式 | AI 自主度 | 流程 |
|:-----|:----------|:-----|
| full | 全自主 | AI 提 PR → 合并 gate（slug 冲突检测）→ AI 自己 merge → 清理分支 |
| semi | 半自主 | AI 提 PR → 等人工 approve → merge（AI 或人工按）→ AI 检测合并 |
| manual | 人工 | AI 提 PR → 人工全权 merge → AI 检测合并（继续对话时） |

**检测合并**（通用）：`gh pr view <编号> --json state,mergedAt`（state=merged = 已合并，最可靠）；兜底 `git branch --merged origin/main`（feature 在列表 = 已合并）。

**合并 gate**：合并前检测需求标识唯一性（新增文档名 vs 主分支已有 slug），冲突 → 自动改名（m1 → m1b）+ 同步改引用 → 再合并。

**规范**：合并目标 feature/<需求标识> → 主分支；合并后标记完成 + `git branch -d` 清理已合并分支；合并是变更 → 需要时走 change-propagation 更新变更摘要。

### 12.5 `phper666-git-resolve-conflicts` — merge/rebase 冲突解决

**触发短语**：`解决冲突` / `rebase 冲突` / `merge 冲突` / `冲突了`

**定位**：merge / rebase / cherry-pick / revert 进行中停住时的冲突解决流程；目标是完成操作且不丢失双方意图。

**流程**：
1. 识别当前操作（merge/rebase/cherry-pick/revert）、当前步骤和 unmerged 文件；
2. 读 `base`（`:1:`）/`ours`（`:2:`）/`theirs`（`:3:`）与 commit/PR/issue/test 意图；rebase 时 ours=新基线、theirs=正在重放的提交；
3. 机械冲突自动处理（import、列表、版本、lockfile/生成文件重生成）；语义冲突保留双方意图，不兼容按合并目标取舍并记录；高风险歧义询问用户；
4. 清理冲突标记并运行项目检查（typecheck → 受影响测试 → format/lint）；
5. 按操作类型完成 `git commit` / `git rebase --continue` / `git cherry-pick --continue` / `git revert --continue`；不默认 `--abort`。

---

### 12.6 `phper666-teamflow-project-overview` — 项目概览

**触发短语**：`分析项目` / `项目概览` / `项目做到哪` / `看到哪里了`

**定位**：先概览后详情，读索引/摘要/状态类小文件定位项目当前进度，不全量扫文档导致上下文爆炸；适合新人/新 AI 接手或回到旧项目。

**产物**：项目当前状态摘要 + 关键文档/需求定位 + 下一步建议（只读，不改文档）。

### 12.7 `phper666-teamflow-bugfix` — 发布环境 BUG 修复（独立支线）

**触发短语**：`修 staging bug` / `预发 bug` / `staging 验证失败` / `bugfix` / `patch.x` / `patch 发版` / `hotfix 发版`

**定位**：产品/QA 在任一发布验证环境（test/uat/preprod/staging 等，团队自定义、不限环境数量；不绑固定两环境）发现实现 bug 时的独立轻量流程，不强制共识/契约/Design 四件套；若发现规则/契约错误则回 Q-item/变更传播更新四件套后再修。

**流程**：
1. 从目标环境对应发布基线（优先 tag，无 tag 用部署 commit/构建号）拉 `fix/<ticket-key>` 分支；复现并记录证据；
2. 失败测试/TDD 修复 + 回归；提交 PR 走 CI 自动 review + 人工 review；
3. `core/skills/phper666-teamflow-bugfix/scripts/patch_version.py next --base <目标环境发布版本号/tag> [--style dash|plus|hotfix]` 计算下一个 `patch.x` / `hotfix.X`（`--base` 只接受版本格式如 `v1.2.3`；`--create-tag --confirm [--signed]` 才创建本地/签名 tag；**不 push、不部署**）；
4. 人工发版到目标环境 → 产品/QA 验证通过后人工关单；按团队发布流程晋级后续环境/生产；不自动关单/改父状态/猜负责人。
5. **通用 hotfix / 项目定制**：按 `references/hotfix-flow.md`：一 ticket 一 hotfix，从环境基线/上一 hotfix 分支/tag 拉 `hotfix/<base_tag>-hotfix.<X>` → 改版本文件/修复/回归 → AI 可在显式确认后创建/推送签名 tag → 人工构建/发布/验证 → 合回开发主干；项目差异可用 `docs/spec/flows/bugfix.md`（`workflow-setup` 自动 seed）覆盖通用默认。
6. 产物：修复记录可写 `docs/records/<ticket>-bugfix-record.md`；可复用经验按 lesson-deposit 沉淀。

## 13. UI 规范（`docs/ui/UI规范.md`）

**定位**：项目级视觉规范，跨需求共享。复杂 UI 原型后提取/更新，前端实现必读做视觉基准，交付就绪核验/上线验收对照。

**模板**：`core/templates/UI规范模板.md`（复制到项目 `docs/ui/UI规范.md` 后按项目填写）——视觉主题 / 配色 / 字体 / 组件样式 / 布局 / Do & Don'ts，含版本记录（版本/日期/变更/来源需求）。

**五处联动**（贯穿全流程）：
| 环节 | Skill | 联动 |
|:-----|:------|:-----|
| 提取/更新 | `phper666-teamflow-consensus-doc` | UI 类需求原型后 → 提取/更新 `docs/ui/UI规范.md`，写版本记录（绑定共识版本）；可选 `scripts/ui-spec-extract.py propose`（含截图 OCR/精确像素取色/组件候选）仅出建议草稿，不直接覆盖规范，需人工确认 |
| 确认/更新 | `phper666-teamflow-tech-design` | UI 类需求 → 确认/更新 UI 规范（从原型提取），前端实现时读它做视觉基准 |
| 前端实现 | `phper666-teamflow-implement-discipline` | UI 类需求前端实现前 → **必读** UI 规范，视觉实现以规范为基准；规范缺失 → 提示先建/更新，不静默自造视觉 |
| 交付就绪核验/上线验收 | `phper666-teamflow-story-to-contract` | ④ UI 视觉核验对照 UI 规范与 accepted 原型基线；有 accepted 原型时不得静默跳过；规范缺失先补规范或显式记录阻断/已接受风险；非 UI 才可留痕跳过 |
| 变更传播 | `phper666-teamflow-change-propagation` | UI 规范变更 → 沿引用定位受影响前端实现（绑定该版本的契约/子需求/UI 类需求）→ 提示同步更新视觉 |

---

## 14. 验证基线（`evals/`）

**定位**：验证关键 skill 的**触发准确性**与**产出符合预期**。静态检查（grep/diff）只验证「文档写对」，eval 跑真实 prompt 看 AI 是否正确触发 + 产出符合预期。

**什么时候跑（低频）**：大改动/发布 → 全量跑；高价值 skill 改动 → 跑对应 skill 用例；日常小改（文案/格式）→ 静态检查即可。

**怎么跑**：每个用例（`evals.json`）——把 prompt 给子 agent（不带目标 skill 上下文）→ 看触发哪个 skill + 产出什么 → 对照 expected/assertions 判定（`should_trigger` / `should_not_trigger`）→ 记录到对应评测目录（`evals/README.md` 有总览；如 `evals/workflow-behavior/RESULTS.md`、`evals/scan-prompt-pack/real-case/REPORT.md`）。

**当前覆盖**：触发 eval 41 条覆盖全部 15 个 skill（should_trigger 25 + should_not_trigger 16；`evals/evals.json`，2026-12-28 新增 `git-resolve-conflicts-001/002` 单跑 live 2/2 PASS（`evals/trigger-eval/results/opencode-git-resolve-conflicts.json`）；2026-12-25 39 条基线有效 39/39：全量 38/39 + `consensus-intake-005` 修正负向提示后单条重跑 PASS）+ `workflow-behavior/` 37 个场景定义（**2026-12-29 全量基线 37/37 PASS、327/327 断言**，`evals/workflow-behavior/results/baseline-20261229.json`，模型 `opencode-go-api-key-56/deepseek-v4.1-flash`，3 workers；含新增 2 条 intake 场景 + 5 条真实 DOCX/PDF/PPTX/截图/模式 A-E 场景 + 扫描 PDF OCR/refresh adapter + 模式 C 只有原型场景 + workflow-setup ask/missing-repo + git-resolve-conflicts；覆盖 git commit/pr/rollback/worktree/resolve-conflicts、consensus-doc/scan、project-overview、bugfix、change-propagation、implement 无工具/有工具/lessons、story clarify/ticket/delivery/复核/契约、workflow-setup initial/tools/rerun/Phase 0.9/ask/missing-repo、tech-design 复杂/常规；历史 2026-12-25 基线 33/33 保留 `baseline-20261225.json`）+ `qitem-accuracy` / `qitem-evidence-light` Q-item 证据/准确率 A/B + `scan-prompt-pack/` consensus-scan Prompt Pack v1（合成 fixture + 真实案例回归/复测，静态校验 37/37、报告全链 49/49）。

---

*规格版本：v1.14 · 日期：2026-12-29 · 新增 `phper666-git-resolve-conflicts`（15 skill / git 五件套）、模板 v36、同场景 live eval（触发 2/2、行为 7/7）、文档与统计同步*
*历史：v1.13（2026-12-25）：同步扫描 PDF OCR 兜底、`.doc` 真实 fixture/CI 可选 provider job、command adapter 示例/fingerprint 记录/旧项目回填/低保真 HTML 草稿与真实 A-E 复跑（31/31、280 断言）（14 skill 计数不变）*
*历史：v1.12（2026-12-25）：同步 Phase 3 内置转换（含 `.doc` 跨平台 LibreOffice/antiword/catdoc/textutil、PDF markitdown fallback）、截图 OCR/取色/组件边界（不承诺截图转 HTML）与真实 A-E 复跑（31/31、280 断言）（14 skill 计数不变）*
*历史：v1.11（2026-12-25）：同步 Phase 3 内置 PDF/Word/PPT/图片转换（`scripts/intake-convert.py`）、截图 OCR/精确取色/组件识别（`scripts/ui-vision-extract.py`）、真实文档/截图/模式 A-E 端到端 eval（31/31、280 断言）（14 skill 计数不变）*
*历史：v1.10（2026-12-25）：同步 Phase 2 可选只读来源适配器（`scripts/intake-source.py`、`adapters/source/`）、链接刷新/差异检测、UI 规范提取辅助（`scripts/ui-spec-extract.py propose`）与 eval 结果（14 skill 计数不变）*
*历史：v1.9（2026-12-25）：同步需求输入接入（intake SOP、当前 accepted 基线、R/U/Q 阶段边界、输入校验/索引、AGENTS 全局模板 v29、39 触发用例 + 26 行为场景）（14 skill 计数不变）*
*历史：v1.8（2026-12-24）：同步 workflow-setup `setup.py`/`template_sync.py`（模板按需读不复制）、adopt 迁移、24 场景/225 断言行为基线、六类 PM 载体 + local-file 适配器（14 skill 计数不变）*
*历史：v1.7（2026-12-22）：同步方案 A 多业务文档仓、ticket_ai 工单拆解、workflow-index 索引、workflow-setup Phase 0.9 代码仓开发规范、phper666-teamflow-bugfix（14 skill 计数）*
*历史：v1.6（2026-12-17）：同步 consensus-scan Prompt Pack v1（覆盖清单/证据/merge/adjudicate/按需生命周期）与 `evals/scan-prompt-pack/` 真实案例评测 · 补 project-overview 后 13 skill 计数*
*历史：v1.5（2026-08-22）：新增 git PR 合并模式（phper666-git-pr：full/semi/manual 三模式 + 检测合并 + 合并 gate + 团队配置合并模式两级表）· git 三件套 → 四件套*
*历史：v1.4（2026-08-22）：新增 git 工具三件套（core/skills/phper666-git-commit/worktree/rollback）、UI 规范（docs/ui/UI规范.md）、验证基线（evals/）章节 · 需求标识机制同步最新（共识-{模块}-{需求标识}.md + CON-R-{需求标识} 编号域）*
*历史：v1.3（2026-08-16）：决策记录：4+1 边界确认 · 步骤 10 归入契约核验 · Q-items 多平台适配 · 扫描双模式（结果一致）· 新增 core/skills/phper666-teamflow-tech-design/phper666-teamflow-lesson-deposit/phper666-teamflow-implement-discipline 环节 · 交付核验三层（设计/契约/PRD）· 变更摘要升级（版本分组+取代链）· 15 环节流程（需求探索前置 + 实现纪律）· 判级矩阵（复杂/常规/安全敏感）· 工程基线三问 · 术语表章节 · 多 agent 共识评审（吸收 2.5 项）· 实现前置 Gate（判级+方案冻结+工程基线三问+核验回查，缺一不进实现）· 方案状态机（draft→frozen+评审留痕，重大偏离回 draft）· 契约防漂移（单一事实源/三态锁定/CONS-02/同生同步）· docs/records/ 实现留痕*
