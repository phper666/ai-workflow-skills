# 团队 AI 研发工作流 — 角色使用手册

> 配套：`ai-team-workflow.html`（流程可视化）· `ai-workflow-scenarios.html` / `ai-workflow-scenarios.svg`（全部支持场景流程图）· `团队AI研发工作流-落地启动文档.md`（落地手册）· `团队AI研发工作流-Skill规格文档.md`（skill 规格）
> 定位：每个角色的"怎么用"手册。核心承诺：**每角色只需记住 2-3 个 skill 的触发句，其余全是 agent 干活。**

---

## 0. 一句话总览

| 角色 | 碰的 Skill | 触发时机 |
|:-----|:-----------|:---------|
| 初始化者 | `phper666-teamflow-workflow-setup` | 项目开始前，用一次 |
| 产品经理 | `phper666-teamflow-consensus-doc`（4 模式）+ `phper666-teamflow-consensus-scan`（闭环） | 每模块 + 每基线 + 扫描后 |
| 后端 | `phper666-teamflow-consensus-scan`（扫描）+ `phper666-teamflow-story-to-contract`（4 模式）+ 实现三件套（tech-design / implement-discipline / lesson-deposit） | 每基线 + 每个子需求 + 实现阶段 |
| 前端 | `phper666-teamflow-consensus-scan`（FE 视角）+ `phper666-teamflow-story-to-contract`（复核） | 每基线 + 每契约 |
| QA | `phper666-teamflow-consensus-scan`（QA 视角）+ `phper666-teamflow-story-to-contract`（复核/核验） | 每基线 + 每契约 + 交付前 |
| AI/责任人 | `phper666-teamflow-change-propagation` | 共识规则变更时 |
| 全员（git） | `phper666-git-commit` / `phper666-git-worktree` / `phper666-git-rollback` / `phper666-git-pr` / `phper666-git-resolve-conflicts` | 提交 / 多需求并行 / 回滚 / 提 PR 合并 / merge-rebase 冲突时 |
| 全员（BUG 修复） | `phper666-teamflow-bugfix`（+ `patch_version.py`） | 发布环境（staging/预发等）bug 修复、patch.x / hotfix 版本与项目定制流程 |

**流程链（9 步）**：共识 → 扫描 → 待确认闭环 → 契约 → 判级/技术方案 → 实现纪律 → 交付就绪核验 → PR 合并/QA 上线验收 → 变更传播 → 沉淀

> **独立支线**：发布环境 BUG 修复走 `phper666-teamflow-bugfix`（不强制四件套；规则/契约问题回变更传播）。

> **扫描统一产出（Prompt Pack v1）**：默认 fast（单人三角色）或 deep（BE/FE/QA 独立 session + 独立裁决）。扫描前加载 `consensus-scan/references/prompts/wrapper.md` + 当前角色 `role-{be|fe|qa}.md` 与规则库；强制覆盖清单（covered / N/A / not_covered）+ 证据/测试场景/置信度；无证据不得标 BLOCKER，未标优先级按 P0 保守处理；merge 语义去重，adjudicate 独立复核并输出需人工分诊清单。

---

## 1. 初始化者（技术负责人 / 接入人）

**用一次，用完不再碰。**

> "给这个项目接入研发工作流"

agent 做：判定仓布局 A/B/C（`layout_setup.py plan/apply --confirm`；远程 URL 用户确认后 `--confirm-clone` clone 并写本机路径到 docs 仓 `.workflow/local-repos.json`（git-ignored），不自动 commit/push；共享文件只写 remote URL）→ 运行确定性脚手架 `setup.py plan/apply --confirm/verify`（建目录、seed `docs/quality/` 质量基线、写 `AGENTS.md` 接入标记，不复制模板全文）→ 检测 PM 平台（Jira/TAPD/飞书任务/GitHub Issues/Linear/OpenProject 或 local-file）→（BE/FE 独立代码仓）Phase 0.9 用 `layout_setup.py`/`template_sync.py seed` 把开发规范落到 `docs/development/` 并在仓根 `AGENTS.md` 链接/写文档仓指针 → 建规则索引 `CON-R-{需求标识}-001` 起（存量 `CON-R001` 历史编号不重排）→ 初始化 Q-items 载体（按检测结果/用户指定，可选 6 平台或 local-file）→ **角色账号登记**（张三=BE、李四=FE…，让问题自动挂载到人）→ 写 AGENTS.md 导航。

**存量项目**："接入工作流，我们已有存量文档" → 存量标"未纳入"，从下一个新需求开始走；已有规则从可识别处开始登记编号。

