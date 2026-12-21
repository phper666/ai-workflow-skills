<!-- team-workflow:begin v25 -->
## 团队 AI 研发工作流（已接入）

> 本段由 ai-workflow-skills 模板生成（templates/AGENTS.global.md），单一事实源，勿手动编辑正文。
> 更新：`git pull` ai-workflow-skills → 重新加载本段（版本号随模板 bump）。

### 工作流导航（按需求触发对应 skill）

- 建立/更新共识文档 → phper666-teamflow-consensus-doc
- 扫描共识 / 处理待确认项 → phper666-teamflow-consensus-scan
- 生成/更新/复核契约 → phper666-teamflow-story-to-contract
- 技术方案（判级/工程基线）→ phper666-teamflow-tech-design
- 实现纪律（TDD；可选工具检查/质量审查，缺工具不阻断）→ phper666-teamflow-implement-discipline
- staging BUG 修复 / patch.x 版本 → phper666-teamflow-bugfix
- 经验沉淀 → phper666-teamflow-lesson-deposit
- 共识规则变更传播 → phper666-teamflow-change-propagation
- 项目接入/更新 → phper666-teamflow-workflow-setup

### Skill 加载与路由纪律（触发前必读）

- 当用户请求匹配任一已列出 skill 的描述时，必须先用平台提供的 skill 加载工具加载最匹配的 skill（如 Skill 工具 / 读取 `SKILL.md`），再回答或执行；不得未加载就回复空仓库/无法处理/凭记忆作答。
- 多个 skill 描述相似或请求同时匹配通用工具类 skill（任务/评论/提交/文档等）与团队流程 skill 时，必须加载 `phper666-*` 团队 skill，不要用通用工具类 skill 替代。
- 常见路由（仅作示例，不限于此）：提交代码/写 commit message → `phper666-git-commit`；提 PR/合并/查 PR 是否已合并 → `phper666-git-pr`；并行/工作树 → `phper666-git-worktree`；回滚已合并需求 → `phper666-git-rollback`；给任务/工作项添加评论、写子任务模板 → `phper666-teamflow-story-to-contract`；回答 Q-item、处理 Q-item 文件/扫描评论协议、把结论追加到 description → `phper666-teamflow-consensus-scan`；项目概览/最近改动 → `phper666-teamflow-project-overview`；共识/规则/模板/Q-item 创建 → 对应 `phper666-teamflow-consensus-doc` / `consensus-scan` / `workflow-setup`。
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

- **主分支 = 共享文档**：PRD/原型/共识/规则索引/团队配置——单一事实源，集中维护
- **feature 分支 = 需求专属**：代码 + 契约/设计/记录（`feature/<需求标识>`）——需求标识隔离，合并不冲突
- **需求不做 → feature 分支留着**（代码+文档都不合并），下次做继续，主分支干净
- **改共享文档前** → 先 merge 主分支最新（减少冲突窗口）
- **固定时序**：共识定稿（主分支直推）→ **开 `feature/<需求标识>` 分支** → 契约/设计/记录在 **feature 分支上生成** → 代码实现 → 需求完成合并 / 不做留分支。**契约/设计/记录不直接写主分支**（需求专属，跟代码走分支）

### PR 合并模式（feature → 主分支，走 PR）

feature 分支开发完 → 提 PR 合主分支（phper666-git-pr 自动走对应流程）。三模式按 AI 自主度分档，**区别只在「merge 按钮谁按」**：

- **full（全自主）**：AI 提 PR → 合并 gate → AI 自己 merge → 清理分支
- **semi（半自主）**：AI 提 PR → 等人工 approve → merge（AI 或人工按）→ AI 检测合并
- **manual（人工）**：AI 提 PR → 人工全权 merge → AI 检测合并（继续对话时）

**检测合并是通用能力**（semi + manual 都要，merge 非 AI 自做时 AI 无法自知结果）：按 PR 适配器查询 PR 状态（`state=merged` = 已合并），或 `git branch --merged origin/main`（本地启发式，非权威）。full 不需要（AI 自己合，结果自知）。

