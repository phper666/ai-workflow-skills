<!-- team-workflow:begin v36 -->
## 团队 AI 研发工作流（已接入）

> 本段由 ai-workflow-skills 模板生成（core/templates/AGENTS.global.md），单一事实源，勿手改正文；更新：`git pull` 后重新加载本段（版本随模板 bump）。

### 工作流导航（按需求触发对应 skill）

- 需求输入接入（外部 PRD/原型、先审查再建共识、内部需求澄清）/建立或更新共识文档 → phper666-teamflow-consensus-doc
- 扫描共识 / 处理待确认项 → phper666-teamflow-consensus-scan
- 生成/更新/复核契约 → phper666-teamflow-story-to-contract
- 技术方案（判级/工程基线）→ phper666-teamflow-tech-design
- 实现纪律（TDD；可选工具检查/质量审查，缺工具不阻断）→ phper666-teamflow-implement-discipline
- 发布/预发环境 BUG 修复（含通用 hotfix）/ patch.x·hotfix 版本 → phper666-teamflow-bugfix
- 经验沉淀 → phper666-teamflow-lesson-deposit
- 共识规则变更传播 → phper666-teamflow-change-propagation
- 项目接入/更新 → phper666-teamflow-workflow-setup
- 加入团队研发流程 / 新电脑或新成员切入（`/workflow-join`、「加入团队研发流程」「加入 xxx 项目」）→ phper666-teamflow-workflow-setup（**只走 join 子流程**：`layout_setup.py join` 绑定本机代码仓并写本机路径指针，缺信息逐项问，不重跑接入；无原生斜杠命令的平台按这句话自然语言触发）

### Skill 加载与路由纪律（触发前必读）

- 当用户请求匹配任一已列出 skill 的描述时，必须先用平台提供的 skill 加载工具加载最匹配的 skill（如 Skill 工具 / 读取 `SKILL.md`），再回答或执行；不得未加载就回复空仓库/无法处理/凭记忆作答。
- 多个 skill 描述相似或请求同时匹配通用工具类 skill（任务/评论/提交/文档等）与团队流程 skill 时，必须加载 `phper666-*` 团队 skill，不要用通用工具类 skill 替代。
- 常见路由（仅作示例，不限于此）：提交代码/写 commit message → `phper666-git-commit`；提 PR/合并/查 PR 是否已合并 → `phper666-git-pr`；并行/工作树 → `phper666-git-worktree`；回滚已合并需求 → `phper666-git-rollback`；merge/rebase/cherry-pick/revert 冲突 → `phper666-git-resolve-conflicts`；给任务/工作项添加评论、写子任务模板 → `phper666-teamflow-story-to-contract`；回答 Q-item、处理 Q-item 文件/扫描评论协议、把结论追加到 description → `phper666-teamflow-consensus-scan`；项目概览/最近改动 → `phper666-teamflow-project-overview`；接入需求/外部 PRD+原型/内部需求澄清 → `phper666-teamflow-consensus-doc`（项目接入/初始化工作流走 `workflow-setup`；加入团队/新电脑切入 `/workflow-join` 也走 `workflow-setup` 的 join 子流程）；共识/规则/模板/Q-item 创建 → 对应 `phper666-teamflow-consensus-doc` / `consensus-scan` / `workflow-setup`。
- 当请求是「给工作项/任务的 Q-item 添加评论」时选 `phper666-teamflow-story-to-contract`；当请求是「回答 Q-item 并回写」或「把 Q-item 结论追加到 description」或处理 Q-item 文件/扫描评论协议时选 `phper666-teamflow-consensus-scan`。
- 仅当请求与 skill 描述直接匹配时才加载；负向请求（仅查看 git log、闲聊、与 skill 无关）不要加载。
- 即使仓库为空或信息不足，匹配到 skill 时也必须先加载，再按 skill 的阻塞/提示规则处理。

### 接入与守卫（通用）