**产出**：项目"可开工"。团队没人需要学命令。

**其他开发（新电脑/新成员）**：clone 文档仓后，对 AI 说 `/workflow-join <文档仓目录> 后端 <代码仓目录或 remote URL>`（OpenCode 斜杠命令；前端说「前端」；多业务补业务名），或等价脚本 `layout_setup.py join`；写本机路径指针并在代码仓补 `docs/development/` 开发规范与 `AGENTS.md` 文档仓指针，不重跑接入；若共享配置尚未登记该代码仓 remote 会补写 remote 并提示确认提交（不自动 commit）。缺信息 AI 会逐项询问。

---

## 2. 产品经理

**Skill**：`phper666-teamflow-consensus-doc`（需求接入/建/发/评/拆）+ `phper666-teamflow-consensus-scan`（闭环）

**你的一天**：

### 2.0 需求接入（产品保留自己的 PRD/原型工具）
- 已有 PRD + 原型：产品发链接/文件并确认接受，默认直接接入（不重做 PRD/原型）。你说：
  > "接入需求：订单取消，PRD：<链接>，原型：<链接>"
- 先审查再接入：
  > "先审查 PRD 和原型，再建共识"
  AI 输出 `docs/spec/inputs/<slug>-review.md` 的 `R-xxx` 问题清单；未通过不保存旧快照，产品回原平台修改后重审，确认后只保存一份当前 accepted 基线（`inputs/<slug>.json` + PRD/原型）。
- 只有一侧：只有 PRD（非 UI 原型标 `not_applicable`；UI 类生成内部基线原型或补原型）；只有原型（作为输入补内部 PRD）。
- 只有模糊想法：
  > "我只有一个想法，帮我梳理成 PRD 和原型，再建共识"
  AI 先查仓库，按决策树只问决策问题，再生成内部 PRD + 基线原型。
- 多需求一次列出即可，AI 按 slug 拆分；`项目接入/初始化工作流` 归 `workflow-setup`，不归 intake。

**阶段边界**：审查问题 `R-xxx`；共识草稿未定项 §11 `U-xxx`；正式 `Q-xxx` 只在共识基线发布后由 `consensus-scan` 或 PM 反向提问创建并绑定版本。产品/PM 确认前 AI 不会自行接受基线。

**Phase 2/3 可选增强（不阻断）**：Figma 配置只读 token 时可用 `scripts/intake-source.py fetch --tool figma` 拉取元数据/关键 frame 到 staging；飞书/墨刀/其他平台通过 `--adapter-command` 通用只读契约；`scripts/intake-convert.py` 可将本地 PDF/Word/PPT/图片转为 staging 的 Markdown/原型资产；只写 staging，仍需产品/PM 确认后才接受基线。`refresh` 只检测来源/候选差异并提示 `review_and_accept` 或 `change_propagation`，不会覆盖已接受基线；`scripts/ui-spec-extract.py propose`（含 `ui-vision-extract.py` 截图 OCR/精确像素取色/组件识别候选）只生成 UI 规范建议草稿，需人工评审后更新 `docs/ui/UI规范.md`。无 token/权限/视觉库时继续用导出文件/截图并人工核对。

### 2.1 建共识文档（从 accepted 基线提取，不重写）
> "建立订单模块共识，PRD 在 docs/prd/订单.md，原型链接是这个"

agent：读 accepted PRD/原型基线（以 `docs/spec/inputs/<slug>.json` 为入口，不兼容无 inputs 元数据的旧路径）→ 按 15 节提取（流程/状态机/权限/字段/规则）→ 出草稿（§1 记录输入基线；未定项写 §11 `U-xxx`）→ 你逐节确认 → 建规则编号（`CON-R-m1-012：订单取消后库存自动回补`，各需求独立编号域）。PRD 里的"待定/稍后"进入未决项，不编造。

**纪律**：你的 PRD 写得越结构化，共识越准；PRD 有洞，共识显式标洞，不帮你补。

### 2.2 发布基线
> "发布共识基线 v1.0"

agent：升版本+时间 → 关联 accepted 输入基线（`inputs/<slug>.json`）/原型/Epic/来源链接 → 生成扫描通知（范围+截止时间）→ 通知 BE/FE/QA。正式 Q-item 从本次基线发布后开始创建。

### 2.3 评审就绪检查
> "订单模块评审前检查"

agent 跑 Gate A checklist（结构完整？规则可唯一引用？P0 清零？）→ 输出"可以开评审 / 还差 X 项"。