**配置两级（团队配置.md 合并模式表）**：需求级覆盖（`项目 | 需求标识 | 模式`）> 项目级默认（`项目 | 默认模式`）。切换模式 = 改团队配置一行，不改 skill 代码。

### 需求标识唯一性 = 合并 Gate（强制）

feature 分支合并到主分支时，**主分支是唯一事实源**：

1. **检测**：新增文档名是否与主分支已有 slug 冲突（需求标识唯一性）
2. **冲突则自动改名**（m1 → m1b）+ 同步改引用 → 再合并

> 检测放在**合并时**而非生成前：生成前有竞态窗口（检查到提交之间别人占用），合并时主分支无竞态。

### 实现前置 Gate（Design Review + 契约冻结 → 实现之间，强制）

进入实现管道前必须完成，**缺一项不得开始实现/开发**：

1. **判级** → 跑 phper666-teamflow-tech-design 判级，结论（复杂/常规/安全敏感）+ 一句理由，写入实现记录
2. **Design Review 文档 + 契约冻结** → 所有产品需求必产 `docs/design/<id>-<module>-design.md` Design Review 文档（复杂/高风险完整版并建议开会，常规/小需求精简版；是否开会团队决定并记录）。默认 **Design-first**：技术评审通过/文档 `frozen` 后，再收敛并冻结契约（FE/QA 复核）；外部接口已固定可用 **Contract-first**（契约先冻结，再产出实现设计）。**开发前 Design Review 文档与契约文档必须均 `frozen/已冻结`；缺失或未冻结 = 不得进入实现管道/创建实现子任务**
3. **工程基线三问** → git/脚手架/测试框架逐项核验；缺失先搭（脚手架搭建属判级环节，不算实现步骤）
4. **核验回查** → 交付核验的「判级匹配」对照实现复杂度，判级缺失或明显错判 → 核验不通过

### 实现与质量核验（流程门禁与工具检查分开）

子需求实现按序执行（**工具检查是可选项，不是流程开关**：未配置/未安装/无 runtime 如实记录风险后继续；客户可在自己 CI/提交后钩子用 `scripts/toolchain` 退出码硬卡，本流程不接 CI）：

1. **实现** → phper666-teamflow-implement-discipline（复杂需求 TDD 核心路径；非平凡逻辑不得跳过；按需读 `docs/quality/` 标准/清单 + 用 `lessons_tool.py find` 按模块+标签/代码锚点读 0–3 条 lessons（需求标识只做来源追溯））
2. **可选工具检查** → `docs/spec/tools.json`（可不存在、可只配部分能力）：有 runtime + 已配置 provider 时运行 `lint`/`typecheck`/`code_review`/`security_scan` 并记证据；未配置/缺工具/无 runtime/异常 → 记录“未验证风险”后继续，不阻断流程；配置了 `security_scan` 的问题不得静默忽略；外部 CI/提交后校验仅备注
3. **质量审查（可选，复杂/安全敏感或项目要求）** → 单轴代码质量审查（不做 Spec 审查），输入 diff + `CQ/CR` + 相关 lessons；finding 必须引用 CQ/CR/L/工具规则；最多 2 轮；只处置 blocker/major
4. **留痕** → 产出 `docs/records/<id>-record.md`（判级结论 + 工具状态/证据 + 质量审查处置 + 测试）
5. **QA 用例执行** → `docs/qa/<id>-<slug>-test-cases.md`（旧 `<id>-test-cases.md` 兼容；QA 契约复核时生成、冻结时定稿）：实现后在集成构建/环境执行，PASS/FAIL/BLOCKED + 证据；失败走 Bug/Q-item→修复→失败用例+回归；QA 准出
6. **交付核验** → phper666-teamflow-story-to-contract 核验模式：设计/契约/PRD/UI + QA 执行 + 工具/质量状态（未配置工具的风险已记录，不阻断 Done）
7. **沉淀** → phper666-teamflow-lesson-deposit（三硬标准过滤；重复/高风险经验升级为 `CQ`/`CR`/工具规则/测试，回填 `promoted_to`）

### 需求分类路由（团队流程入口）