- **团队模式判定**：项目 `AGENTS.md` 含 `team-workflow` 标记（如 `team-workflow:begin`）或存在 `docs/spec/` → 团队流程可用；否则按普通任务处理
- **守卫**：团队模式已判定但全局 AGENTS.md 无 `team-workflow` 段 → 显式提示"加载 ai-workflow-skills 全局模板或运行 `phper666-teamflow-workflow-setup`"，不静默降级；当前环境未安装对应 skill → 跳过该步增强（管道顺序不变），需要时按 README 安装
- **未接入**：团队流程需求（模糊新需求 / 卡片拆解 / 契约或规则变更等）且项目未接入 → 先调用 `phper666-teamflow-workflow-setup` 接入，再走团队流程
- **版本嗅探**：全局 `team-workflow` 段版本 < ai-workflow-skills 模板版本 → 提示替换全局模板段
- **路由单一源**：按 skill 名路由；流程定义以本段 + 各 skill 为准，其它调度文件不重复定义管道

### 分支模型（共享文档 vs 需求专属）

- **主分支 main = 共享文档 + 发布稳定线**（PRD/原型/共识/规则索引/团队配置，单一事实源；发布打 tag）
- **feature 分支 = 需求专属**（`feature/<需求标识>`：代码 + 契约/设计/记录/QA；需求标识隔离，合并不冲突）；需求不做→分支留着，下次继续
- **fix/hotfix 分支**：`fix/<ticket-key>` 从目标环境发布基线拉出（优先该环境版本 tag，无 tag 用部署 commit/构建号）；`hotfix` 按通用 hotfix 流程（`phper666-teamflow-bugfix/references/hotfix-flow.md`）：默认一 ticket 一 hotfix，从环境当前 tag/commit（后续从上一 hotfix 分支/tag）拉 `hotfix/<base_tag>-hotfix.<X>`（带 `hotfix/` 前缀），打 tag/push 需显式确认（凭证就绪时 AI 可直接执行，失败先查 GPG/remote 配置）、构建/发布验证人工执行后合回开发主干；均由 `phper666-teamflow-bugfix` 管理，通用 PR 合回 main（如启用 release 维护分支则按团队配置并同步回 main）
- **改共享文档前**先 merge 主分支最新；**固定时序**：共识定稿（主分支直推）→ 开 `feature/<需求标识>` → 契约/设计/记录在 feature 分支生成 → 代码实现 → 完成合并/不做留分支；契约/设计/记录不直接写主分支

### 团队成员与需求负责人（schema v2）

- **成员目录**：文档仓根 `团队成员目录.json`（id/name/team/capabilities/accounts{platform}/status）；`团队配置.md` 的 `roles` 只写成员 id 列表（旧 `{name,account}` 写法报 `LEGACY_TEAM_CONFIG`）。
- **需求负责人**：`inputs/<slug>.json` schema 2 必填 `owners`（pm/be/fe/qa → 成员 id 或 id 数组）；PM=PRD 作者/`accepted_by`；BE/FE/QA 由 AI 读需求 + 角色候选名册**提议**、用户确认后落盘（AI 不自动拍板）。
- **同角色多人**：优先拆成两个 slug；确需同 slug 多人 → `lead`（owners 内 Design 主笔/评审召集/ticket 协调）+ `workstreams`（`{id,name,scope,owners}` 覆盖每位 owner）；一份 Design/契约/QA、一个 `feature/<slug>` 分支；拆票按 `workstream × 角色 × owner` 各 1 张，`apply --sync-assignees` 只改未完成 ticket。
- **跨团队**：同项目跨组=同需求多 owner/workstreams；跨项目/跨服务=主需求 A + 对方业务子需求 B（B `parent` 回链 A，A `cross_team` 引用 B；边界契约归提供方一份；A 的 Done 含 B 验收）；共享 PRD 按 `kind: shared + business + sections` 切片，不复制 PRD。
- **Bug 指派**：QA 提单 → AI 预判归属+候选 → QA/负责人确认 → 按 `accounts[platform]` assign；离职（`status=left`）拦截新分配，`workflow_config.py validate/impact` 列引用清单，人工替换不自动顶替。