评审会后：
> "把评审结论回写"

agent：结论进正文 → 升版本 → 出变更摘要。

### 2.4 处理待确认项（你的闭环义务）
> "处理待确认项"

agent 列出所有 Q-items（Jira/TAPD/飞书任务/GitHub Issues/Linear/OpenProject 或 local-file）→ 你逐条回答 → agent 校验三连：**已回答 → 已回写共识文档 → 发起人复核**，缺一不关。

### 2.5 拆解子需求
> "拆解订单模块子需求"

agent：按模块切子需求 → 每个绑定共识版本+规则编号+验收标准+不做事项 → 建 PM 侧需求。**不替你建 BE/FE/QA 的任务**（各自角色自己建）。

---

## 3. 后端

**Skill**：`phper666-teamflow-consensus-scan`（扫描）+ `phper666-teamflow-story-to-contract`（生成/澄清/核验/沉淀）+ 实现三件套：`phper666-teamflow-tech-design`（判级/方案）、`phper666-teamflow-implement-discipline`（实现纪律）、`phper666-teamflow-lesson-deposit`（经验沉淀）

**你的一天**：

### 3.1 扫描共识（BE 视角）
> "扫描订单模块共识，我是 BE"

agent：查状态转换合法性 / 数据唯一性 / 权限 / 第三方重试幂等 / 一致性 → 输出问题：
```
[BLOCKER][Q-007][Hull][m1][后端] 订单取消并发下库存回补可能重复扣减，幂等未定义。
```

### 3.2 生成契约（核心模式）
> "为 DH-12（订单取消）生成契约"

agent：读共识 → `rg` 定位代码（Controller/DTO/migration）→ 分类 UNCHANGED/NEW/MODIFIED → 产出契约**双文件**（`docs/api/jira-dh-12-api-contract.md` 叙事 + OpenAPI yaml，字段以 yaml 为唯一权威）→ 契约状态只允许**三态（草案/待评审/已冻结）**，受阻信息写开放问题表 → 未决问题标 `TBD(Q-007)` 不编造 → 自检两轮。

> 改需求时："更新这个契约" → 幂等收敛，不产生 -v2 副本。

### 3.3 澄清闭环（Q-007 怎么处理？）
agent 定性三分：
- **技术问题** → 你自决：给依据+方案+约束，更新契约
- **产品问题** → 自动升级 PM（先改共识再改契约）
- **跨模块** → 记协调事项 + 责任人 + 截止时间

### 3.4 判级与技术方案（Design-first：先评审通过/文档 frozen，再开发）

> "DH-12 判级 / 出 Design Review 文档"

agent 按 `phper666-teamflow-tech-design` 为**所有产品需求**产出 `docs/design/dh-12-order-cancel-design.md` Design Review 文档，并给判级（复杂 / 常规 / 安全敏感）+ 一句理由写入实现记录。

**默认顺序 Design-first**：PRD/共识 → ticket → Design Review 文档（draft，含流程图/表字段/API 草案/依赖服务）→ 技术评审（是否开会团队决定；问题闭环）→ 文档 `frozen` → 契约/OpenAPI 定稿并冻结（FE/QA 复核）→ 开发。外部接口已固定可走 **Contract-first**（契约先冻结 → 再产出实现设计文档 → frozen）。

**实现前置 Gate（强制，缺一项不得开始实现/创建实现子任务）**：
- **所有产品需求** → 必产 Design Review 文档；复杂/高风险写完整版并建议开会，常规/小需求写精简版（1 页左右，不跳过文档）；是否开会团队决定并记录；状态 **draft → frozen**，未 frozen 不得进实现
- **契约** → 文档必须 `已冻结`（CONS-02 通过（HTTP）/library·cli 入口校验）；Design-first 下可在技术评审后再冻结，Contract-first 下先冻结
- **硬门禁** → 开发开始前 Design Review 文档与契约均须 frozen/已冻结；缺一不得开发
- **工程基线三问** → git / 脚手架 / 测试框架逐项核验，缺失先搭（属判级/方案环节，不算实现步骤）
- **实现偏离方案** → 显式更新方案文档；重大偏离 → 方案回 draft 重审

### 3.5 实现纪律（分级执行）
> "按实现纪律开发 DH-12"