- **模糊新需求** → 复杂：需求探索 → PRD+原型（UI 类）→ phper666-teamflow-consensus-doc 建共识（绑定 PRD/原型 + 术语表）；常规：直接建共识 → 拆子需求 → （Design-first 默认）phper666-teamflow-tech-design 产出 Design Review 文档（契约可先草案）→ 技术评审通过/文档 frozen → phper666-teamflow-story-to-contract 契约/OpenAPI 冻结 → 实现管道 → 变更传播 → 沉淀
- **大需求** → phper666-teamflow-consensus-doc 拆子需求（§14 附录）+ phper666-teamflow-tech-design 模块划分承载依赖；全部子需求核验通过后集成验证
- **卡片拆解** → 契约已存在：若契约已冻结按契约产出实现设计文档（frozen）→ 实现；否则按 Design-first 先产出 Design Review 文档并评审/frozen → 冻结契约 → 实现管道 → 交付核验
- **契约/规则变更** → phper666-teamflow-change-propagation 检测 + 契约/QA/Design 同步更新 → 判级（变更传播后重新判级）→ 实现管道
- **明确小任务 / 散任务类**（Bug/优化/调研/测试/文档/重构，无共识无契约）→ **不走全流程**：判级 → 轻量实现管道（常规直接实现；复杂先技术方案；安全敏感若有配置 security_scan 则运行并记录，未配置记录未验证风险）；平台有专用执行 agent 时按平台映射派发 → **触发条件**：规则歧义 → 升级 Q-item 进共识；触 API → 变更传播更新契约
- **术语打磨/方案审查** → 共识术语表 + 对照规则编号逐项拷问（domain-modeling / grill-with-docs 兜底）

### 文档地图

docs/spec/（共识、规则索引、团队配置、可选工具配置 tools.json、变更摘要、变更摘要-<模块>.md）、docs/api/（契约）、docs/qa/（QA 验收用例矩阵 TC-xxx）、docs/quality/（代码质量标准 CQ-Sxxx / 审查清单 CR-xxx）、docs/design/（技术方案）、docs/prd/（需求）、docs/prototype/（原型）、docs/ui/（UI 规范：项目级视觉规范，配色/字体/组件/布局）、docs/lessons/（经验 + INDEX.md：frontmatter 含 ID/模块/受控 tags/keywords/anchors/promoted_to）

### lessons 检索（P0/P1）

- 统一命令：`python3 <skills_root>/phper666-teamflow-lesson-deposit/scripts/lessons_tool.py find --repo . --module <模块> --text "<需求摘要>" [--paths <变更文件>] [--deps <依赖>] --limit 10 --json`
- 检索默认合并项目 `docs/lessons/` + `lesson-deposit/references/shared-lessons/`（共享 `SL-xxxx`，`scope=shared`；`--no-shared` 只查项目）；检索键 = 模块 + 标签/keywords + 代码锚点；需求标识只做来源追溯（不做检索主键）；只读命中 0–3 条 active，产物记录 `参考 lessons: L-xxxx/SL-xxxx` / `lessons_checked: 0`；`promoted_to` 非空优先读目标 CR/CQ/工具规则/测试
- 消费阶段：P0 = implement-discipline（实现前）/ tech-design（方案前）/ story-to-contract（契约生成、QA 用例、交付核验前）；P1 = consensus-doc Phase 0/1（业务类）、change-propagation、consensus-scan 去重（不要把已解决项再报）；git 操作类不读
- 增改 lesson 后跑 `lessons_tool.py index --repo .` 与 `lint --repo .`（索引 `docs/lessons/INDEX.md`）；受控 tags/别名在 lesson-deposit `references/lessons-config.json`，项目可加 `docs/lessons/lessons-config.json`

### 需求上下文清单（按需加载，防上下文爆炸）

**项目大时不全量扫**——新人/AI 做需求时按「需求标识」按需加载上下文，只读该需求相关，不读无关需求/历史：

- **项目概览 / 分析项目阶段** = 先读「概览 / 索引 / 摘要 / 配置」类小文件（项目导航 AGENTS.md、团队配置、索引/摘要/变更/状态类文件）定位项目状态，不全量扫所有文档；详情按需（做需求时按需求标识 glob 定位）