### PR 合并模式（feature → 主分支，走 PR）

feature 分支完成 → 交付就绪核验通过（ticket 保持 Verify）→ `merge-readiness.py` + slug gate → 提 PR 合主分支（`phper666-git-pr` 自动按合并模式走流程；三模式区别只在 merge 按钮谁按）：
- **full（全自主）**：AI 提 PR → 合并 gate → AI 自己 merge → 清理分支（合并后 QA/staging 上线验收再移 Done）
- **semi（半自主）**：AI 提 PR → 等人工 approve → merge（AI/人工按）→ AI 检测合并
- **manual（人工）**：AI 提 PR → 人工全权 merge → AI 检测合并

**检测合并**：semi/manual 必须（merge 非 AI 自做，AI 无法自知结果）：按 PR 适配器查 status（`state=merged` = 已合并）或 `git branch --merged origin/main`（本地启发式，非权威）；full 不需要。**配置两级**（`团队配置.md` 合并模式表）：需求级覆盖 > 项目级默认；切换=改配置一行，不改 skill 代码。

### 需求标识唯一性 = 合并 Gate（强制）

feature 分支合并到主分支时，**主分支是唯一事实源**：

1. **检测**：新增文档名是否与主分支已有 slug 冲突（需求标识唯一性）
2. **冲突则自动改名**（m1 → m1b）+ 同步改引用 → 再合并

> 检测放在**合并时**而非生成前：生成前有竞态窗口（检查到提交之间别人占用），合并时主分支无竞态。

### 实现前置 Gate（Design Review + 契约冻结 → 实现之间，强制）

进入实现管道前必须完成，**缺一项不得开始实现/开发**：
1. **判级**：`phper666-teamflow-tech-design` 判级（复杂/常规/安全敏感）+ 一句理由写入实现记录
2. **Design Review + 契约冻结**：所有产品需求必产 `docs/design/<id>-<module>-{prd_slug}-design.md`（复杂/高风险完整版并建议开会、常规精简版；是否开会团队决定并记录）；默认 **Design-first**（评审通过/`frozen` 后收敛冻结契约）；外部接口已固定可用 **Contract-first**；**开发前 Design Review 文档与契约文档必须均 `frozen/已冻结`，缺失/未冻结不得进入实现管道或创建实现子任务**
3. **工程基线三问**：git/脚手架/测试框架逐项核验，缺失先搭（脚手架属判级环节）
4. **核验回查**：交付就绪核验/上线验收的「判级匹配」对照实现复杂度，缺失/明显错判→不通过

### 实现与质量核验（门禁与工具检查分开）

子需求实现按序执行（**工具检查是可选项，不是流程开关**：未配置/未安装/无 runtime 记风险后继续；客户 CI/提交后钩子可用 `scripts/toolchain` 退出码硬卡，本流程不接 CI）：

1. **实现** → `phper666-teamflow-implement-discipline`：复杂需求 TDD 核心路径（非平凡逻辑不得跳过）；按需读 `docs/quality/`（`CQ/CR`）与 lessons（`lessons_tool.py find` 0–3 条）；按 `docs/spec/tools.json` 运行已配置 `lint`/`typecheck`/`code_review`/`security_scan` 并留证，缺工具记“未验证风险”不阻断；配置 `security_scan` 问题不得静默忽略；质量审查可选（单轴/最多 2 轮/只处置 blocker/major/依据引 CQ/CR/L/工具规则）；产出 `docs/records/<id>-record.md`。
2. **交付就绪核验（合并前）** → `phper666-teamflow-story-to-contract`：设计/契约/PRD/UI + QA 用例矩阵就绪（不执行 QA、不写发布结果、不移 Done）；记录 `### 交付就绪核验（合并前）`；通过后运行 `merge-readiness.py` 再走 `phper666-git-pr`；ticket 保持 Verify。
3. **合并后 QA + 上线验收** → PR 合并部署 test/staging：QA 按 `docs/qa/<id>-<slug>-test-cases.md` 执行并写回 PASS/FAIL/BLOCKED+证据；上线验收回写契约“完成记录”（构建/发布证据）与记录 `### 上线验收（合并后）`；仅在用户/产品负责人明确确认后 ticket Verify→Done。
4. **沉淀** → `phper666-teamflow-lesson-deposit`（三硬标准；重复/高风险升级为 `CQ`/`CR`/工具规则/测试，回填 `promoted_to`）。