agent 按 `phper666-teamflow-implement-discipline` 分级执行（**工具检查可选、不阻断流程**）：
- **质量基线**：按需读 `docs/quality/代码质量标准.md`（CQ-Sxxx）/ `代码审查清单.md`（CR-xxx）+ 用 `lessons_tool.py find` 按模块+标签/代码锚点读 0–3 条相关 `docs/lessons/`（需求标识只做来源追溯）
- **可选工具检查**：读 `docs/spec/tools.json`（可不存在/只配部分）；有 runtime + 已配置 provider 时运行并记证据；未配置/缺工具/无 runtime/exit 2/3 如实记录“未验证风险”后继续，不当阻断；默认缺失工具自动安装仅在 `workflow-setup` Phase 1.5 选择推荐默认时触发；外部 CI 仅备注
- **复杂** → TDD 写核心路径/测试 →（已配置则运行 lint/typecheck/code_review/security_scan 并记结果）；可选单轴代码质量审查（不做 Spec 审查；finding 引用 CQ/CR/L/工具规则；最多 2 轮；仅 blocker/major 处置）
- **常规** → 必要测试 +（若已配置）lint 等结果记录 + 工程基线三问复核
- **安全敏感** → 若配置 `security_scan` 必须运行并记录/处置 findings；未配置记录“安全未本地验证风险”（不阻断；客户 CI 可强制）
- 工具状态/证据表（provider/version/exit/status/counts/raw_log；未配置/错误原因）写入 record；原始输出落 `.workflow/evidence/raw/`，不贴上下文

结果留痕 `docs/records/dh-12-record.md`（实现记录 + 核验记录两节）。

### 3.6 实现决策（AI 给方案，你拍板）
> "取消接口怎么设计？"

agent 给 2-3 个方案 → 你选 → agent 记录选择+理由 → 归类：
- 纯技术 → 写契约"BE 自决事项"
- 影响产品语义（字段/状态机/权限）→ **自动升级 PM**，不得悄悄改
- 可复用 → 写"决策与踩坑"

### 3.7 交付就绪核验（合并前）
> "DH-12 开发完了，做交付就绪核验"

agent：对照设计/契约/PRD/UI + QA 用例矩阵就绪核对实现（字段/错误码/权限/幂等）→ 输出偏差清单与处理结论；**回查判级匹配**：实现复杂度与判级结论不符、或判级缺失 → 核验不通过。结论写入 `docs/records/<id>-record.md` 的「交付就绪核验（合并前）」；**ticket 保持 Verify**，通过后跑 `merge-readiness` 再提 PR。

### 3.8 上线验收与沉淀
> "QA 测完了，上线验收" / "更新 DH-12 完成记录"

agent：PR 合并部署 test/staging 后，QA 按 `docs/qa/<id>-<slug>-test-cases.md` 执行并写回 PASS/FAIL/BLOCKED+证据；上线验收通过且用户/产品负责人明确确认后，将 ticket 从 Verify 移 Done，回写契约完成记录（交付/验证/构建/发布/测试结果，要有证据）+ 决策与踩坑章节；可复用的坑走 `phper666-teamflow-lesson-deposit` **三硬标准过滤** → `docs/lessons/<date>-<slug>.md`（90 天无引用归档）。

---

## 4. 前端

**Skill**：`phper666-teamflow-consensus-scan`（FE 视角扫描）+ `phper666-teamflow-story-to-contract`（复核模式）

**你几乎不产生文档，只消费和挑刺。**

### 4.1 扫描（FE 视角）
> "扫描订单模块共识，我是 FE"

agent：查页面/字段/交互/空态/跨端差异 → 输出：
```
[BLOCKER][Q-010][Hull][m1][前端] 取消弹窗在移动端无二次确认，但 Web 端有，跨端差异未定义。
```

### 4.2 复核契约（你的把关点）
> "复核 DH-12 契约，我是 FE"

agent：字段覆盖交互所需？错误码够区分 4xx/业务错？示例自洽？Mock/OpenAPI 与文档一致？→ 通过 / 退回+意见清单。**CONS-02 硬检查：md 接口清单与 yaml paths 双向一致，不一致直接打回**；契约状态只允许三态（草案/待评审/已冻结）。

**你的收益**：契约**已冻结**后 → "开工" → 按 Mock/OpenAPI 并行开发，不等后端。联调期不靠猜。冻结后再改 → 走变更流程，不静默改契约。

---

## 5. QA

**Skill**：`phper666-teamflow-consensus-scan`（QA 视角扫描）+ `phper666-teamflow-story-to-contract`（复核/核验模式）

### 5.1 扫描（QA 视角）
> "扫描订单模块共识，我是 QA"

