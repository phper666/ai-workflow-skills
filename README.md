# AI 研发工作流 Skills 仓库

把团队研发流程（共识 → 扫描 → 契约 → Design Review → 实现纪律 → 交付就绪核验 → PR 合并 → QA/上线验收 → 变更传播 → 沉淀）做成 **15 个可安装的 AI skill**：10 个 teamflow + 5 个 git 工具。

- **给人看**：装好 skills，在业务项目里对 AI 说「给这个项目接入研发工作流」即可。
- **给 AI 看**：规则入口在 `AGENTS.md`、`core/templates/AGENTS.global.md` 与各 skill 的 `SKILL.md`。

> 发布记录见 [CHANGELOG](CHANGELOG.md)；全局模板版本见 `core/templates/AGENTS.global.md` 的 `team-workflow` 段。
> 流程可视化：[流程总览（GitHub Pages）](https://phper666.github.io/ai-workflow-skills/ai-team-workflow.html) · [支持场景流程图（SVG）](docs/ai-workflow-scenarios.svg) · [离线 HTML](docs/ai-workflow-scenarios.html)

## 快速开始（10 分钟）

1. 安装（推荐按版本锁定）：

   ```bash
   curl -fsSL https://raw.githubusercontent.com/phper666/ai-workflow-skills/v1.14.1/install.sh | bash -s -- --ref v1.14.1
   ```

   也可 clone 后 `bash install.sh --ref v1.14.1`（省略 `--ref` 跟随 main）；指定平台或卸载：`bash install.sh --platform pi` / `bash install.sh --platform opencode --uninstall`。

2. 重启 AI agent。

3. 在业务项目里对 AI 说：**「给这个项目接入研发工作流」**（`phper666-teamflow-workflow-setup`，接入一次）。

4. 跟 [快速上手](docs/快速上手.md) 跑通第一个需求，或对 AI 说 **「带我跑一遍快速上手」**；想看完整过程可读 [完整流程示例](docs/流程示例-订单取消.md)。

> **运行前置**：确定性脚本统一 **Python 3.10+（仅标准库，无第三方依赖）**；Node.js / Bun 不是 workflow 前置。先跑 `bash scripts/ensure-python.sh --check`；缺失时按提示安装，禁止未询问自动安装。

安装同时会装 7 个自定义命令：`/workflow-join`、`/workflow-create-ticket-story`、`/workflow-create-ticket-task`、`/workflow-create-ticket-bug`、`/workflow-create-qitem`、`/workflow-status`、`/workflow-resume`。输入 `/` 可见（WorkBuddy 桌面端重启后生效）；描述与用法见 [自定义命令](docs/自定义命令.md)。

## 文档导航

| 分类 | 文档 |
|:--|:--|
| 流程 | [流程总览](docs/process/README.md) · [支持场景流程图](docs/ai-workflow-scenarios.svg) · [离线 HTML](docs/ai-workflow-scenarios.html) |
| 上手 | [快速上手](docs/快速上手.md) · [完整流程示例](docs/流程示例-订单取消.md) · [自定义命令](docs/自定义命令.md) · [角色使用手册](docs/团队AI研发工作流-角色使用手册.md) |
| 规格 | [Skill 规格](docs/团队AI研发工作流-Skill规格文档.md) · [配置说明](docs/团队AI研发工作流-配置说明.md) · [落地启动](docs/团队AI研发工作流-落地启动文档.md) |
| 其他 | [平台支持](docs/platform-support.md) · [AI agent 配置建议](docs/团队AI研发工作流-AI%20agent%20配置建议.md) · [CHANGELOG](CHANGELOG.md) |

## 需求接入与开发主流程

产品保留自己的 PRD/原型工具（Figma、墨刀、文档平台等），只需发链接/文件并确认；AI 在仓库内保存**一份 accepted 当前基线**，不重做外部 PRD/原型、不堆历史快照。

```text
需求接入 → 共识草稿 → 发布基线 → 扫描/Q-item → Gate A 评审 → 拆解
        → Design Review 技术方案 → 契约 → 实现 → 交付就绪核验
        → PR 合并 → QA/上线验收 → 变更传播 → 沉淀
```

**入口与边界**

- **产品直接接入**：`接入需求：订单取消，PRD：<链接>，原型：<链接>` → 确认基线 → 共识主线。
- **先审查再接入**：`先审查 PRD 和原型，再建共识` → `R-xxx` 问题清单（不存旧快照）→ 产品修改/回答 → 接受当前基线。
- **只有想法**：`我只有一个想法，帮我梳理成 PRD 和原型，再建共识` → 内部澄清 → PRD + 基线原型。
- **阶段边界**：审查问题用 `R-xxx`，共识草稿未决项用 `U-xxx`，正式 `Q-xxx` 只在共识基线发布后由 `consensus-scan` 创建；项目接入走 `workflow-setup`，不走 intake。

> 详细 SOP 见 `core/skills/phper666-teamflow-consensus-doc/references/需求输入接入.md`。

<details>
<summary>可选增强（Phase 2，不阻断主线）</summary>

- **只读来源适配器**：`scripts/intake-source.py` 支持 Figma REST 只读拉取与通用 command adapter（飞书/墨刀/即时设计/其他 PRD/原型平台）；只写 staging，无 token/无权限回退导出文件或截图；配置见 `adapters/source/README.md`。
- **链接刷新/差异检测**：`scripts/intake-source.py status` / `refresh` 只提示 `review_and_accept` 或 `change_propagation`，不覆盖 accepted 基线。
- **内置文档转换**：`scripts/intake-convert.py` 将 PDF/Word(`.docx`/`.doc`)/PPT(`.pptx`)/图片转 staging 的 `prd.md`、`assets/` 或 `prototype/`；`.doc` 跨平台优先 LibreOffice，回退 antiword/catdoc/textutil；扫描 PDF 自动 OCR；`.ppt` 不处理。
- **UI 规范提取辅助**：`scripts/ui-spec-extract.py propose` + `scripts/ui-vision-extract.py` 生成建议（CSS/HTML/design-tokens + 截图 OCR、取色、组件候选）；拒绝直接覆盖 `docs/ui/UI规范.md`，必须人工评审确认。
- **HTML 边界**：截图 OCR/组件候选不能可靠还原生产 HTML，前端实现仍需原始设计/Figma/HTML 导出 + 视觉基线 + 人工/QA 核验；`scripts/ui-html-draft.py` 只生成标注 LOW-FIDELITY DRAFT 的线框草稿。

</details>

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
| `phper666-teamflow-consensus-doc` | PM | 需求输入接入 + 共识生命周期（建文档 → 发布基线 → Gate A → 拆解子需求） |
| `phper666-teamflow-consensus-scan` | BE·FE·QA·PM | 三角色扫描 + 待确认项创建/闭环 + 规则升级 |
| `phper666-teamflow-story-to-contract` | BE（FE/QA 复核） | 契约生成/更新/复核/澄清/子任务/交付就绪核验/上线验收 |
| `phper666-teamflow-change-propagation` | AI+责任人 | 变更传播：变更摘要 → 影响定位 → 分级处理 → 待复核闭环 |
| `phper666-teamflow-tech-design` | 实现角色 | Design Review（所有产品需求必产）；判级 + 工程基线三问 |
| `phper666-teamflow-implement-discipline` | 实现角色 | 实现纪律：TDD/测试；质量基线与 lessons；可选工具检查 |
| `phper666-teamflow-lesson-deposit` | 实现角色 | 经验沉淀：三硬标准 + 索引 + 引用计数（90 天无引用归档） |
| `phper666-teamflow-project-overview` | 全体 | 项目概览：先概览后详情，读索引/摘要定位进度 |
| `phper666-teamflow-bugfix` | BE/FE/QA | 发布环境 BUG 修复：fix / 通用 hotfix → 复现/TDD/回归 → PR → 版本 tag（支持项目定制） |

### Git 工具（5 个）

| Skill | 一句话 |
|:------|:-------|
| `phper666-git-commit` | Conventional Commits + 拆分建议 + lint/test 前置 |
| `phper666-git-worktree` | 一个需求一个 worktree，绑定 `feature/<需求标识>` |
| `phper666-git-rollback` | 合并后撤销必须 revert；reset --hard 仅限本地未推送；双重确认 |
| `phper666-git-pr` | PR 合并流程（full/semi/manual 三模式）+ 合并 gate + 清理分支 |
| `phper666-git-resolve-conflicts` | merge/rebase/cherry-pick/revert 冲突解决：读意图 → 分类解决 → 验证 → 收尾 |

## 接入后的项目产物

**命名规范**：需求标识 `{prd_slug}`（复杂需求 = PRD 文件名 slug，常规需求 = 需求 slug）；api/design/records/lessons 命名必带。规则编号 `CON-R-{需求标识}-{序号}` 起（存量 `CON-R001` 兼容），QA 用例 `docs/qa/<id>-<slug>-test-cases.md`。

| 目录 | 内容 |
|:--|:--|
| `docs/spec/` | 团队配置、规则索引、**15 节骨架**共识文档、变更摘要（L1/L2/L3）、影响清单、可选 `tools.json`、`inputs/<slug>.json` + `输入索引.md`、local-file q-items/tickets |
| `docs/api/` | 契约双文件：叙事 `{platform}-{item}-{prd_slug}-api-contract.md` + `-openapi.yaml` |
| `docs/design/` | Design Review 技术方案 `docs/design/<id>-<module>-{prd_slug}-design.md`（draft→frozen） |
| `docs/prd/` · `docs/prototype/` · `docs/ui/` | accepted 需求/原型基线（与 `inputs/<slug>.json` 绑定）、项目级 UI 规范 |
| `docs/quality/` · `docs/qa/` · `docs/records/` · `docs/lessons/` | CQ/CR 质量基线、QA 用例矩阵、实现/核验记录、经验沉淀 |
| BE/FE 代码仓 `docs/development/` | `backend/frontend-development-conventions.md`（Phase 0.9 落到各自代码仓，不进共享 docs 仓） |

<details>
<summary>仓库布局与多业务（A/B/C + 新电脑切入）</summary>

- **A 独立文档仓 + BE/FE 代码仓**：远程代码仓 URL 需用户确认后 clone；本机路径写 docs 仓 `.workflow/local-repos.json` 不入库，解析用 `layout_setup.py where`。
- **B 文档放 BE 代码仓 + FE 独立仓**。
- **C 单项目仓**。
- **多业务共享文档仓（布局 A）**：仓根 `workflow.config.json` 做业务路由/元信息，各业务 `<docs_root>/docs/spec/团队配置.md` 为唯一载体源；脚本统一 `--scope <business>`。
- **新电脑/新开发切入**：`/workflow-join`（16 个平台原生斜杠命令，含 WorkBuddy / CodeBuddy；其他平台说「加入团队研发流程」或输入 `/workflow-join`）。
  - 调用 `layout_setup.py join`，写本机路径指针并补代码仓 `docs/development/` 开发规范与 `AGENTS.md` 文档仓指针；缺失 remote 登记时补写 remote，不重跑接入。
  - 缺信息逐项询问；代码仓可给本机目录或远程 URL，确认后 clone。

</details>

## git 工具与 PR 合并

五个 git skill 固化团队分支模型（`feature/<需求标识>`、`fix/<ticket-key>`、`hotfix/<base_tag>-hotfix.<X>`，多 ticket 可切 `hotfix/<ticket-key>`）；用户明确指定其它同类 skill 时尊重选择，否则默认本仓库五件套。

| Skill | 规则 |
|:--|:--|
| **commit** | Conventional Commits + 多逻辑 diff 拆分建议 + lint/test 前置 |
| **worktree** | 一需求一工作区；收尾回 main，ticket 验收后按三重门清理 |
| **rollback** | 先看清、备份、双重确认；合并过的改动 `git revert`，不 `reset` |
| **pr 合并模式** | `full` / `semi` / `manual`；配置两级（需求级覆盖 > 项目级默认）。合并前做需求标识唯一性 gate；`install.sh` 做 git 同类 skill 冲突检测提示（不阻断） |
| **resolve-conflicts** | 按 base/ours/theirs 与提交意图解决；机械冲突自动处理，语义冲突保留双方意图或按目标取舍并记录；不默认 `--abort` |

详细规则见 [配置说明](docs/团队AI研发工作流-配置说明.md) 与各 `core/skills/phper666-git-*/SKILL.md`。

<details>
<summary>运行与扩展（安装器 / 适配器 / 自定义命令 / .gitignore）</summary>

- **共享扫描规则库**：经验升级后提交 `core/skills/phper666-teamflow-consensus-scan/references/扫描规则库.md`，团队 pull 即同步。
- **PM 载体适配**（6 类 + local-file 兜底）：Jira、TAPD、飞书任务、GitHub Issues、Linear、OpenProject；接口见 `adapters/carrier/README.md`。
- **平台适配**：`adapters/platform/` + `platforms/<name>/manifest.yml`（27 平台，见 [平台支持](docs/platform-support.md)）。
- **安装器**：链接 15 个 skill 到 canonical `~/.agents/skills/` → 将全局 `team-workflow` 段幂等写入 `~/.agents/AGENTS.md` → 冲突检测 → `scripts/agents-sync --fix` 镜像各平台。
  - 可覆盖 `AGENTS_FILE`、`AGENTS_SKILLS_DIR`、`AGENTS_SYNC_BIN`、`SKILLS_DIR`、`REPO_URL`、`SKILLS_SRC_DIR`；`AGENTS_SYNC_BIN=none` 可回退 legacy。
  - AI 直接安装：clone 后对 agent 说「安装」（执行 `bash install.sh`）；手动管理用 `scripts/agents-sync`。
- **自定义命令**：源文件单源 `adapters/commands/<name>.md`，`workflow-` 前缀，`scripts/install_commands.py` 按平台渲染安装（16 个平台原生命令，其余 12 个自然语言触发；完整表见 `adapters/platform/README.md`）。
- **`.gitignore` 规范**：接入/`join` 维护受管段（`.workflow/`、AI/编辑器/IDE 目录、OS 杂项）；共享事实（`docs/**`、`_index/`、`AGENTS.md` 等）必须入库；详见 [配置说明](docs/团队AI研发工作流-配置说明.md)「`.gitignore` 规范」。

</details>

<details>
<summary>维护约定与设计来源（仓库开发者）</summary>

- **单一源**：本仓库是 15 个 skill 的唯一源码位置（`core/skills/`）；平台侧只放 symlink。模板按需读 `core/templates/` / skill `references/`，不复制到项目（Phase 0.9 开发规范与质量基线 seed 除外）。
- **确定性校验**：`scripts/validate/validate-{consensus,contract,design,record,change,scope,intake}.sh` + `scripts/validate-docs-consistency.py` + `scripts/intake-index.py` + Phase 2 辅助脚本（均支持方案 A `--scope <business>`）；详见 `scripts/validate/README.md`。
- **验证基线**：触发 eval 41 条覆盖 15 个 skill；行为场景 2026-12-29 全量 37/37 PASS、327/327 断言；结果与历史见 `evals/README.md` 与 [流程总览](docs/process/README.md)。大改动/发布跑全量，小改跑静态检查与相关 eval。
- **配套文档**：`docs/快速上手.md`、`docs/团队AI研发工作流-落地启动文档.md`、`docs/团队AI研发工作流-Skill规格文档.md`、`docs/团队AI研发工作流-角色使用手册.md`、`docs/团队AI研发工作流-配置说明.md`、`docs/platform-support.md` 见上方文档导航。
- **设计来源**：流程沉淀自与一线开发者的交流实践；工具规则参考 DeepSeek Harness（`dsh-pre-push-checks`）、ZCF（git 工具 skills）、ub-mode（先减后加、先跑通再做好、攻击前提、根因修复）。
- **流程映射**：`前置0 需求接入/探索` → 建共识 → 发布基线 → 扫描 → PM 闭环 → Gate A → 拆解 → Design Review → 契约 → Gate B → 澄清 → 实现前置 Gate → 实现纪律 → 交付就绪核验 → merge-readiness + PR 合并 → QA/上线验收 → 变更传播 → 沉淀。完整规则与门禁以全局 AGENTS `team-workflow` 段及 [Skill 规格](docs/团队AI研发工作流-Skill规格文档.md) 为准。

</details>