### 需求分类路由（团队流程入口）

| 类型 | 路由 |
|:--|:--|
| **模糊新需求** | 复杂：`phper666-teamflow-consensus-doc` 需求输入接入/内部需求澄清 → accepted PRD+原型基线（UI 类）→ 建共识（绑输入基线+术语表）；常规：直接建共识 → 拆子需求 →（Design-first）`phper666-teamflow-tech-design` 出 Design Review（契约可先草案）→ frozen → `phper666-teamflow-story-to-contract` 冻结契约/OpenAPI → 实现 → 变更传播 → 沉淀 |
| **接入需求 / 外部 PRD+原型** | `phper666-teamflow-consensus-doc` intake SOP：外部 PRD+原型默认直接落 accepted 当前基线（不重做 PRD/原型），可选先审查输出 `R-xxx`；部分输入补缺、多需求按 slug 拆分；正式 Q-item 仅在共识基线发布后由 `consensus-scan` 创建；所有需求须有 `docs/spec/inputs/<slug>.json`（不兼容无元数据旧路径） |
| **大需求** | `phper666-teamflow-consensus-doc` 拆子需求（§15 附录：子需求清单）+ `phper666-teamflow-tech-design` 模块划分依赖；子需求全过再集成验证 |
| **卡片拆解** | 契约已存在且已冻结 → 按契约产出实现设计（frozen）→ 实现；否则 Design-first 先出 Design Review 评审/frozen → 冻结契约 → 实现管道 → 交付就绪核验 → PR 合并 → 上线验收 |
| **契约/规则变更** | `phper666-teamflow-change-propagation` 检测 + 契约/QA/Design 同步更新 → 重新判级 → 实现管道 |
| **发布环境 BUG 修复**（已部署验证环境 + bug ticket，且为实现 bug） | 一律走 `phper666-teamflow-bugfix`（**不走轻量通道**）：从目标环境发布基线拉 `fix/<ticket-key>` → 复现/TDD/回归 → PR → `patch.x`/`hotfix.X` 人工发版/验证/关单（hotfix 通用流程见 `phper666-teamflow-bugfix/references/hotfix-flow.md`：`hotfix/<base_tag>-hotfix.<X>`，可项目定制）；不强制四件套；规则/契约错误 → Q-item/变更传播，DB schema/migration 或契约/Design 变更先 frozen；命中下方硬条件 → 责任人/架构师确认 + 回滚/验证方案（`security_scan` 已配置必跑），不得静默轻量 |
| **非发布环境小任务/散任务**（开发中/本地 Bug/优化/调研/测试/文档/重构；无共识无契约，且非已部署环境 bug） | **仅限低风险改动，不走全流程**：判级 → 轻量实现（常规直接实现；复杂先技术方案；安全敏感有 `security_scan` 则运行记录，未配置记风险）；最小留痕 = 变更影响说明 + 测试证据 + 回滚说明（提交信息/记录）；规则歧义→升级 Q-item，触 API→变更传播 |
| **不可走轻量通道的硬条件**（非发布环境命中任一 → 必须全流程；发布环境 bug 命中 → 仍走 bugfix 入口并按上条高风险升级；禁止归散任务/小优化） | 鉴权/权限、支付/资金、租户隔离、PII/合规、DB schema/migration、对外/跨模块契约、关键状态机/幂等/事务、外部系统集成；非发布环境按 `tech-design` 判级（至少复杂/安全敏感），契约+Design frozen 后开发 |
| **术语打磨/方案审查** | 共识术语表 + 对照规则编号逐项拷问（内部需求澄清 SOP 兜底） |