agent：查验收口径可观察？边界/异常路径有定义？可测试性？→ 输出：
```
[MAJOR][Q-011][Hull][m1][测试] 取消订单的验收标准缺少"退款失败"场景。
```

### 5.2 生成 QA 验收用例矩阵（QA 契约复核时）
> "复核 DH-12 契约，我是 QA" / "生成 DH-12 QA 用例矩阵"

agent：按 `phper666-teamflow-story-to-contract` 复核模式，基于 PRD/原型 + 共识（当前版本/验收项/规则编号）+ 契约（接口清单/状态/错误/联调与测试场景）生成/更新 `docs/qa/<id>-<slug>-test-cases.md`：
- 每条 `TC-{需求标识}-{序号}`：关联需求标识 / ticket / 验收编号 / 共识版本 / `CON-R-{需求标识}-{序号}` / 契约场景 `TS-xxx` + 前置/步骤/预期/类型/执行方式/结果/证据；
- 覆盖矩阵：验收项/关键规则 → TC；缺口显式列出；
- 契约复核通过（冻结）时**定稿**，才进入执行准备；契约退回则同步更新；产品规则疑点走 Q-items，不在用例里猜。

### 5.3 上线验收（QA 执行，合并后）
> "DH-12 提测，按契约/QA 用例验收"

agent：PR 合并部署 test/staging 后，在集成后的构建/环境按 `docs/qa/<id>-<slug>-test-cases.md` 执行 → 每条 PASS/FAIL/BLOCKED + 证据（环境/构建/日志/截图）→ 失败建 Bug/Q-item → 修复后重跑失败用例 + 回归 → 覆盖缺口确认 → QA 准出（无 open blocker/major；blocker TC 全 PASS 或责任人显式接受）→ 结果写回 QA 矩阵与 `docs/records/<id>-record.md`「上线验收（合并后）」/QA 报告；上线验收通过且用户确认后 ticket Done。
- 工具检查未配置/缺工具不阻断核验/Done，只记录未验证风险；已配置 security_scan 的 findings 不静默忽略。

---

## 6. 全员 — 变更传播

**触发**：共识规则变更时，任何人对 agent 说：
> "R012 改了，传播一下"

agent：定点读变更摘要（grep/ctx_search 按规则号定位 `变更摘要-<模块>.md`，禁全文加载）→ 沿 R012 找引用（子需求/契约/测试）→ **分级处理**：

| 变更类型 | 处理 |
|:---------|:-----|
| 纯语义跟随、无争议 | AI 直接自动更新受影响契约 |
| 破坏兼容 / 涉及权限·数据·资金 / 需取舍 | 等对应责任人确认（只有被引用模块的人介入，非全员） |

→ 出影响清单：
```
影响清单（R012 变更）：
├─ DH-12 契约 → 已自动更新（库存回补：即时→延迟 24h）
├─ DH-15 契约 → 待复核（依赖失败场景引用 R012）
└─ QA 测试矩阵 T-023 → 待复核（回补时机断言需改）
复核完成前，DH-15 不得宣称交付。
```
→ 各责任人确认 → 解除待复核。

---

## 7. 全员 — git 工具规范

**触发词**：`commit` / `提交` / `多需求并行` / `切换需求` / `回滚` / `撤销` / `提 PR` / `合并需求` / `解决冲突` / `rebase 冲突`。git 工具五件套（commit/worktree/rollback/pr/resolve-conflicts）所有角色用，与需求标识机制强绑定（分支 = `feature/<需求标识>`）。

### 7.1 commit（`phper666-git-commit`）

> "commit 一下" / "写 commit message"

agent：先 `git status` + `git diff` 看清 → **lint/test 前置**（提示跑，不通过不提交）→ **ticket 强关联**：从 `docs/spec/inputs/<slug>.json` 的 `ticket` 映射取 URL，每个 commit 必须带 `Refs: <ticket.url>`（local-file 用 canonical_ref；`short_id` 仅用于分支/文件名；禁止产品 ticket `Closes/Fixes`）→ **拆分建议**（diff 含多独立逻辑 → 必须拆成多个 commit，按逻辑分批 stage）→ Conventional Commits 消息：`<type>(<scope>): <summary>`（type 必选，scope 用需求标识如 `m1`，summary 祈使句 ≤50 字符）。hooks/CI 用 `scripts/commit_ticket_check.py` / `scripts/install_ticket_hooks.py` 校验。

### 7.2 worktree（`phper666-git-worktree`）

> "多需求并行" / "切换需求太烦"

