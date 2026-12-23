# AI 研发工作流 Skills 仓库

团队 AI 研发工作流（共识 → 扫描 → 待确认闭环 → 契约 → 判级/技术方案 → 实现纪律 → 交付核验 → 变更传播 → 沉淀）的 skill 源码与分发仓库。另含 4 个 git 工具 skill（commit/worktree/rollback/pr），给 AI 固化 git 操作规范。

> 本项目**仍在持续优化**——流程规则随团队实践不断迭代（版本见 `core/templates/AGENTS.global.md` 的 team-workflow 段），Skills 也随新教训/新需求持续演进。欢迎使用、反馈与贡献。

> **流程可视化**：[点此查看工作流总览图](https://phper666.github.io/ai-workflow-skills/ai-team-workflow.html)（GitHub Pages 渲染）

## 快速开始（10 分钟跑通第一个需求）

1. 安装：`bash install.sh`（或见下方平台接入）
2. 项目里对 AI 说："给这个项目接入研发工作流"
3. 跟着 [快速上手](docs/快速上手.md) 跑通第一个需求（也可以对 AI 说"带我跑一遍快速上手"）

> **运行前置**：工作流确定性脚本统一使用 **Python 3.10+（仅标准库、无第三方依赖）**。Node.js / Bun 只在项目自身需要时安装，不是工作流前置；统一用 Python 3 后，使用 workflow 不需要安装 Node/Bun。
>
> 检查/安装：先跑 `bash scripts/ensure-python.sh --check`；缺失/版本过低会输出明确 JSON 提示和安装命令。用户同意后可用 `bash scripts/ensure-python.sh --install` 让脚本按系统包管理器安装，或用户自行安装（https://www.python.org/downloads/）。`validate-*.sh` 与其他工作流脚本均已提供 shell wrapper（`workflow-check.sh` / `validate-workflow-consistency.sh` / `workflow-metrics.sh` / `pr-slug-gate.sh` / `workflow-index.sh` / `ticket-ai.sh` / `workflow-config.sh`），内部统一走 `scripts/run-python.sh` 做 Python 3.10+ 前置检查（不可用 exit 2 + JSON）；也可直接 `bash scripts/run-python.sh scripts/<script>.py ...`。
>
> **流程图与流程文档**：[团队原有流程 vs AI 嵌入流程总览](docs/process/README.md)（含需求开发、BUG 修复、多项目共享文档仓目录建议、Design-first/Contract-first 对照、命名冲突审计、流程自动化实现计划（已验收））。

## 契约复核怎么用（不需要手动复制 prompt）

`phper666-teamflow-story-to-contract` skill 会自动加载 `contract-review-sop.md` 的角色 prompt；使用者只需用自然语言触发，不必知道 prompt 内容：

| 场景 | 你可以对 AI 说 | AI 按 SOP 会做什么 |
|:--|:--|:--|
| 完整标准复核 | `按契约复核 SOP 复核 docs/api/xxx-api-contract.md` | 自动执行 BE 作者自检 + FE 复核 + QA 复核（复杂/风险项再独立 BE/架构师复核），输出 finding 表、verdict、修复建议 |
| FE 视角复核 | `以 FE 角色复核这个契约` / `FE 复核契约` | 只查联调可用性（字段/示例/错误码/分页/时间/权限/状态/兼容），输出 FE findings 表与 `PASS/REJECT` |
| QA 视角复核 | `以 QA 角色复核这个契约` / `QA 复核契约` | 只查可测试性（AC/规则覆盖、成功/失败/边界/权限/冲突/依赖失败、QA 用例矩阵），输出 findings 与 `PASS/REJECT` |
| 独立 BE/架构师复核 | `请独立 BE/架构师复核这个契约` | 按四眼原则查接口边界、兼容性、数据/事务/并发/安全/性能，输出 findings 与 `PASS/NEEDS_FIX` |
| 第二轮验证 | `按契约复核 SOP 做第 2 轮复核` | 只复核旧 blocker/major 是否关闭、修复 diff 是否引入新问题；两轮仍有 blocker → 停止报告 |

> 只有在**未接入 skill 的普通聊天**里，才需要把 `contract-review-sop.md` 里对应角色的 Prompt 模板贴给 AI；正常使用只需说上面示例句。

## 包含的 Skills

| Skill | 角色 | 一句话 | 触发示例 |
|:------|:-----|:-------|:---------|
| `phper666-teamflow-workflow-setup` | 初始化者 | 接入胶水：模板落地、规则索引、Q-items 载体配置、角色账号登记、AGENTS.md 导航 | "给这个项目接入研发工作流" |
| `phper666-teamflow-consensus-doc` | PM | 共识生命周期：建文档 → 发布基线 → 评审检查（Gate A）→ 拆解子需求 | "建立订单模块的共识文档" |
| `phper666-teamflow-consensus-scan` | BE·FE·QA·PM | 三角色扫描（Prompt Pack v1：覆盖清单/证据/merge/adjudicate）+ 待确认项创建/闭环 + 复盘升级扫描规则 | "扫描共识文档" / "处理待确认项" |
| `phper666-teamflow-story-to-contract` | BE（FE/QA 复核） | 契约生成/幂等更新/复核/澄清/子任务创建/交付核验（设计/契约/PRD 三层核验） | "为 DH-12 生成契约" |
| `phper666-teamflow-change-propagation` | AI+责任人 | 变更传播：变更摘要 → 影响定位 → 分级处理 → 影响清单 → 待复核闭环 | "R012 改了，传播一下" |
| `phper666-teamflow-tech-design` | 实现角色 | Design Review 技术方案：所有产品需求必产 `docs/design/<id>-<module>-{prd_slug}-design.md`（常规/小需求精简版，复杂/高风险完整版并建议开会，团队决定）；复杂任务前置需求探索（PRD+原型必产）；工程基线三问；评审问题更新闭环 | "出个技术方案" |
| `phper666-teamflow-implement-discipline` | 实现角色 | 实现纪律（分级）：TDD/测试；按需读 `docs/quality` 质量基线；可选工具检查（`docs/spec/tools.json` 可只配部分/不配，未配置/缺工具记录风险、**不阻断流程**）；可选单轴代码质量审查（引用 CQ/CR/L） | "开始实现" |
| `phper666-teamflow-lesson-deposit` | 实现角色 | 经验沉淀：三硬标准过滤 + YAML frontmatter（稳定 ID/模块/受控 tags/keywords/代码锚点/promoted_to）+ 索引/检索脚本（模块+标签召回，需求标识只做追溯）+ 引用计数自证（90 天无引用 archived） | "这个坑记一下" |
| `phper666-git-commit` | 全体 | git commit 提交规范：Conventional Commits + 拆分建议（一个 diff 多逻辑必须提示拆分）+ lint/test 前置 | "commit" / "提交" / "写 commit message" |
| `phper666-git-worktree` | 全体 | 多需求并行开发：一个需求一个 worktree（绑定 feature/<需求标识>），多需求并行不切分支 | "worktree" / "多需求并行" / "切换需求" |
| `phper666-git-rollback` | 全体 | 安全回滚：合并过的主分支改动 revert 不 reset；reset 仅限本地未推送；回滚前备份 + 双重确认 | "回滚" / "撤掉这个需求" / "误操作" |
| `phper666-git-pr` | 全体 | PR 合并流程：按团队配置合并模式（full/semi/manual）自动走提 PR + merge + 检测合并；合并 gate slug 冲突检测 + 清理已合并分支 | "提 PR" / "合并需求" / "合并代码到主分支" |
| `phper666-teamflow-project-overview` | 全体 | 项目概览扫描：先概览后详情（读索引/摘要防全量扫爆上下文），新人/AI 进项目定位状态 | "分析项目" / "项目做到哪" |
| `phper666-teamflow-bugfix` | BE/FE/QA | staging/预发 BUG 修复独立流程：按 bug ticket 从 staging tag 拉 fix 分支 → 复现/TDD/回归 → PR CI → 计算/打 `patch.x` tag（人工发版）→ 产品/QA 验证关单；规则/契约问题回变更传播 | "修 staging bug" / "patch 发版" |

依赖：本仓库同时是**共享扫描规则库**的分发渠道——经验升级为扫描规则后提交到 `core/skills/phper666-teamflow-consensus-scan/references/扫描规则库.md` 共享区，团队成员 pull 即同步生效。

## 平台接入

所有 skill 均为标准格式（SKILL.md + YAML frontmatter `name`/`description` + `references/`），兼容主流 agent 平台。平台支持等级、验证状态与安装映射见 [docs/platform-support.md](docs/platform-support.md)。

### 一键安装（推荐）

```bash
bash <(curl -fsSL https://raw.githubusercontent.com/phper666/ai-workflow-skills/main/install.sh)
```

指定平台安装/卸载（可选，平台标识见 `platforms/<name>/manifest.yml`）：

```bash
bash install.sh --platform pi             # 平台标识见 platforms/<name>/manifest.yml（如 opencode / claude-code / cursor / dsh-harness / pi）
bash install.sh --platform opencode --uninstall
```

自动完成：克隆到 `~/ai-workflow-skills` → 链接 14 个 skill 到 canonical `~/.agents/skills/` → 按标记替换全局 `~/.agents/AGENTS.md` 的 `team-workflow` 段 → 冲突检测 → 默认用**仓库内置** `scripts/agents-sync` 执行 `--fix` 镜像各平台；仓库内置脚本缺失时回退 PATH/`~/.local/bin/agents-sync`，均无则回退平台目录直链；新环境会在 `~/.local/bin/agents-sync` 建立仓库脚本软链（已有不同内容不覆盖）。重跑即更新（git pull）。

### GitHub Pages（渲染流程可视化 html）

> 仓库已公开，Pages **已启用**。流程可视化正式地址见开头链接。

**若换仓库/域名需重新启用**（免费永久）：

1. 仓库 **Settings → Pages**
2. **Build and deployment → Source** 选 `Deploy from a branch`
3. **Branch** 选 `main` + 目录 `/docs`
4. **Save** → 等 1-2 分钟部署
5. 验证：`https://<owner>.github.io/ai-workflow-skills/ai-team-workflow.html`

> 若链接 404，说明 Pages 未启用或未选 `/docs` 目录。

**技能/规则放置（方案 1）**：
- 仓库内置 `scripts/agents-sync`（默认）→ 14 个 skill 链接到 canonical `~/.agents/skills/`，规则写入 `~/.agents/AGENTS.md`，随后内置 `agents-sync --fix` 镜像各平台（含 Pi 的 `~/.pi/agent/AGENTS.md` symlink；无需手选平台）
- 内置脚本不可用且无外部 `agents-sync`（legacy 回退）→ 终端交互菜单选平台（opencode 默认 / Claude Code / Cursor / 自定义目录）；curl 管道无交互默认 opencode
- 可覆盖：`AGENTS_FILE=...`、`AGENTS_SKILLS_DIR=...`、`AGENTS_SYNC_BIN=...`（自定义脚本路径；`none` 禁用 agents-sync 镜像走 legacy）、`SKILLS_DIR=~/.claude/skills`（仅 legacy 模式）、`REPO_URL=...`、`SKILLS_SRC_DIR=...`

### AI 直接安装

把本仓库 clone/复制到任意目录，用 agent（opencode 等）打开后说「安装」，agent 会读取仓库根 `AGENTS.md` 自动执行 `bash install.sh`（已在仓库内时跳过克隆，直接用当前目录）。

### 手动管理（无 install.sh）

- 推荐用 `scripts/agents-sync`（仓库内置；可软链 `~/.local/bin/agents-sync`）：skills canonical `~/.agents/skills/`，平台目录由 `agents-sync --fix` 镜像；全局规则 canonical `~/.agents/AGENTS.md`，平台入口 symlink 到它
- 无 agents-sync 时，再将 `~/ai-workflow-skills/<skill-name>` 复制或符号链接到平台约定的 skills 目录（opencode `~/.config/opencode/skills/`、Claude `~/.claude/skills/`、Cursor `~/.cursor/skills/`、Pi `~/.agents/skills/`、项目内 `.agents/skills/` 等）

## git 工具 skills（phper666-git-*）

四个 git skill 固化 AI 的 git 操作规范（AI 会 git 但没规范，skill 给规范），绑定团队分支模型（`feature/<需求标识>`）：

| Skill | 规范 |
|:------|:-----|
| `phper666-git-commit` | Conventional Commits（`<type>(<scope>): <summary>`）+ 拆分建议（一个 diff 多逻辑必须提示拆分）+ lint/test 前置 |
| `phper666-git-worktree` | 一个需求一个 worktree，绑定 `feature/<需求标识>`，多需求并行不切分支；创建前确认分支命名，删除前检查未提交改动 |
| `phper666-git-rollback` | 合并过的主分支改动撤销 = 必须 revert（新增反向 commit，保留历史）；reset --hard 仅限本地未推送；回滚前备份 + 双重确认 |
| `phper666-git-pr` | PR 合并流程（三模式）：full = AI 提 PR + AI 自己 merge；semi = AI 提 PR + 等人工 approve + AI 检测合并；manual = AI 提 PR + 人工全权 merge + AI 检测合并。合并前 slug 冲突检测（合并 gate），合并后清理已合并分支 |

**合并模式（团队配置.md 两级表）**：`docs/spec/团队配置.md` 配「合并模式（项目级默认）+ 合并模式（需求级覆盖）」两表，AI 合并时先查需求级覆盖 > 项目级默认。三模式区别只在「merge 按钮谁按」；检测合并是 semi/manual 的通用能力（merge 非 AI 自做时检测），full 不需要。切换模式 = 改团队配置一行，不改 skill 代码。

**冲突检测**：`install.sh` 安装时调用 `scripts/detect-git-conflicts.sh`，按通用功能类别（commit / worktree / rollback 关键词）扫描已装 skills，检测到同类 → 提示「建议卸载/停用避免触发冲突；保留则双保险兜底（默认用 phper666-git-*）」，**提示语气，不阻断安装**。双保险：skill description 强制声明（skill 层）+ AGENTS.md git 工具优先级声明（AGENTS 层）。

## 实战案例

| 项目 | 说明 | 用到的 skill |
|:-----|:-----|:-------------|
| [dsh-hull-desktop](https://github.com/phper666/dsh-hull-desktop) | Electron 桌面壳，包住 DeepSeek Harness（dsh）：子进程守护、npm overlay 原位升级、任务看板、托盘/通知/开机自启。纯壳不 fork/patch，两条独立升级通道 | workflow-setup（接入）→ consensus-doc（共识/拆解）→ story-to-contract（契约）→ tech-design（技术方案）→ implement-discipline（实现纪律）→ lesson-deposit（沉淀） |

> 状态说明：案例项目处于早期脚手架阶段，展示的是「工作流如何驱动一个真实项目从接入到推进」，非已完成产品。

## 项目接入工作流（安装后）

1. 项目负责人跑 `phper666-teamflow-workflow-setup`：`"给这个项目接入研发工作流"`（含 **Phase 0.9**：BE/FE 各自代码仓落地 `docs/development/{backend,frontend}-development-conventions.md` + 仓根 `AGENTS.md` 链接；接入时一次，不是每个需求重复）
2. 团队按角色使用对应 skill（见上表触发示例）；AI agent 的 skills 搭配建议见 [docs/团队AI研发工作流-AI agent 配置建议.md](docs/团队AI研发工作流-AI agent 配置建议.md)（参考，非强制）
3. 接入后 `docs/spec/团队配置.md` 的可配置项/模式/修改方法见 [配置说明](docs/团队AI研发工作流-配置说明.md)（评审机制 self-check/review/review-auto/gate 四模式、合并模式 full/semi/manual、可选 `ticket_automation` 工单自动创建策略等）
4. 项目侧产物：`docs/spec/`（共识、规则索引、团队配置、变更摘要、变更摘要-<模块>.md、影响清单）、`docs/api/`（契约）、`docs/design/`（技术方案）、`docs/prd/`（需求）、`docs/prototype/`（原型）、`docs/records/`（实现/核验记录）、`docs/lessons/`（经验）；多业务共享文档仓（方案 A）：仓根 `workflow.config.json`（业务路由/元信息）+ 各业务 `docs_root/docs/spec/团队配置.md` 唯一载体源，脚本用 `--scope <business>`

### 产物目录说明

| 目录 | 装什么 | 文件命名 | 产出 skill / 时机 |
|:-----|:-------|:---------|:------------------|
| `docs/spec/` | 共识文档（15 节骨架，版本化；替换式大变更才归档）、规则索引（CON-R001 起登记表）、团队配置（载体+角色映射+status_map）、可选工具检查配置 `tools.json`（可只配部分能力或不存在；模板 `core/templates/tools.json`）、变更摘要（三层：L1 索引 `变更摘要.md` + L2 模块详情 `变更摘要-<模块>.md` + L3 归档 `变更摘要-<模块>-<年份>.md`）、影响清单 | `{模块}-共识文档.md`、`规则索引.md`、`团队配置.md`、`tools.json`（可选）、`变更摘要.md`、`变更摘要-<模块>.md`、`影响清单-<编号>.md` | workflow-setup（索引/配置/可选工具配置）、consensus-doc（共识）、change-propagation（摘要/清单） |
| `docs/api/` | 契约双文件：叙事契约（追踪/规则/状态转换/测试场景）+ OpenAPI（字段结构唯一事实源）；状态三态：草案/待评审/已冻结；复核通过后才冻结 | `{platform}-{item}-{prd_slug}-api-contract.md` + `-openapi.yaml` | story-to-contract，每工作项一份 |
| `docs/qa/` | QA 验收用例矩阵（TC-xxx：需求标识/共识版本/规则编号/验收编号/契约场景/覆盖矩阵/执行结果/证据）；QA 契约复核生成、冻结时定稿、交付核验执行 | `<id>-<slug>-test-cases.md`（旧 `<id>-test-cases.md` 兼容；模板 `core/skills/phper666-teamflow-story-to-contract/references/qa-test-cases-template.md`） | story-to-contract（QA 复核 + 交付核验） |
| `docs/quality/` | 项目代码质量标准（`CQ-Sxxx`）+ 代码审查清单（`CR-xxx`）；团队经验/规范沉淀，实现前按需读取、质量审查引用依据 | `代码质量标准.md`、`代码审查清单.md`（模板 `core/templates/代码质量标准模板.md`、`core/templates/代码审查清单模板.md`） | implement-discipline / lesson-deposit |
| `docs/design/` | 技术方案（架构决策/模块划分/关键机制/工程基线），状态 draft→frozen | `<id>-<模块>-{prd_slug}-design.md`（id 优先用 BE 子任务 key） | tech-design，仅复杂/高风险；未 frozen 不得进实现 |
| `docs/prd/` | 需求文档（需求可回溯的权威文档） | `<date>-<slug>-prd.md` | 复杂需求前置（consensus-doc Phase 0） |
| `docs/prototype/` | 交互原型 | `<date>-<slug>-prototype`（与 PRD 同 slug） | 复杂 UI 类需求 |
| `docs/records/` | 实现记录（判级结论 + 测试 + 工具检查状态/证据（未配置/未运行风险也记录）+ 可选质量审查处置）+ 核验记录（设计/契约/PRD/UI + QA 执行摘要/结论+风险项）两节；`<id>-<slug>-contract-review.md` / `<id>-<slug>-delivery-verify.md` 可存复核/核验记录（旧 `<id>-…` 兼容） | `<id>-{prd_slug}-record.md`（与 design 同 id + 同 prd_slug） | implement-discipline / story-to-contract，交付核验时核对 |
| `docs/lessons/` | 经验沉淀（frontmatter：ID/模块/受控 tags/keywords/anchors/applies_to/promoted_to + 索引 `INDEX.md`；脚本 `lessons_tool.py find/index/lint/refs`；90 天无引用 archived） | `<date>-<slug>-{prd_slug}-lesson.md`（出生标记，跨期复用不受影响；检索按模块+标签，需求标识只做追溯） | lesson-deposit / tech-design / story-to-contract / implement-discipline |

### 子需求编号约定（跨期）

- **id 含「期」维度**：`<期>-<子需求>`（如 `M2-S1`）或按模块用独立编号段（如看板期 `B1-B5`）；**禁止跨期复用编号**（任何一期不得沿用其他期的编号段，避免同名冲突与语义漂移）
- **跨目录统一前缀**：同一子需求在 design/records/api/lessons 用同一编号前缀 + 同一需求标识（`B1-看板-m2-design.md` / `B1-m2-record.md` / `feishu-b1-m2-api-contract.md` / `2026-08-16-b1-xxx-m2-lesson.md`），追溯「某子需求的契约/设计/记录/经验」不靠人肉拼
- **需求标识必填**：`{prd_slug}` = 需求标识——复杂需求 = PRD 文件名 slug（`2026-08-14-m1-prd.md` → `m1`），常规需求 = 需求 slug（手给短标识如 `login`）；api/design/records/lessons 文件名必带，不留空占位；散任务类（Bug/优化/调研等）不走需求标识，用 `[模块][类型] <描述>`
- **全库统一**：大小写（建议全小写）、slug 语言（建议全中文模块名）一致；契约前缀避免锁死平台（`feishu-` 换平台即失效）

## 维护约定

- **单一源**：本仓库是 14 个 skill 的唯一源码位置，平台侧只放符号链接或副本
- **共享规则升级**：跨项目验证有效的扫描规则 → 提交 `core/skills/phper666-teamflow-consensus-scan/references/扫描规则库.md` 共享区 → 全员 pull
- **适配器**：`core/skills/phper666-teamflow-story-to-contract/adapters/` 按 6 个 PM 载体映射（Jira / TAPD / 飞书任务 / GitHub Issues / Linear / OpenProject，清单见 `adapters/README.md`），换平台只改映射，不动 skill 主体
- **确定性校验器**：`scripts/validate/validate-{consensus,contract,design,record,change,scope}.sh`（非 LLM，JSON 报告；约定见 `scripts/validate/README.md`）；T0 文档一致性 `scripts/validate-docs-consistency.py` + CI（`.github/workflows/ci.yml`）
- **工作流辅助脚本**（确定性，stdlib）：`scripts/workflow-check.py`（一键校验+证据 JSON，含跨产物一致性/测试/lessons lint/git diff check）、`scripts/validate-workflow-consistency.py`（规则索引/变更摘要版本/Q-item 双证/影响清单待复核）、`scripts/workflow-metrics.py`（轻量度量）、`scripts/pr-slug-gate.py`（PR slug 合并 gate）——均支持方案 A `--scope <business>`；`scripts/workflow_config.py`（业务解析/团队配置校验）、`scripts/ticket_ai.py`（产品 ticket + BE/FE/QA 子任务 plan/apply，local-file 或 `--adapter-command`）、`scripts/workflow-index.py`（`_index/` 生成/漂移校验）；local-file Q-item CLI：`core/skills/phper666-teamflow-consensus-scan/scripts/qitem_local.py`（`--id-prefix`/`--business` 业务前缀）；shell wrapper 统一经 `scripts/run-python.sh` 做 Python 3.10+ 前置检查；详见 `scripts/validate/README.md`
- **载体模板**（Q-item/Ticket/评论）：见 `core/templates/q-item.md`、`core/templates/ticket.md`、`core/templates/comment.md`——统一跨载体信息结构（Summary 正则 + 字段 + 评论信封【】协议），AI 可统一解析
- **可选工具检查扩展**：配置模板 `core/templates/tools.json`（可只配部分/不配）、能力合约 `core/skills/phper666-teamflow-implement-discipline/references/tool-capabilities.md`、默认/自定义 provider + 安装提示 `references/tool-providers.md`、校验/执行器 `core/skills/phper666-teamflow-implement-discipline/scripts/toolchain`（分发器：node → bun → python3 任一即可；`toolchain.mjs` / `toolchain.py` 零第三方依赖）；**未配置/未安装/无 runtime 不阻断流程，只在记录里写未验证风险；客户 CI/hook 可自行使用退出码做硬门禁**；真实集成测试：`sh tests/run-tests.sh`
- **质量知识库 / 开发规范 / QA 模板**：`core/templates/代码质量标准模板.md`、`core/templates/代码审查清单模板.md`、`core/templates/后端开发规范模板.md`、`core/templates/前端开发规范模板.md`（放各自 BE/FE 代码仓 `docs/development/`，**不复制进 docs 仓**；接入时 workflow-setup Phase 0.9 落地）、`core/skills/phper666-teamflow-story-to-contract/references/qa-test-cases-template.md`；`docs/quality`（CQ-S/CR）+ `docs/lessons`（三硬标准；重复经验升级 CQ/CR/工具规则/测试）+ `docs/qa`（TC-xxx）
- **上游跟踪**：方法论吸收点见「与 Matt Pocock 流水线的关系」映射表；上游 release 时人工评估同步，无自动更新链路
- **配套文档**（`docs/`）：
  - `docs/ai-team-workflow.html` — 流程可视化（浏览器打开）
  - `docs/团队AI研发工作流-落地启动文档.md` — 落地手册（基础设施/rollout/沟通）
  - `docs/团队AI研发工作流-Skill规格文档.md` — skill 规格与设计决策
  - `docs/团队AI研发工作流-角色使用手册.md` — 各角色使用指南
  - `evals/scan-prompt-pack/` — consensus-scan Prompt Pack v1 评测（真实案例回归 + 复测报告 + 校验脚本）

## 与 Matt Pocock 流水线的关系

方法论吸收了 Matt Pocock 流水线（brainstorming → PRD → implement/tdd）的部分思想并内化为原生实现；本仓库**不依赖、不安装**任何外部 skills。

### 吸收点映射（上游跟踪用）

| 本仓库落点 | 吸收来源（Matt Pocock） | 吸收时间 |
|:-----------|:------------------------|:---------|
| `tech-design` 需求探索（PRD+原型必产） | brainstorming | 2026-08 |
| `tech-design` 工程基线三问 | project-init | 2026-08 |
| `implement-discipline` TDD → lint → Review → Semgrep | implement / tdd | 2026-08 |
| `story-to-contract` 交付核验第三层（PRD/业务核验） | PRD 回验 | 2026-08 |
| `consensus-doc` 领域术语表采集 | domain-modeling | 2026-08 |
| `consensus-doc` 子需求依赖 DAG 拆解 | 大需求分解 | 2026-08 |

上游 release 时按此表人工评估吸收点是否过时，按需同步；**无自动更新链路**（内化复制，非依赖）。业务层（共识/契约/变更传播/防漂移）不在此表——与 Matt 流水线无关。

## 沉淀来源（外部项目借鉴）

本仓库部分 skill 吸收了外部开源项目/标准的思想，**内化为原生实现**（非依赖、非引用）。按用户要求记录沉淀来源，便于追溯与合规。

| 外部来源 | 借鉴内容 | 落点 | 说明 |
|:---------|:---------|:-----|:-----|
| **ZCF**（github.com/UfoMiao/zcf） | git 三件套（commit/worktree/rollback）+ PR 合并模式（full/semi/manual）+ 冲突检测 | `phper666-git-*`（4 个） | 参考其 git 工具 skill 思路，绑定我们的分支模型（feature/<需求标识>） |
| **anthropics/skills**（github.com/anthropics/skills） | skill 验证基线（测试用例 + should_trigger/should_not_trigger + 断言） | `evals/` | 借鉴 skill-creator 的 eval 机制，验证触发准确性与产出 |
| **Google Stitch DESIGN.md** | 设计系统文档格式（视觉主题/配色/字体/组件/布局/Do&Don'ts） | `core/templates/UI规范模板.md`、docs/ui/ 约定 | 借鉴 9 节结构，作为项目级 UI 规范骨架 |
| **Matt Pocock 流水线** | brainstorming → PRD → implement/tdd 思想 | 见上表「吸收点映射」 | 已记录，内化为原生实现 |
| **DeepSeek Harness**（github.com/deepseek-ai/deepseek-harness） | push 前检查纪律（选最小相关测试 + 修复再 push + 禁 raw force 用 force-with-lease） | `phper666-git-pr` 第零步 | 借鉴 dsh-pre-push-checks 思路，补「push 前最小检查」一环（有 CI 则 PR 后查 CI，无 CI 跳过） |

**原则**：
- 以上均为**内化吸收**（理解思想写成自己的规则），不是复制快照——外部升级不影响（除非原则级变化）
- 本仓库仍**不依赖、不安装**任何外部 skills（流程自包含）
- 新增借鉴外部项目 → 按本表追加一行（来源 + 借鉴内容 + 落点 + 时间）

## 待评估借鉴（候选概念）

评估过但未落地（痛点不强或待定）的外部概念，记于此防丢。**落地后移到「沉淀来源」表；评估后确认不需要的从表内移除**。

| 概念 | 来源 | 评估结论 | 状态 |
|:-----|:-----|:---------|:-----|
| **需求漂移守卫**（长会话防 AI 做偏） | dsh-requirements-alignment | 概念通用（基线+漂移检测+上报），降级可实现（共识=基线+模型检测+问用户），但当前痛点不强（流程契约冻结已锁定方向） | 先记，痛点出现再做 |

**已评估 → 不落地**（2026-08-24，痛点不强，划掉防重复评估）：
- 独立验收 agent（dsh-proof）——每次 turn 前 spawn verifier 成本高，现有交付核验已覆盖关键节点
- flaky 测试管理（dsh-flakefinder）——当前测试量小、低频跑，未构成痛点
- 任务台账事件溯源（task-board）——ticket 状态 + 变更摘要 + 实现/核验记录已覆盖跨会话可见性
- find-simplifications 证据审计——与 ponytail/simplify 重叠，增量价值低

## 流程对应

15 环节流程 → skill 映射：

```
前置0 需求探索 ─1 建共识 ─2 发基线 ─3 扫描 ─4 PM闭环 ─5 评审 ─6 拆解 ─7 契约 ─8 复核 ─9 澄清
  [phper666-teamflow-consensus-doc]  [phper666-teamflow-consensus-doc]   [phper666-teamflow-consensus-scan]  [phper666-teamflow-consensus-doc]  [phper666-teamflow-story-to-contract]
  （PRD+原型必产，复杂）

★技术方案 ─●实现纪律 ─10 交付核验(三层) ─11 传播 ─12 沉淀
  [phper666-teamflow-tech-design]  [phper666-teamflow-        [phper666-teamflow-story-to-contract]   [change-     [phper666-teamflow-lesson-deposit]
   判级+工程基线]  implement-discipline]       ①设计 ②契约 ③PRD     propagation]  + phper666-teamflow-consensus-scan
```

- 前置 0（复杂需求）：需求探索——PRD + 交互原型（UI 类）必产，回溯链起点
- 契约复核（步骤 8）后：phper666-teamflow-tech-design 判级（复杂/常规/安全敏感）+ 工程基线三问（git/脚手架/测试框架）+ 技术栈决策（选择题+填空，评审兜底）
- 实现（●）：phper666-teamflow-implement-discipline 分级执行——按需读 `docs/quality` 代码质量标准/审查清单 + 用 `lessons_tool.py find` 按模块+标签/代码锚点读 0–3 条 `docs/lessons`（需求标识只做追溯）；TDD 核心路径 + 测试；**可选**工具检查（`docs/spec/tools.json` 可只配部分/不配；有 runtime+已配置则运行并记证据；未配置/缺工具/无 runtime/异常如实记“未验证风险”**不阻断流程**；客户 CI/hook 可自行硬卡；配置了 security_scan 时不静默忽略 findings）；复杂/安全需求可选单轴代码质量审查（引用 CQ/CR/L/工具规则，最多 2 轮，不做 Spec 审查）
- 交付核验（步骤 10）：①设计核验（对照技术方案，无方案跳过）②契约核验（对照契约）③PRD/业务核验（PRD+原型落实 + 实现纪律/工具/质量状态核对，未配置风险可记录）④UI 核验（如有）⑤QA 用例执行（`docs/qa/<id>-test-cases.md`：TC PASS/FAIL + 证据 + 缺陷闭环 + 覆盖缺口 → QA 准出）
- 沉淀（步骤 12）：phper666-teamflow-lesson-deposit 三硬标准入库 + frontmatter/INDEX（`lessons_tool.py index/lint`），引用计数自证（`refs`），90 天无引用 archived；重复/高风险经验升级为 `docs/quality` 的 CQ/CR、工具规则或测试并回填 `promoted_to`；phper666-teamflow-consensus-scan 复盘顺带审质量