### 文档地图

docs/spec/（共识、规则索引、团队配置、可选工具配置 tools.json、变更摘要、变更摘要-<模块>.md）、docs/spec/inputs/<slug>.json（输入元数据）、docs/spec/输入索引.md（由 inputs 生成）、docs/api/（契约）、docs/qa/（QA 验收用例矩阵 TC-xxx）、docs/quality/（代码质量标准 CQ-Sxxx / 审查清单 CR-xxx）、docs/design/（技术方案）、docs/prd/（需求基线）、docs/prototype/（原型基线）、docs/ui/（UI 规范：项目级视觉规范，配色/字体/组件/布局）、docs/lessons/（经验 + INDEX.md：frontmatter 含 ID/模块/受控 tags/keywords/anchors/promoted_to）

### lessons 检索（P0/P1）

- 统一命令：`python3 <skills_root>/phper666-teamflow-lesson-deposit/scripts/lessons_tool.py find --repo . --module <模块> --text "<需求摘要>" [--paths <变更文件>] [--deps <依赖>] --limit 10 --json`；默认合并项目 `docs/lessons/` + 共享 `lesson-deposit/references/shared-lessons/`（`SL-xxxx`；`--no-shared` 只查项目）；键=模块+标签/keywords+代码锚点，需求标识只追溯；读 0–3 条 active，记 `参考 lessons: L-xxxx/SL-xxxx` / `lessons_checked: 0`；`promoted_to` 非空优先读目标 CR/CQ/工具规则/测试。
- 消费阶段：P0=`implement-discipline`/`tech-design`/`story-to-contract`；P1=`consensus-doc` Phase 0/1、`change-propagation`、`consensus-scan` 去重；git 操作类不读。增改后跑 `lessons_tool.py index --repo .` 与 `lint --repo .`（索引 `docs/lessons/INDEX.md`）；受控 tags/别名在 `references/lessons-config.json`，项目可加 `docs/lessons/lessons-config.json`。

### 需求上下文清单（按需加载，防上下文爆炸）

项目大时**不全量扫**：按需求标识只读相关上下文；项目概览/分析阶段先读概览/索引/摘要/配置类小文件（`AGENTS.md`、`团队配置.md`、索引/变更/状态），详情按需 glob。

1. `AGENTS.md` 导航段（项目入口必读） 2. `团队配置.md`（合并模式/角色/载体） 3. 需求共识 `共识-<模块>-<需求标识>.md`（只读当前态，历史看变更摘要） 4. 需求契约 `*<需求标识>*` 5. 相关规则（规则索引 CON-R-<需求标识>*） 6. 相关模块共识（跨模块才读）。

**加载纪律**：分层读取（先摘要/索引，再 grep/ctx_search 定位具体章节），**不全量大文档**；共识只读当前态；完成需求后不沉淀无关历史。需求标识=PRD slug（复杂）/需求 slug（常规）。

### 文档目录政策（禁止重构）

- **目录是装饰层，禁止扫目录导航**：靠规则编号（CON-Rxxx）+固定路径+规则索引+变更摘要+本导航段，不靠 `ls`；文件多不是问题，不要按模块/期拆目录。
- **分组视图在文件名前缀**：期前缀（S1/B1）+需求标识（`{platform}-s1-m1-api-contract.md`；复杂=PRD slug，常规=需求 slug）已编码模块/期/需求，glob 即分组（`ls docs/api/*m1*`）。
- **升级触发器**：仅单目录 >3k–5k 文件或全量 glob 打爆上下文才局部升级（模块顶层→按期）；升级前过「幂等性+硬编码路径+分发模板兼容」三问，不移动存量。
- **变更摘要滚动**：`docs/spec/变更摘要-<模块>.md` >100 条或跨年 → `git mv` 为 `变更摘要-<模块>-<年份>.md`；指针永远指向当前文件（`变更摘要.md` 永小不轮转）。