agent：一个需求一个 worktree（`git worktree add <path> feature/<需求标识>`，path 用 `../<repo>-<需求标识>`）→ 多需求独立目录互不干扰，不切分支。需求做完合并后清 worktree + 分支；需求不做留分支（下次继续）。

### 7.3 rollback（`phper666-git-rollback`）

> "回滚" / "撤掉这个需求"

agent 固定三步：**先列历史看清**（status/log/branch/merge 图）→ **双重确认**（复述将执行什么/影响什么/可恢复性，得确认再动）→ **自动备份**（`backup/<原分支>-<时间戳>`）。**合并到主分支的改动 = 只 revert 不 reset**；`reset --hard` 仅限本地未推送分支。

### 7.4 PR 合并（`phper666-git-pr`）

> "提 PR" / "合并需求" / "合并代码到主分支"

agent：按 `docs/spec/团队配置.md` 合并模式（需求级覆盖 > 项目级默认 > 问用户）：full = AI 提 PR + 合并 gate（slug 冲突检测）→ AI merge + 清理分支；semi = AI 提 PR → 等人工 approve → merge → 检测合并；manual = AI 提 PR → 人工 merge → 检测合并。合并前需求标识唯一性冲突自动改名（`m1→m1b`）并同步引用。

### 7.5 merge/rebase 冲突解决（`phper666-git-resolve-conflicts`）

> "解决冲突" / "rebase 冲突了" / "merge 冲突了"

agent：先识别当前操作（merge/rebase/cherry-pick/revert）与 unmerged 文件 → 读 `base`/`ours`/`theirs` 与 commit/PR/issue 意图（rebase 时 ours=新基线、theirs=正在重放的提交）→ 机械冲突自动处理（imports/列表/版本/lockfile 重生成），语义冲突保留双方意图或按合并目标取舍并记录，高风险歧义问用户 → 清理冲突标记并跑 typecheck/tests/format → 按操作类型完成 `commit` / `rebase --continue` / `cherry-pick --continue` / `revert --continue`；不默认 `--abort`，不盲目选边。

### 7.6 发布环境 BUG 修复（`phper666-teamflow-bugfix`，独立支线）

> "修 staging bug" / "预发 bug" / "staging 验证失败" / "patch 发版" / "hotfix 发版"

agent：按 bug ticket 的目标环境（staging/预发/test/uat/preprod 等，团队可多环境，不固定两个）从对应发布基线（优先 tag，无 tag 用部署 commit/构建号）拉 `fix/<ticket-key>` → 复现证据 → TDD 修复 + 回归 → PR CI/自动 review → `patch_version.py` 计算 `patch.x`（`--confirm` 才打本地 tag，不 push/不发版）→ 人工发目标环境 → 产品/QA 验证通过后人工关单；后续环境晋级按团队发布流程。规则/契约错误回 Q-item/变更传播，不用 patch 绕过契约；不强制四件套。

通用 hotfix / 项目定制：一 ticket 一 hotfix，`hotfix/<base_tag>-hotfix.<X>`（后续从上一 hotfix 分支/tag 递增 X），改项目版本文件 → 修复/回归 → AI 可在显式确认后创建/推送签名 tag（`patch_version.py --style hotfix --signed` 或 `git tag -s`）→ 人工构建/发布/验证 → 合回开发主干；线上止血可优先 `phper666-git-rollback` revert。团队差异由 `docs/spec/flows/bugfix.md`（`workflow-setup` 自动 seed 模板）> `## 发布环境` / `## Hotfix 流程` > 通用默认。

---

## 8. 灵活调配（小团队怎么跑）

**原则：角色是视角，不是人头。视角必须全覆盖，执行人可以少于角色数。**

| 团队配置 | 扫描怎么跑 | 契约复核怎么跑 |
|:---------|:-----------|:---------------|
| 1 产品 + 1 开发 + 1 测试 | 开发跑 BE+FE，测试跑 QA，产品管闭环 | 开发自审 FE 视角，测试审 QA 视角 |
| 1 产品 + 1 开发 | 开发跑 BE+FE+QA 三角色 | 开发自己带两顶帽子复核 |
| 1 人全干 | 默认单人模式（agent 自动三角色切换） | 全部自己审 |

**规则**：`--role=BE|FE|QA` 参数切视角；一个人跑多个视角时，**每次只带一顶帽子**（避免视角混在一起漏检）。

**实现阶段简化**：小团队把判级/实现纪律/沉淀合并跑——判级一句话记录、TDD 只覆盖核心路径、沉淀只写真踩坑（90 天无引用自动归档，不用维护）。

