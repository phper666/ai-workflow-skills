# AI 研发工作流 Skills 仓库

团队 AI 研发工作流（共识 → 扫描 → 契约 → 判级/Design Review → 实现纪律 → 交付核验 → 变更传播 → 沉淀）的 skill 源码与分发仓库；另含 4 个 git 工具 skill。共 **14 个 skill**（10 个 teamflow + 4 个 git）。

> 持续优化中：流程规则随实践迭代（版本见 `core/templates/AGENTS.global.md` 的 `team-workflow` 段）。
> 流程可视化：[GitHub Pages](https://phper666.github.io/ai-workflow-skills/ai-team-workflow.html)
> 文档导航：[流程总览](docs/process/README.md) · [快速上手](docs/快速上手.md) · [Skill 规格](docs/团队AI研发工作流-Skill规格文档.md) · [角色使用手册](docs/团队AI研发工作流-角色使用手册.md) · [配置说明](docs/团队AI研发工作流-配置说明.md) · [落地启动](docs/团队AI研发工作流-落地启动文档.md) · [平台支持](docs/platform-support.md) · [AI agent 配置建议](docs/团队AI研发工作流-AI%20agent%20配置建议.md)

## 快速开始（10 分钟）

1. 安装（推荐）：
   ```bash
   bash <(curl -fsSL https://raw.githubusercontent.com/phper666/ai-workflow-skills/main/install.sh)
   ```
   也可 clone 后 `bash install.sh`；指定平台/卸载：`bash install.sh --platform pi` / `bash install.sh --platform opencode --uninstall`。
2. 在业务项目里对 AI 说：**「给这个项目接入研发工作流」**（`phper666-teamflow-workflow-setup`，接入一次）。
3. 跟着 [快速上手](docs/快速上手.md) 跑通第一个需求，或对 AI 说 **「带我跑一遍快速上手」**。

> **运行前置**：确定性脚本统一 **Python 3.10+（仅标准库，无第三方依赖）**；Node.js / Bun 不是 workflow 前置，仅在项目自身需要时安装。先跑 `bash scripts/ensure-python.sh --check`；缺失时按提示安装，禁止未询问自动安装。脚本 wrapper 经 `scripts/run-python.sh` 做前置检查。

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

| Skill | 角色 | 一句话 |
|:------|:-----|:-------|
| `phper666-teamflow-workflow-setup` | 初始化者 | 接入：目录/质量基线、模板按需读、规则索引、Q-items 载体、角色与 AGENTS.md 导航 |
| `phper666-teamflow-consensus-doc` | PM | 共识生命周期：建文档 → 发布基线 → 评审检查（Gate A）→ 拆解子需求 |
| `phper666-teamflow-consensus-scan` | BE·FE·QA·PM | 三角色扫描（覆盖清单/证据/merge/adjudicate）+ 待确认项创建/闭环 + 规则升级 |
| `phper666-teamflow-story-to-contract` | BE（FE/QA 复核） | 契约生成/幂等更新/复核/澄清/子任务创建/交付核验（设计/契约/PRD 三层） |
| `phper666-teamflow-change-propagation` | AI+责任人 | 变更传播：变更摘要 → 影响定位 → 分级处理 → 影响清单 → 待复核闭环 |
| `phper666-teamflow-tech-design` | 实现角色 | Design Review：所有产品需求必产方案（常规精简/复杂完整）；判级 + 工程基线三问 |
| `phper666-teamflow-implement-discipline` | 实现角色 | 实现纪律：TDD/测试；按需读质量基线与 lessons；可选工具检查（缺工具记风险不阻断） |
| `phper666-teamflow-lesson-deposit` | 实现角色 | 经验沉淀：三硬标准 + frontmatter/索引 + 引用计数（90 天无引用归档） |
| `phper666-teamflow-project-overview` | 全体 | 项目概览：先概览后详情，读索引/摘要定位进度，防上下文爆炸 |
| `phper666-teamflow-bugfix` | BE/FE/QA | staging BUG 修复独立支线：fix 分支 → 复现/TDD/回归 → PR → patch.x 计算（人工发版） |
| `phper666-git-commit` | 全体 | Conventional Commits + 拆分建议 + lint/test 前置 |
| `phper666-git-worktree` | 全体 | 一个需求一个 worktree，绑定 `feature/<需求标识>` |
| `phper666-git-rollback` | 全体 | 合并后撤销必须 revert；reset --hard 仅限本地未推送；双重确认 |
| `phper666-git-pr` | 全体 | PR 合并流程（full/semi/manual 三模式）+ 合并 gate + 清理分支 |

**运行与扩展**
- 共享扫描规则库：经验升级后提交 `core/skills/phper666-teamflow-consensus-scan/references/扫描规则库.md`，团队 pull 即同步。
- PM 载体适配（6 类 + local-file 兜底）：Jira、TAPD、飞书任务、GitHub Issues、Linear、OpenProject；接口与新增方式见 `adapters/carrier/README.md`。
- 平台适配：`adapters/platform/` + `platforms/<name>/manifest.yml`（27 平台，支持等级与证据见 [平台支持](docs/platform-support.md)）。
- 安装器自动完成：链接 14 个 skill 到 canonical `~/.agents/skills/` → 将全局 `team-workflow` 段幂等写入 `~/.agents/AGENTS.md` → 冲突检测 → 内置 `scripts/agents-sync --fix` 镜像各平台。可覆盖 `AGENTS_FILE`、`AGENTS_SKILLS_DIR`、`AGENTS_SYNC_BIN`、`SKILLS_DIR`、`REPO_URL`、`SKILLS_SRC_DIR`；`AGENTS_SYNC_BIN=none` 可回退 legacy。
- AI 直接安装：clone 仓库后用 agent 打开说「安装」（执行 `bash install.sh`）；手动管理用内置 `scripts/agents-sync`（canonical `~/.agents/skills/` + 平台 symlink，规则 canonical `~/.agents/AGENTS.md`）。

## 接入后的项目产物

- 需求标识 `{prd_slug}`：复杂需求 = PRD 文件名 slug，常规需求 = 需求 slug；api/design/records/lessons 命名必带。规则编号 `CON-R-{需求标识}-{序号}` 起（存量 `CON-R001` 兼容），QA 用例 `docs/qa/<id>-<slug>-test-cases.md`。

| 目录 | 内容 |
|:--|:--|
| `docs/spec/` | 团队配置、规则索引、**15 节骨架**共识文档、变更摘要（L1/L2/L3）、影响清单、可选 `tools.json`、local-file q-items/tickets |
| `docs/api/` | 契约双文件：叙事 `{platform}-{item}-{prd_slug}-api-contract.md` + `-openapi.yaml`（字段结构单一事实源；状态草案/待评审/已冻结） |
| `docs/design/` | Design Review 技术方案 `docs/design/<id>-<module>-{prd_slug}-design.md`（所有产品需求必产，draft→frozen） |
| `docs/prd/` · `docs/prototype/` · `docs/ui/` | 需求、交互原型、项目级 UI 规范 |
| `docs/quality/` · `docs/qa/` · `docs/records/` · `docs/lessons/` | CQ/CR 质量基线、QA 用例矩阵、实现/核验记录、经验沉淀 |
| BE/FE 代码仓 `docs/development/` | `backend/frontend-development-conventions.md`（Phase 0.9 落到各自代码仓，不复制进共享 docs 仓） |

多业务共享文档仓（方案 A）：仓根 `workflow.config.json` 做业务路由/元信息，各业务 `<docs_root>/docs/spec/团队配置.md` 为唯一载体源；脚本统一 `--scope <business>`。完整说明见 [Skill 规格](docs/团队AI研发工作流-Skill规格文档.md)。

## git 工具与 PR 合并

四个 git skill 固化团队分支模型（`feature/<需求标识>`）；用户明确指定其它同类 skill 时尊重选择，否则默认本仓库四件套。

- **commit**：Conventional Commits + 多逻辑 diff 拆分建议 + lint/test 前置。
- **worktree**：一需求一工作区；收尾回 main，ticket 验收后按三重门清理。
- **rollback**：先看清、备份、双重确认；合并过的改动 `git revert`，不 `reset`。
- **pr 合并模式**：`full`（AI 提 PR + AI merge）/ `semi`（等人工 approve + 检测合并）/ `manual`（人工 merge + AI 检测合并）；配置两级（需求级覆盖 > 项目级默认）。合并前做需求标识唯一性 gate（冲突自动改名并同步引用）。`install.sh` 安装时做 git 同类 skill 冲突检测提示（不阻断）。

详细规则见 [配置说明](docs/团队AI研发工作流-配置说明.md) 与各 `core/skills/phper666-git-*/SKILL.md`。

## 维护约定

- **单一源**：本仓库是 14 个 skill 的唯一源码位置（`core/skills/`）；平台侧只放 symlink。模板按需读 `core/templates/` / skill `references/`，不复制到项目（Phase 0.9 开发规范与质量基线 seed 除外）。
- **确定性校验**：`scripts/validate/validate-{consensus,contract,design,record,change,scope}.sh` + `scripts/validate-docs-consistency.py`；辅助脚本 `scripts/workflow-check.py`、`scripts/validate-workflow-consistency.py`、`scripts/workflow-metrics.py`、`scripts/pr-slug-gate.py`、`scripts/workflow_config.py`、`scripts/ticket_ai.py`、`scripts/workflow-index.py`（均支持方案 A `--scope <business>`；shell wrapper 经 `run-python.sh`）；`qitem_local.py` 处理 local-file Q-item。详见 `scripts/validate/README.md`。
- **验证基线**：触发 eval 34 条覆盖全部 14 skill（`opencode-expanded-baseline.json` 34/34）；行为基线 24 场景/225 断言（`baseline-20261224.json` 24/24）；详见 `evals/README.md` 与 [流程总览](docs/process/README.md)。大改动/发布跑全量，小改跑静态检查与相关 eval。
- **配套文档**：`docs/快速上手.md`、`docs/团队AI研发工作流-落地启动文档.md`、`docs/团队AI研发工作流-Skill规格文档.md`、`docs/团队AI研发工作流-角色使用手册.md`、`docs/团队AI研发工作流-配置说明.md`、`docs/platform-support.md` 对应实际文件见上方文档导航。

## 设计来源与流程映射

**核心流程与业务规则来源**：本仓库的共识、扫描、待确认闭环、契约、判级/Design Review、交付核验、变更传播与沉淀等主流程规则，来自与一线开发者的交流实践沉淀；本仓库**不依赖、不安装任何外部 skills**。流程中的 `前置0 需求探索` 是 `consensus-doc` / `tech-design` 内的步骤（探索式提问 → PRD + 原型），**不是独立的 `brainstorming` 阶段**。

**外部实践对照（概念/规则层参考，不是源码、模板或脚本复制）**
- **DeepSeek Harness**：参考 `dsh-pre-push-checks` 的 push 前检查原则，落到 `git-pr` 第零步（最小相关测试、修复后再 push、禁 raw force / 用 `--force-with-lease`、PR 后查 CI）；本地提交 `e93a2ef` 实际新增该规则，`f179c1c` 记录来源。
- **ZCF**：参考其 `git-commit` / `git-worktree` / `git-rollback` 工具规则的组织思路（提交拆分、worktree、revert/备份/禁 force）；本地规则按团队分支模型与命令规范重写，未复制上游文件。PR 合并 `full/semi/manual` 未在当前 ZCF 上游证实，不归因 ZCF。
- **Matt Pocock**：仅对照其公开 `tdd` / `implement` 等概念，未发现直接复制上游文件、模板或脚本；旧版 README / 提交说明中的 `brainstorming → PRD → implement/tdd`、`project-init`、需求探索、工程基线三问、PRD 回验、子需求 DAG、领域术语表等归因，核对上游仓库无对应路径或证据（`brainstorming` 实际来自 `obra/superpowers`），已移除，**不再列为吸收来源**。
- **anthropics/skills**：仅验证思路参考；本地 `evals/` 的 schema、runner 与断言实现均自研，未复制其脚本/模板，也无直接吸收证据。
- **Google Stitch**：仅高层设计系统文档结构灵感；当前 `core/templates/UI规范模板.md` 只有 6 个编号内容章节 + 版本记录（37 行），未发现原文或 9 节内容复制，不再列为已吸收来源。
- **ub-mode**：`core/skills/phper666-teamflow-implement-discipline/SKILL.md:14-19` 明确标注“精简自 ub-mode”的实现原则，提交 `3c8d9a0` 落地；未记录上游 URL/版本/license，来源信息待补，且不构成代码依赖。

```
前置0 需求探索 → 1 建共识 → 2 发布基线 → 3 扫描 → 4 PM闭环 → 5 Gate A评审 → 6 拆解
→ Design Review 技术方案（所有产品需求必产；draft → frozen）
→ 7 契约（Design-first：文档 frozen 后收敛；Contract-first 可选）→ 8 Gate B复核 → 9 澄清
→ 实现前置 Gate（Design Review 与契约均 frozen）→ 实现纪律 → 10 交付核验 → 11 变更传播 → 12 沉淀
```

流程主线：共识 → 扫描 → 契约 → Design Review → 实现纪律 → 交付核验 → 变更传播 → 沉淀；完整规则与门禁以全局 AGENTS `team-workflow` 段及 [Skill 规格](docs/团队AI研发工作流-Skill规格文档.md) 为准。