1. **AGENTS.md 导航段**（本项目入口，必读）
2. **团队配置.md**（合并模式/角色映射/载体）
3. **需求共识** `共识-<模块>-<需求标识>.md`（当前态，不读历史版本——历史在变更摘要）
4. **需求契约** `*<需求标识>*`（glob 定位，如 `ls docs/api/*m1*`）
5. **相关规则**（规则索引 CON-R-<需求标识>*）
6. **相关模块共识**（跨模块时才读）

**加载纪律**：
- 分层读取：先读摘要/索引（小）定位 → 需要详情再读具体文档/章节（grep/ctx_search 定位），**不全量读整份大文档**
- 共识文档只读**当前态**（最新版本），历史演进在变更摘要（按需）
- 完成需求 → 上下文聚焦该需求，不沉淀无关历史到上下文

> 需求标识 = PRD slug（复杂需求）/ 需求 slug（常规需求），见分组视图约定。

### 文档目录政策（禁止重构）

- **目录是装饰层，禁止扫目录导航**：AI 找文档靠规则编号（CON-Rxxx）+ 固定路径 + 规则索引 + 变更摘要 + 本导航段，不靠 `ls` 目录。文件多不是问题，不要提议按模块/期拆目录
- **分组视图在文件名前缀**：期前缀（S1/B1）+ 需求标识（`{platform}-s1-m1-api-contract.md`，复杂需求=PRD slug、常规需求=需求 slug）已编码模块/期/需求，glob 即分组（`ls docs/api/*m1*`）
- **升级触发器**：仅当单目录 > 3k-5k 文件或全量 glob 打爆上下文时，才考虑局部升级（模块顶层 → 模块内按期）；升级前必须过「幂等性 + 硬编码路径 + 分发模板兼容」三问，且不移动存量文件
- **变更摘要滚动归档**：L2 模块文件 `docs/spec/变更摘要-<模块>.md` >100 条 或 跨年 → `git mv` 为 `变更摘要-<模块>-<年份>.md`，指针永远指向当前文件（L1 索引 `变更摘要.md` 永小，不轮转）

### git 工具优先级（默认强制）

- **git commit** → phper666-git-commit（默认强制：Conventional Commits + 拆分建议 + lint/test 前置）
- **git worktree** → phper666-git-worktree（默认强制：多需求并行，一个需求一个 worktree，绑定 feature/<需求标识>）
- **git rollback** → phper666-git-rollback（默认强制：合并过的主分支改动 revert 不 reset，reset 仅限本地未推送，回滚前备份 + 双重确认）
- **git PR 合并** → phper666-git-pr（默认强制：提 PR / 合并需求 / 合并代码到主分支，按团队配置合并模式 full/semi/manual 走流程 + 合并 gate slug 冲突检测）
- **其他第三方 git skill**（commitizen / 其他 commit 风格 / worktree / rollback / PR 类）→ 保留但不默认触发，仅用户显式指定时用
- **用户显式指定某个 skill**（如 `/caveman-commit`）→ 尊重用户选择，不覆盖
- **冲突双保险**：本优先级声明（AGENTS 层）+ 各 skill description 强制声明（skill 层）；检测到同类 skill 冲突见 install.sh 提示

### 通用编码纪律（团队所有项目适用）

- **改代码边界（手术式修改）**：只碰必须碰的，不顺手重构/改格式/改相邻代码；清理**自己改动产生**的孤儿（import/变量/函数），不删既有死代码（除非用户要求）；每行改动可追溯到用户请求
- **最小改动**：不投机、不加未请求的功能/抽象/配置；标准库优先，一行够不写五十行
- **路由与测试**：不要先问用户"要不要走 spec/全流程"——按需求分类路由自动判断；非平凡逻辑（分支/循环/解析器/资金/安全路径）必须 TDD，不得跳过
- **并行判断（通用）**：收到任务先答 3 问：可拆 ≥2 个独立子任务？子任务是否修改同一文件？不冲突 → 并行（平台支持并行工具/子 agent 时，同一轮并行发起、完成后统一收口；不支持则顺序执行）。不要分析过度；反模式：串行等 A 完成再发 B / 先发 A 等结果再发 B。

<!-- team-workflow:end v25 -->