---

## 9. 载体与问题流（FAQ）

**Q1：共识从哪来？** 从 PRD/原型提取整理，不重写。PRD 是创作态，共识是事实源（结构化+编号，供所有角色和 AI 引用）。

**Q2：扫描发现问题会生成问题让 PM 确认吗？载体？** 会。写入 Q-items 载体（**Jira / TAPD / 飞书任务 / GitHub Issues / Linear / OpenProject 或 local-file**，setup 时按环境检测与用户确认），标"待 PM 确认"，绑定共识版本+章节+规则编号。

**Q3：PM 有问题要 BE/FE/QA 确认呢？** 会，同一套载体。Q-items 双向：谁有问题谁建，标给谁谁处理（字段：待确认角色）。

**Q4：待确认项解决后谁更新共识？** PM（skill 强制：回答→回写→复核三连，回写位置必填，不做完不关闭）。回写后升版本+变更摘要。

**Q5：共识更新后，已有契约怎么更新？** 不实时推送，按需收敛：主动（"传播一下"跑 phper666-teamflow-change-propagation）或被动（下次更新契约时 skill 重读共识自动合入差异）。

**Q6：需求/共识改了，契约全部直接改？** 不。先影响分析再分级：纯语义跟随 AI 直接改；破坏兼容/权限/资金/数据等争议项等责任人确认。只有被引用模块的人介入。

**Q7：决策与踩坑谁做？** 每角色做自己的：BE→契约"决策与踩坑"章节；FE/QA/PM→`docs/lessons/` 目录自己的文件；重复问题→复盘升级为扫描规则。纪律：可复用才写，不污染当前规格。

**Q8：AI 给方案 BE 拍板，决策怎么走？** 三层归类：纯技术→BE 自决（写自决事项）；影响产品语义→自动升级 PM（先改共识再改契约）；可复用→决策与踩坑。AI 永不替你拍板，但你的每个拍板都留痕可追踪。

---

## 9.1 补充问答（第二轮）

**Q1：PRD/原型写得不好，AI 会帮忙补足闭环吗？**
AI 会"追问补足"，不会"编造补足"：提取时自动检测洞（流程无状态机/字段无必填/权限未定义）→ 显式列出；建共识时逐项追问；未决项自动登记、下次扫描自动变 Q-items 提醒 PM。PRD 越烂，未决项越多——洞被显式暴露而非掩盖。闭环最后一环永远是 PM 回答。

**Q2：环境检测是什么？本地/服务器部署有影响吗？**
检测的是"当前会话能调什么工具"（六类载体对应 MCP/CLI 可用性、凭据有效性；无可用载体可回退 local-file），与部署位置无关。本地跑：检测本机凭据；AI 跑服务器：凭据配在那台机器，检测结果一样。载体选团队都能访问的。

**Q3：待确认角色自动识别？能自动挂到具体人吗？**
三件事：① 自动识别——agent 按问题内容推断（库存幂等→BE，移动端空态→FE）；② 可修正——识别不准时创建时指定"待确认：FE"；③ 自动挂载到人——setup 做"角色账号登记"后，Q-items 自动 assignee=对应账号（Jira 经办人/飞书负责人字段），闭环精准推送。强烈建议登记。

**Q4：必须用 --role 全部跑一遍吗？**
不是。默认单人跑=agent 自动三角色切换，零参数。--role 是可选：团队分工各自跑单视角（需 merge 收口）或只想省时间看单视角。唯一纪律：**视角必须全覆盖**。

**Q5（原 Q6）：模块负责人=ticket 经办人？ticket 谁拆？**
是——影响清单"待复核"责任人=ticket 经办人；没 owner 的影响项标"无负责人"由 PM 指派。ticket 两级拆：**PM 拆子需求**（绑定共识版本+规则编号+验收标准），**各角色拆自己的任务**（BE 用 phper666-teamflow-story-to-contract 建，FE/QA 各自建）。不替别人建任务。

**Q6（原 Q7）：经验判断错误写错踩坑会怎样？**
影响限制在参考层，进不了执行层：决策与踩坑不是门禁不阻断流程；执行依据永远是共识+契约不是经验；有版本和变更记录可修正；错误经验升级成扫描规则会产生假阳性（误报）被团队发现撤下——假阳性是自纠机制。建议 lessons 文件加状态标记（新/已验证/已废弃）。

