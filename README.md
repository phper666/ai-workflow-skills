# AI 研发工作流 Skills 仓库

团队 AI 研发工作流（共识 → 扫描 → 契约 → 判级/Design Review → 实现纪律 → 交付就绪核验 → PR 合并 → QA/上线验收 → 变更传播 → 沉淀）的 skill 源码与分发仓库；另含 5 个 git 工具 skill。共 **15 个 skill**（10 个 teamflow + 5 个 git）。

> 持续优化中：流程规则随实践迭代（发布见 [CHANGELOG](CHANGELOG.md)；全局模板版本见 `core/templates/AGENTS.global.md` 的 `team-workflow` 段）。
> 流程可视化：[流程总览（GitHub Pages）](https://phper666.github.io/ai-workflow-skills/ai-team-workflow.html) · [全部支持场景流程图（SVG，六面板）](docs/ai-workflow-scenarios.svg) · [离线 HTML 查看器](docs/ai-workflow-scenarios.html)

## 文档导航

| 分类 | 文档 |
|:--|:--|
| 流程 | [流程总览](docs/process/README.md) · [全部支持场景流程图](docs/ai-workflow-scenarios.svg) · [离线 HTML 查看器](docs/ai-workflow-scenarios.html) |
| 上手 | [快速上手](docs/快速上手.md) · [自定义命令](docs/自定义命令.md) · [角色使用手册](docs/团队AI研发工作流-角色使用手册.md) |
| 规格 | [Skill 规格](docs/团队AI研发工作流-Skill规格文档.md) · [配置说明](docs/团队AI研发工作流-配置说明.md) · [落地启动](docs/团队AI研发工作流-落地启动文档.md) |
| 其他 | [平台支持](docs/platform-support.md) · [AI agent 配置建议](docs/团队AI研发工作流-AI%20agent%20配置建议.md) · [CHANGELOG](CHANGELOG.md) |

## 快速开始（10 分钟）

1. 安装（推荐按版本锁定）：

   ```bash
   curl -fsSL https://raw.githubusercontent.com/phper666/ai-workflow-skills/v1.14.1/install.sh | bash -s -- --ref v1.14.1
   ```

   - 也可 clone 后运行 `bash install.sh --ref v1.14.1`（省略 `--ref` 跟随 main）。
   - 指定平台或卸载：`bash install.sh --platform pi` / `bash install.sh --platform opencode --uninstall`。
   - 安装同时会装自定义命令 `/workflow-join`、`/workflow-create-ticket-story`、`/workflow-create-ticket-task`、`/workflow-create-ticket-bug`、`/workflow-create-qitem`、`/workflow-status`、`/workflow-resume`（输入 `/` 可见；WorkBuddy 桌面端重启后生效；描述与用法见 [自定义命令](docs/自定义命令.md)）。
2. 在业务项目里对 AI 说：**「给这个项目接入研发工作流」**（`phper666-teamflow-workflow-setup`，接入一次）。
3. 跟着 [快速上手](docs/快速上手.md) 跑通第一个需求，或对 AI 说 **「带我跑一遍快速上手」**。

> **运行前置**：确定性脚本统一 **Python 3.10+（仅标准库，无第三方依赖）**；Node.js / Bun 不是 workflow 前置，仅在项目自身需要时安装。先跑 `bash scripts/ensure-python.sh --check`；缺失时按提示安装，禁止未询问自动安装。脚本 wrapper 经 `scripts/run-python.sh` 做前置检查。

## 需求接入与开发主流程

产品可以保留自己的 PRD/原型工具（Figma、墨刀、文档平台等），只需发链接/文件并确认；AI 在仓库内保存**一份当前 accepted 基线**，不重做外部 PRD/原型、不堆历史快照。

```text
外部 PRD + 原型 ──┬─ 直接接入（默认）──────────────┐
                   ├─ 先审查再接入（R-xxx）─────────┤
                   └─ 只有 PRD / 只有原型（补缺）───┤
纯模糊想法 ──────── 内部需求澄清（PRD + 基线原型）──┤
                                                   v
                                      accepted 当前基线
                        docs/spec/inputs/<slug>.json
                        docs/prd/<首次日期>-<slug>-prd.md
                        docs/prototype/<首次日期>-<slug>-prototype/（UI 类）
                                                   |
                                                   v
            共识草稿 -> 发布基线 -> consensus-scan -> 正式 Q-item -> Gate A
                                                   |
                                                   v
  Design Review -> 契约 -> 实现 -> 交付就绪核验 -> PR 合并 -> QA/上线验收 -> 变更传播/沉淀
```

**样例**

- 产品直接接入：`接入需求：订单取消，PRD：<链接>，原型：<链接>` → 确认基线 → 生成共识 → 发布基线 → 扫描/正式 Q-item → Gate A。
- 先审查再接入：`先审查 PRD 和原型，再建共识` → `R-xxx` 问题清单（不存旧快照）→ 产品修改/回答 → 接受当前基线 → 共识主线。
- 只有想法：`我只有一个想法，帮我梳理成 PRD 和原型，再建共识` → 内部决策树澄清 → PRD + 基线原型 → 共识主线。
- 阶段边界：审查问题用 `R-xxx`，共识草稿未决项用 `U-xxx`，正式 `Q-xxx` 只在共识基线发布后由 `consensus-scan` 创建；项目接入走 `workflow-setup`，不走 intake。

> 详细 SOP 见 `core/skills/phper666-teamflow-consensus-doc/references/需求输入接入.md`。

### 可选增强（Phase 2，不阻断主线）

- **只读来源适配器**：`scripts/intake-source.py` 支持 Figma REST 只读拉取与通用 command adapter（飞书/墨刀/即时设计/其他 PRD/原型平台）；只写 staging，无 token/无权限回退导出文件或截图；配置见 `adapters/source/README.md`。
- **链接刷新/差异检测**：`scripts/intake-source.py status` / `refresh` 只提示 `review_and_accept` 或 `change_propagation`，不覆盖 accepted 基线。
- **内置文档转换**：`scripts/intake-convert.py` 将 PDF/Word(`.docx`/`.doc`)/PPT(`.pptx`)/图片转 staging 的 `prd.md`、`assets/` 或 `prototype/`（DOCX/PPTX 标准库解析；`.doc` 跨平台优先 LibreOffice，回退 antiword/catdoc/textutil；PDF 文本/渲染使用本机 provider；扫描 PDF 自动 OCR 兜底；`.ppt` 不处理）。
- **UI 规范提取辅助**：`scripts/ui-spec-extract.py propose` 从 CSS/HTML/design-tokens 生成建议，并调用 `scripts/ui-vision-extract.py` 对截图做 OCR、精确像素取色、组件识别候选（tesseract + Pillow/numpy/opencv-python 可选 provider）；拒绝直接覆盖 `docs/ui/UI规范.md`，必须人工评审确认后更新。
  - **边界**：截图 OCR/组件候选不能可靠还原生产 HTML（不还原 DOM/间距/字体/交互状态），前端 HTML 实现仍需原始设计/Figma/HTML 导出 + 视觉基线 + 人工/QA 核验；`scripts/ui-html-draft.py` 只生成明确标注 LOW-FIDELITY DRAFT 的线框草稿。

## 契约复核怎么用

`phper666-teamflow-story-to-contract` 会自动加载 `contract-review-sop.md`，正常只需自然语言触发：

| 场景 | 你可以对 AI 说 | 产出 |
|:--|:--|:--|
| 完整标准复核 | `按契约复核 SOP 复核 docs/api/xxx-api-contract.md` | BE 自检 + FE/QA 复核 +（复杂/风险项）独立 BE/架构师复核；findings + verdict |
| FE 视角复核 | `以 FE 角色复核这个契约` / `FE 复核契约` | 联调可用性 findings + `PASS/REJECT` |
| QA 视角复核 | `以 QA 角色复核这个契约` / `QA 复核契约` | 可测试性 findings + QA 用例矩阵 + `PASS/REJECT` |
| 独立 BE/架构师复核 | `请独立 BE/架构师复核这个契约` | 边界/兼容/事务/并发/安全 findings + `PASS/NEEDS_FIX` |
| 第二轮验证 | `按契约复核 SOP 做第 2 轮复核` | 只复核 blocker/major 是否关闭及是否引入新问题 |

> 仅在未接入 skill 的普通聊天中才需要手贴 `contract-review-sop.md` 的 Prompt 模板。

## 包含的 Skills

### 团队研发流程（10 个）

| Skill | 角色 | 一句话 |
|:------|:-----|:-------|
| `phper666-teamflow-workflow-setup` | 初始化者 | 接入：目录/质量基线、模板按需读、规则索引、Q-items 载体、角色与 AGENTS.md 导航 |
| `phper666-teamflow-consensus-doc` | PM | 需求输入接入（外部 PRD/原型、可选 R-xxx 审查、内部澄清、多需求）+ 共识生命周期：建文档 → 发布基线 → 评审检查（Gate A）→ 拆解子需求 |
| `phper666-teamflow-consensus-scan` | BE·FE·QA·PM | 三角色扫描（覆盖清单/证据/merge/adjudicate）+ 待确认项创建/闭环 + 规则升级 |
| `phper666-teamflow-story-to-contract` | BE（FE/QA 复核） | 契约生成/幂等更新/复核/澄清/子任务创建/交付就绪核验/上线验收 |
| `phper666-teamflow-change-propagation` | AI+责任人 | 变更传播：变更摘要 → 影响定位 → 分级处理 → 影响清单 → 待复核闭环 |
| `phper666-teamflow-tech-design` | 实现角色 | Design Review：所有产品需求必产方案（常规精简/复杂完整）；判级 + 工程基线三问 |
| `phper666-teamflow-implement-discipline` | 实现角色 | 实现纪律：TDD/测试；按需读质量基线与 lessons；可选工具检查（缺工具记风险不阻断） |
| `phper666-teamflow-lesson-deposit` | 实现角色 | 经验沉淀：三硬标准 + frontmatter/索引 + 引用计数（90 天无引用归档） |
| `phper666-teamflow-project-overview` | 全体 | 项目概览：先概览后详情，读索引/摘要定位进度，防上下文爆炸 |
| `phper666-teamflow-bugfix` | BE/FE/QA | 发布环境 BUG 修复独立支线：fix / 通用 hotfix（`hotfix/<base_tag>-hotfix.<X>`）→ 复现/TDD/回归 → PR → 版本 tag（人工发版；支持 `docs/spec/flows/bugfix.md` 项目定制） |

### Git 工具（5 个）

| Skill | 一句话 |
|:------|:-------|
| `phper666-git-commit` | Conventional Commits + 拆分建议 + lint/test 前置 |
| `phper666-git-worktree` | 一个需求一个 worktree，绑定 `feature/<需求标识>` |
| `phper666-git-rollback` | 合并后撤销必须 revert；reset --hard 仅限本地未推送；双重确认 |
| `phper666-git-pr` | PR 合并流程（full/semi/manual 三模式）+ 合并 gate + 清理分支 |
| `phper666-git-resolve-conflicts` | merge/rebase/cherry-pick/revert 冲突解决：读 base/双方意图 → 分类解决 → 验证 → 完成操作 |

## 运行与扩展

- **共享扫描规则库**：经验升级后提交 `core/skills/phper666-teamflow-consensus-scan/references/扫描规则库.md`，团队 pull 即同步。
- **PM 载体适配**（6 类 + local-file 兜底）：Jira、TAPD、飞书任务、GitHub Issues、Linear、OpenProject；接口与新增方式见 `adapters/carrier/README.md`。
- **平台适配**：`adapters/platform/` + `platforms/<name>/manifest.yml`（27 平台，支持等级与证据见 [平台支持](docs/platform-support.md)）。
- **安装器**：链接 15 个 skill 到 canonical `~/.agents/skills/` → 将全局 `team-workflow` 段幂等写入 `~/.agents/AGENTS.md` → 冲突检测 → 内置 `scripts/agents-sync --fix` 镜像各平台。
  - 可覆盖 `AGENTS_FILE`、`AGENTS_SKILLS_DIR`、`AGENTS_SYNC_BIN`、`SKILLS_DIR`、`REPO_URL`、`SKILLS_SRC_DIR`；`AGENTS_SYNC_BIN=none` 可回退 legacy。
  - AI 直接安装：clone 仓库后用 agent 打开说「安装」（执行 `bash install.sh`）；手动管理用内置 `scripts/agents-sync`（canonical `~/.agents/skills/` + 平台 symlink，规则 canonical `~/.agents/AGENTS.md`）。
- **自定义命令**：源文件单源 `adapters/commands/<name>.md`，命名统一 `workflow-` 前缀（当前 `/workflow-join`、`/workflow-create-ticket-story`、`/workflow-create-ticket-task`、`/workflow-create-ticket-bug`、`/workflow-create-qitem`、`/workflow-status`、`/workflow-resume`；描述与用法见 [自定义命令](docs/自定义命令.md)）。
  - `scripts/install_commands.py` 按平台 `commands_dir` / `commands_format` 渲染安装（markdown 软链 / 纯 Markdown / Continue prompt / Gemini TOML），`install.sh` 自动安装与卸载。
  - 16 个平台有原生命令（含 opencode / claude-code / codex `/prompts:workflow-join` / WorkBuddy / CodeBuddy 等），其余 12 个平台用自然语言「加入团队研发流程」触发；完整表见 `adapters/platform/README.md`。
- **`.gitignore` 规范**：接入/`join` 时由 `layout_setup.py` 在文档仓与代码仓维护受管段（v6：`.workflow/` 本机指针与证据、本机 AI/编辑器/IDE 目录、`.DS_Store` 等 OS 杂项）；共享事实（`docs/**`、`_index/`、`docs/development/*-development-conventions.md`、`AGENTS.md`）必须入库；不覆盖原有规则。详见 [配置说明](docs/团队AI研发工作流-配置说明.md)「`.gitignore` 规范」。

## 接入后的项目产物

**命名规范**：需求标识 `{prd_slug}`（复杂需求 = PRD 文件名 slug，常规需求 = 需求 slug）；api/design/records/lessons 命名必带。规则编号 `CON-R-{需求标识}-{序号}` 起（存量 `CON-R001` 兼容），QA 用例 `docs/qa/<id>-<slug>-test-cases.md`。

| 目录 | 内容 |
|:--|:--|
| `docs/spec/` | 团队配置、规则索引、**15 节骨架**共识文档、变更摘要（L1/L2/L3）、影响清单、可选 `tools.json`、`inputs/<slug>.json` 输入元数据 + `输入索引.md`、local-file q-items/tickets |
| `docs/api/` | 契约双文件：叙事 `{platform}-{item}-{prd_slug}-api-contract.md` + `-openapi.yaml`（字段结构单一事实源；状态草案/待评审/已冻结） |
| `docs/design/` | Design Review 技术方案 `docs/design/<id>-<module>-{prd_slug}-design.md`（所有产品需求必产，draft→frozen） |
| `docs/prd/` · `docs/prototype/` · `docs/ui/` | accepted 需求/原型基线（与 `docs/spec/inputs/<slug>.json` 绑定）、项目级 UI 规范 |
| `docs/quality/` · `docs/qa/` · `docs/records/` · `docs/lessons/` | CQ/CR 质量基线、QA 用例矩阵、实现/核验记录、经验沉淀 |
| BE/FE 代码仓 `docs/development/` | `backend/frontend-development-conventions.md`（Phase 0.9 落到各自代码仓，不复制进共享 docs 仓） |

### 仓库布局

- **A 独立文档仓 + BE/FE 代码仓**：远程代码仓 URL 需用户确认后 clone；本机路径写 docs 仓 `.workflow/local-repos.json` 不入库，解析用 `layout_setup.py where`。
- **B 文档放 BE 代码仓 + FE 独立仓**。
- **C 单项目仓**。
- **多业务共享文档仓（布局 A）**：仓根 `workflow.config.json` 做业务路由/元信息，各业务 `<docs_root>/docs/spec/团队配置.md` 为唯一载体源；脚本统一 `--scope <business>`。
- **新电脑/新开发切入**：`/workflow-join`（16 个平台原生斜杠命令，含 WorkBuddy / CodeBuddy；其余平台说「加入团队研发流程」或输入 `/workflow-join` 同样触发）。
  - 调用 `layout_setup.py join`，写本机路径指针并补代码仓 `docs/development/` 开发规范与 `AGENTS.md` 文档仓指针；缺失 remote 登记时补写 remote，不重跑接入。
  - 缺信息逐项询问；代码仓可给本机目录或 remote URL，确认后 clone。完整说明见 [Skill 规格](docs/团队AI研发工作流-Skill规格文档.md)。

## git 工具与 PR 合并

五个 git skill 固化团队分支模型（`feature/<需求标识>`、`fix/<ticket-key>`、`hotfix/<base_tag>-hotfix.<X>`，多 ticket 可切 `hotfix/<ticket-key>`）；用户明确指定其它同类 skill 时尊重选择，否则默认本仓库五件套。

| Skill | 规则 |
|:--|:--|
| **commit** | Conventional Commits + 多逻辑 diff 拆分建议 + lint/test 前置 |
| **worktree** | 一需求一工作区；收尾回 main，ticket 验收后按三重门清理 |
| **rollback** | 先看清、备份、双重确认；合并过的改动 `git revert`，不 `reset` |
| **pr 合并模式** | `full`（AI 提 PR + AI merge）/ `semi`（等人工 approve + 检测合并）/ `manual`（人工 merge + AI 检测合并）；配置两级（需求级覆盖 > 项目级默认）。合并前做需求标识唯一性 gate（冲突自动改名并同步引用）。`install.sh` 安装时做 git 同类 skill 冲突检测提示（不阻断） |
| **resolve-conflicts** | merge/rebase/cherry-pick/revert 冲突按 base/ours/theirs 与提交意图解决；机械冲突自动处理，语义冲突保留双方意图或按目标取舍并记录；跑检查后按操作类型收尾，不默认 `--abort` |

详细规则见 [配置说明](docs/团队AI研发工作流-配置说明.md) 与各 `core/skills/phper666-git-*/SKILL.md`。

## 维护约定

- **单一源**：本仓库是 15 个 skill 的唯一源码位置（`core/skills/`）；平台侧只放 symlink。模板按需读 `core/templates/` / skill `references/`，不复制到项目（Phase 0.9 开发规范与质量基线 seed 除外）。
- **确定性校验**：`scripts/validate/validate-{consensus,contract,design,record,change,scope,intake}.sh` + `scripts/validate-docs-consistency.py` + `scripts/intake-index.py` + Phase 2 可选 `scripts/intake-source.py` / `scripts/ui-spec-extract.py`；辅助脚本 `scripts/workflow-check.py`、`scripts/merge-readiness.py`、`scripts/validate-workflow-consistency.py`、`scripts/workflow-metrics.py`、`scripts/pr-slug-gate.py`、`scripts/workflow_config.py`、`scripts/ticket_ai.py`、`scripts/workflow-index.py`（均支持方案 A `--scope <business>`；shell wrapper 经 `run-python.sh`）；`qitem_local.py` 处理 local-file Q-item。详见 `scripts/validate/README.md`。
- **验证基线**：
  - 触发 eval：41 条覆盖 15 个 skill。2026-12-25 有效 39/39（全量 38/39 + `consensus-intake-005` 修正负向提示后单条重跑 PASS）；2026-12-28 新增 `git-resolve-conflicts-001/002` 单跑 live 2/2 PASS（`evals/trigger-eval/results/opencode-intake-20261225*.json`）。
  - 行为场景：2026-12-29 全量 37/37 PASS、327/327 断言（`evals/workflow-behavior/results/baseline-20261229.json`，模型 `opencode-go-api-key-56/deepseek-v4.1-flash`，3 workers；含 5 条真实文档/截图/模式 A-E + 扫描 PDF OCR + refresh adapter + 模式 C 只有原型 + workflow-setup ask/missing-repo + git-resolve-conflicts）；历史 2026-12-25 行为基线 33/33（292/292 断言，`baseline-20261225.json`）保留作历史记录。
  - 历史基线与说明见 `evals/README.md` 与 [流程总览](docs/process/README.md)。大改动/发布跑全量，小改跑静态检查与相关 eval。
- **配套文档**：`docs/快速上手.md`、`docs/团队AI研发工作流-落地启动文档.md`、`docs/团队AI研发工作流-Skill规格文档.md`、`docs/团队AI研发工作流-角色使用手册.md`、`docs/团队AI研发工作流-配置说明.md`、`docs/platform-support.md` 对应实际文件见上方文档导航。

## 设计来源与流程映射

核心流程（共识 → 扫描 → 契约 → Design Review → 实现纪律 → 交付就绪核验 → PR 合并 → QA/上线验收 → 变更传播 → 沉淀）沉淀自与一线开发者的交流实践。流程中的 `前置0 需求接入/探索` 由 `consensus-doc` 负责：外部 PRD/原型接入（可选 `R-xxx` 审查）；无输入时内部澄清 → accepted PRD/原型基线（UI 类）；再由 `consensus-doc` 建共识。

部分工具规则参考了公开实践：

- **DeepSeek Harness**（`dsh-pre-push-checks`）：push 前最小相关检查、修复后再 push、禁止 raw force / 使用 `--force-with-lease`、PR 后查 CI（`git-pr` 第零步）。
- **ZCF**（git 工具 skills）：提交拆分、worktree、回滚安全护栏（revert / 备份 / 禁 force）。
- **ub-mode**：实现原则（先减后加、先跑通再做好、攻击前提、根因修复）。

```text
前置0 需求接入/探索 → 1 建共识 → 2 发布基线 → 3 扫描 → 4 PM闭环 → 5 Gate A评审 → 6 拆解
→ Design Review 技术方案（所有产品需求必产；draft → frozen）
→ 7 契约（Design-first：文档 frozen 后收敛；Contract-first 可选）→ 8 Gate B复核 → 9 澄清
→ 实现前置 Gate（Design Review 与契约均 frozen）→ 实现纪律 → 交付就绪核验（ticket 保持 Verify）→ merge-readiness + PR 合并 → QA/test/staging 上线验收 → 变更传播 → 沉淀
```

流程主线：共识 → 扫描 → 契约 → Design Review → 实现纪律 → 交付就绪核验 → PR 合并 → QA/上线验收 → 变更传播 → 沉淀；完整规则与门禁以全局 AGENTS `team-workflow` 段及 [Skill 规格](docs/团队AI研发工作流-Skill规格文档.md) 为准。