### git 工具优先级（默认强制）

- **commit** → `phper666-git-commit`（Conventional Commits+拆分建议+lint/test 前置）；**worktree** → `phper666-git-worktree`（多需求并行，一需求一 worktree，绑定 `feature/<需求标识>`）；**rollback** → `phper666-git-rollback`（已合并主分支改动 revert 不 reset；reset 仅限本地未推送；回滚前备份+双重确认）；**PR 合并** → `phper666-git-pr`（按团队配置 full/semi/manual + 合并前 merge-readiness 与 slug gate）；**冲突解决** → `phper666-git-resolve-conflicts`（merge/rebase/cherry-pick/revert：读意图、保留双方或记录取舍、跑检查、完成操作）。
- **commit ↔ ticket 强关联**：接入 workflow 的需求分支（feature/fix/hotfix，且存在 `docs/spec/inputs/<slug>.json` 的 `ticket` 映射时）每个 commit/PR 必须含 `Refs: <ticket.url>`（local-file 用 canonical_ref）；`short_id` 仅用于分支/文件名；产品 ticket 禁止 `Closes/Fixes/Resolves`（合并后验收才 Done）；`scripts/commit_ticket_check.py` + commit-msg/pre-commit hooks/CI 校验；非需求分支（如 main 共享文档）与无 inputs 映射的独立 bugfix 分支跳过校验。
- 其他第三方 git skill（commitizen/其他 commit 风格/worktree/rollback/PR 类）保留但不默认触发，仅用户显式指定；用户显式指定某 skill（如 `/caveman-commit`）→ 尊重选择，不覆盖。
- **冲突双保险**：本优先级（AGENTS 层）+各 skill description 声明；同类冲突见 install.sh 提示。

### 通用编码纪律（团队所有项目适用）

- **改代码边界（手术式修改）**：只碰必须碰的，不顺手重构/改格式/改相邻代码；清理**自己改动产生**的孤儿（import/变量/函数），不删既有死代码（除非用户要求）；每行改动可追溯到用户请求
- **最小改动**：不投机、不加未请求的功能/抽象/配置；标准库优先，一行够不写五十行
- **路由与测试**：不要先问用户"要不要走 spec/全流程"——按需求分类路由自动判断；非平凡逻辑（分支/循环/解析器/资金/安全路径）必须 TDD，不得跳过
- **并行判断（通用）**：收到任务先答 3 问：可拆 ≥2 个独立子任务？子任务是否修改同一文件？不冲突 → 并行（平台支持并行工具/子 agent 时，同一轮并行发起、完成后统一收口；不支持则顺序执行）。不要分析过度；反模式：串行等 A 完成再发 B / 先发 A 等结果再发 B。

### 品味与设计决策（非平凡实现）

实现功能/改动时，遇到**用户提示词、契约或设计文档未规定**且存在 ≥2 个合理选项的设计/品味决策（含字段/接口命名、默认值、文案、交互、视觉、错误处理、架构取舍等），当场记下：`决策｜备选｜理由一句话`。禁止事后补编未真正权衡过的备选。
- **触发**：有上述未规定的真实取舍即触发（不要求重大架构）；仅机械改动、单行修复、纯重构、仓库/规范已有明确约定时省略，不凑数。
- **落点**：有既有实现记录（`docs/records/*-record.md`，沿用其 id/slug 命名，不另建文件）时写入其中（对应 Design Review 已有的不重复）；**最终回复必须在收尾三分区之前**单列 `**品味/设计决策**` 小节。
- **输出上限**：该小节最多列最重要的 ≤3 条，每条一行：`- 决策：<选了什么>｜备选：<其他选项>｜理由：<一句话>`；没有则整节省略，不写「无」。

<!-- team-workflow:end v36 -->