**Q7（原 Q8）：每个角色都是 AI 给方案、角色拍板？**
是，全流程统一：PM 拍业务事实、BE 拍技术决策、FE 拍前端决策、QA 拍用例覆盖、变更传播拍复核确认。**越界自动升级**——BE 拍板影响产品语义（字段/状态机/权限）自动升级 PM。AI 永不替你拍板，每个拍板都留痕可追踪。

## 9.2 补充问答（第三轮）

**Q1：能直接指定载体吗？中途换麻烦吗？**
能——setup 时直接说"用飞书任务"/"用 Jira q-item"等，指定优先于自动检测；六类载体与 local-file 均可配，见 `adapters/carrier/README.md`。中途换：共识/契约文档零影响（在 git/wiki）；只有 Q-items 是状态数据，需迁移或旧载体保留只读。适配器层隔离，流程逻辑不用动。

**Q2：中途加入的人怎么登记？**
登记是增量维护不是一次性：映射表在 `docs/spec/团队配置.md`，说"登记新成员：孙七=QA"追加一行；换人/换角色同样更新+旧 Q-items 重新指派；agent 发现"待确认角色无账号"会主动提示登记。不用重跑 setup。

**Q3：四个角色的活都要切换角色跑一遍吗？setup 谁都能执行？**
不需要四角色全跑：扫描=BE+FE+QA 三视角（PM 不扫，PM 是回答闭环的人）、契约复核=FE+QA 两视角，默认单人模式自动全覆盖，--role 只用于分工/单视角。setup 技术上谁都能跑，推荐初始化者/技术负责人做（拍板平台、配载体、写导航）；一个项目一次，重跑幂等无害。

**Q4：做完需求就 AI 扫描一遍沉淀经验？**
不是。沉淀四层不同触发：完成记录=每需求必做（轻量证据）；决策与踩坑=过程中拍板时随手留痕；lessons=踩坑时随时写；复盘升级扫描规则=同一坑第二次出现或迭代末才做（节流阀）。沉淀是"有料才写"，不是"每需求必扫"。

---

## 10. 完整故事线（订单模块改造）

```
Day 1  你:   "给这个项目接入研发工作流"           → setup：目录/质量基线+规则+载体+AGENTS 导航就绪
Day 1  PM:   "建立订单模块共识，PRD 在 docs/prd/"  → phper666-teamflow-consensus-doc：15 节 + CON-R-m1-001~015
Day 2  PM:   "发布共识基线 v1.0"                  → 通知三角色扫描
Day 3  BE:   "扫描，我是 BE"                      → Q-007~009
Day 3  FE:   "扫描，我是 FE"                      → Q-010
Day 3  QA:   "扫描，我是 QA"                      → Q-011
Day 4  PM:   "处理待确认项"                       → 回答→回写→复核，P0 清零
Day 5  PM:   "评审前检查" → "拆解子需求"           → Gate A 过，切出 DH-12~16
Day 6  BE:   "为 DH-12 生成契约"                  → 契约+子任务
Day 7  FE:   "复核 DH-12，我是 FE"                → 退回 2 项 → BE 修
Day 7  QA:   "生成 DH-12 测试矩阵"                → 用例+验收编号
Day 8  FE/BE: 并行开发（契约=执行依据）
Day 10 BE:   "DH-12 交付就绪核验"                  → 3 项偏差，2 修 1 走流程
Day 11 PM:   "R012 改了" → "传播一下"             → 影响清单+自动更新
Day 12 BE:   "更新 DH-12 完成记录"                → 决策与踩坑沉淀
```

---

*手册版本：v2.5 · 日期：2026-12-29 · 同步 15 skill 计数、git 五件套新增 `phper666-git-resolve-conflicts`、模板 v36、workflow-setup `setup.py`/`template_sync.py`、六类 PM 载体 + local-file、最新规则编号格式*
*历史：v2.4（2026-12-24）：同步 workflow-setup `setup.py`/`template_sync.py`（模板按需读不复制）、六类 PM 载体 + local-file、14 skill 计数与最新规则编号格式*
*历史：v2.3（2026-12-22）：补 phper666-teamflow-bugfix + git 工具四件套（含 git-pr）+ workflow-setup Phase 0.9 代码仓开发规范 + 方案 A 多业务文档仓*
*历史：v2.2（2026-12-17）：扫描统一产出同步 consensus-scan Prompt Pack v1（覆盖清单/证据/merge/adjudicate）*
*历史：v2.1（2026-08-22）：新增「全员 — git 工具规范」节（git commit/worktree/rollback 三件套）· 需求标识/规则编号同步最新（CON-R-{需求标识}-{序号} 编号域）*
