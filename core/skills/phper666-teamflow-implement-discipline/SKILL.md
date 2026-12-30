---
name: phper666-teamflow-implement-discipline
metadata.source: https://github.com/phper666/ai-workflow-skills
description: 实现纪律（分级执行）：以契约/技术方案为实现依据，TDD 核心路径 + 单测/集成测试；按 docs/spec/tools.json 的可选能力配置运行 lint/typecheck/code_review/security_scan（未配置或不可用如实记录、不阻断流程）；按需读取 docs/quality 规范/审查清单与 docs/lessons；复杂/安全需求可选单轴代码质量审查（引用 CQ/CR/L，不做 Spec 审查）。当用户说"开始实现"、"写代码"、"实现这个功能"、或技术方案/契约已冻结进入实现阶段时使用。角色中立：不绑定任何具体 agent/平台角色。
---

# 实现纪律（分级）

契约/技术方案就绪后的实现环节。**开发前门禁**：Design Review 文档已 frozen 且契约已冻结（Design-first 默认先设计评审后冻结契约；Contract-first 可选）；缺一不得开发/创建实现子任务。工具缺失不阻断流程：在则检查留证，不在则如实记“未检查/风险”后继续；质量/安全硬拦截交客户 CI / 提交后校验。

- **UI 类需求**前端实现前必读 `docs/ui/UI规范.md`（模板 `core/templates/UI规范模板.md`）和 accepted 原型基线（`docs/spec/inputs/<slug>.json` 指向的原型 README/屏幕映射），视觉以它们为基准；缺失提示先建/更新（phper666-teamflow-consensus-doc / phper666-teamflow-tech-design），不静默自造。
- 工具合约 `references/tool-capabilities.md`；provider/安装提示 `references/tool-providers.md`；配置 `docs/spec/tools.json`（模板 `core/templates/tools.json`）。

## 实现原则（精简自 ub-mode，配合 CQ/TDD 使用）

- **先减后加（Subtract Before Add）**：加代码前先删/简化不必要的复杂度、重复与配置；不新增未要求的抽象来绕开旧混乱。
- **先跑通再做好（First Make It Work → Make It Right）**：以最小可验证切片完成 red→green，再做重构；不得以“先跑通”为由跳过核心路径 TDD 或放宽断言。
- **攻击前提（Attack the Premise）**：同一前提连续两次修复仍撞同一门禁/故障时，停止叠补丁；先写出该前提与证据，核对方向/约束是否错误（必要时升级评审/共识）。
- **根因修复（Fix Root Cause）**：复现 → 根因 → 修复；只在表面遮住崩溃的 guard 不是修复；保留复现证据与回归测试。

## 质量基线（实现前按需读）

知识库：`docs/quality/代码质量标准.md`（CQ-Sxxx）、`docs/quality/代码审查清单.md`（CR-xxx）、`docs/lessons/`（三硬标准经验）。

1. 读上述两份质量文件**全文**（各约 3–12KB；用 Read 直接读到末尾，限行分页时用 `offset` 读完，**禁止用 `head`/`grep` 只读片段或标题后声称已读**）：同仓直接读 `docs/quality/`；多仓/文档分离先读代码仓 `.workflow/local-docs.json` 的 `docs_root`（业务目录本机绝对路径）拼 `docs/quality/`，缺失时跑 `layout_setup.py where --repo . --role docs` 并核对 `团队配置.md` 的 `docs_root`；代码仓 `docs/development/*-conventions.md` 的代码质量链接已填实可作入口，或用户提供的 docs 仓路径；均不可得才记“质量基线未建”（写明原因）继续。记录写明实际读到的编号范围（如 `CQ-S001~CQ-S012`、`CR-001~CR-008`）。
2. **查 lessons（P0）**：运行 `phper666-teamflow-lesson-deposit/scripts/lessons_tool.py find --repo . --module <模块> --text "<需求/问题摘要>" [--paths <变更文件>] [--deps <依赖>] --limit 10`（键=模块+标签/keywords+代码锚点，**需求标识只做来源追溯**；不全量加载）；只读命中 0–3 条 active，检查 `applies_to/not_applicable`；`promoted_to` 非空优先读目标 CR/CQ/工具规则/测试。
3. 实现记录写明引用 `CQ-Sxxx` / `CR-xxx` / lesson（`参考 lessons: L-xxxx`）；无命中写 `lessons_checked: 0`，禁止硬凑。
4. **读代码仓规范**：BE/FE 仓根 `AGENTS.md` + `docs/development/backend-development-conventions.md` / `frontend-development-conventions.md`（`phper666-teamflow-workflow-setup` **Phase 0.9** 接入落地；模板 `core/templates/后端开发规范模板.md` / `core/templates/前端开发规范模板.md`；规范不放 docs 仓）；按规范声明的构建/测试/lint/PR CI 自动 review 命令执行，失败修复后再提交；缺失记“开发规范未建”与风险，不阻断，提示回 setup Phase 0.9 补。

## 工具检查（可选，不阻断流程）

- `docs/spec/tools.json` 可不存在/只配部分；未配置、无 runtime（node/bun/python3）、工具未装或命令不可用 → **不阻断实现**；工具缺失由 `workflow-setup` Phase 1.5 在用户选 `[1] 推荐默认` 时自动检测并安装，否则记 `工具检查状态：未配置 / 未运行（原因）` 与 `not_configured`/`not_run` 风险，**不得写成 pass**。
- 已配置能力（lint/typecheck/code_review/security_scan）按 `references/tool-capabilities.md` 用 `scripts/toolchain` 执行 runtime / validate / preflight / run（优先 node/bun/python3，best-effort）。

- `preflight`：`not_configured`/`not_required` 只记；`blocked`/exit 2/3 记问题与原因后继续，不停流程。
- `run`：`pass` 记摘要（provider/version/exit/status/counts/severity/raw_log/evidence_file/runtime）；`fail`（findings）/`error`（exit3）记 findings/“错误+原因”与处置（修复或接受风险+责任人；error 查 provider/输出格式），修复后只重跑受影响能力；配置 `security_scan` 发现问题**不得静默忽略**；未配置记“安全未在本地验证（风险）”。
- stdout 仅摘要 JSON，原始输出不贴对话；日志 `.workflow/evidence/raw/<capability>.stdout.log`/`.stderr.log`，证据 JSON `.workflow/evidence/<capability>.json`。
- helper 退出码供客户 CI：`0` pass、`1` findings/fail、`2` 配置/能力缺失、`3` provider 执行/解析错误；本流程只记录不拦截。

## 判级分流

按 `phper666-teamflow-tech-design` 判级矩阵：

| 级别 | 实现纪律 |
|:--|:--|
| **复杂** | 完整实现：TDD 核心路径 →（可选）工具检查 →（可选）单轴代码质量审查 → 测试/记录 |
| **常规** | 轻量：TDD/必要测试 +（若已配置）工具检查记录 + 工程基线三问复核 |
| **安全敏感**（密钥/权限/支付/资金/数据） | 在任一级之上：若已配置 `security_scan` 必须运行并记录/处置；未配置记“安全未本地验证风险”，不阻断（客户可在 CI 强制） |

> 质量/安全是目标，但本地工具配置不是流程开关；没工具时说清风险，不卡死流程。
>
> **不可降级为轻量散任务**：改动命中 鉴权/权限、支付/资金、租户隔离、PII/合规、DB schema/migration、对外/跨模块契约、关键状态机/幂等/事务 任一条件 → 不得走轻量通道：非发布环境必须走全流程（至少判级为复杂/安全敏感，契约+Design frozen，不得以“优化/重构/小任务”跳过）；发布环境 bug 走 `phper666-teamflow-bugfix` 并按高风险升级（责任人/架构师确认 + 回滚/验证；改契约/Design/DB schema 先 frozen）；常规/轻量散任务若触碰则立即升级并按 `phper666-teamflow-change-propagation`/Q-item 回补。

## 开工现场检查（所有判级必过）

写第一行代码前先看 git 现场并对齐 `docs/spec/团队配置.md`「worktree 模式」表：

```bash
git branch --show-current   # 当前分支
git worktree list           # 有哪些 worktree
git status --short          # 工作区是否干净
```

- 分支开发且模式要求 worktree（`always` 一律；`auto` 多需求并行/持续开发）却在主仓库主工作区 → **先建 worktree**（`git worktree add ../<repo>-<需求标识> feature/<需求标识>`，见 phper666-git-worktree）。
- 主工作区有**不属于本需求**的未提交改动 → 先归位（stash/提交到对应分支），不混改。
- 豁免：`manual` 模式或 `auto` 单文件单 commit 小修 → 主目录直切，收尾回 main。
- **不带病开工**：现场不对先归位，否则 TDD/lint/review/核验全在错底座。

## 完整实现流程（复杂任务）

1. **TDD（测试驱动，核心路径强制）**：非平凡逻辑（分支、循环、解析器、资金/安全路径）必须 TDD：red → green → refactor；核心路径先写测试再实现，修复前先确认按预期原因失败；禁止改/放宽既有断言迁就实现（契约/需求变更需有依据）；非核心可后补。例外：纯 UI、原型、migration、纯配置、框架胶水代码、自动生成代码、一次性脚本；例外场景用最接近的可执行验证/回归检查并记录未红原因，不越过核心路径门禁。测试分层：单元测试必选（核心路径）；集成测试在跨模块/外部依赖时必选（DB/API/文件系统/子进程真实协作）；e2e 可选（UI 主链路）。
2. **工具检查（已配置才跑）**：按 `docs/spec/tools.json` 与上文「工具检查」执行；未配置/不可用记 `未配置` + 风险继续。
3. **代码质量审查（可选，复杂/安全敏感或项目要求）**：单轴**代码质量**审查（不做 Spec/需求审查，不重猜业务规则）：
   - 可选 fresh-context（不同 session/subagent，减少自证偏差）；平台不支持时如实记录。
   - 输入：固定点 diff（`git diff --merge-base` + 未跟踪文件）、`docs/quality/` 标准/清单、按模块/需求筛选的 lessons、已运行工具检查摘要。
   - 输出 findings 表（ID、文件:行、严重度、问题、依据 `CQ-Sxxx`/`CR-xxx`/lesson/工具规则、处置 fixed/accepted/deferred/owner）；**必须引用依据**，无依据只作建议/backlog，不阻断；只把 `blocker/major` 纳入处置，`minor`/建议可 deferred。
   - 最多 2 轮（初审 + delta 复核）：第 2 轮只复核原 blocker/major 是否关闭 + 修复 diff 是否引入新 blocker；未关闭 → 停止并报告，由人拍板。
   - 结果/处置写 `docs/records/<id>-record.md`（或 `docs/records/<id>-quality-review.md` 并链接）。
4. **安全扫描（若已配置）**：`security_scan` 必须运行并留证；findings/errors 修复或明确记录处置/责任人，**不得静默忽略**；未配置记“安全未在本地验证（风险）”，不阻断；客户可在 CI/提交后钩子硬门禁；安全敏感需求建议配置。

## 状态处理补充

- 工具默认自动安装仅在 `workflow-setup` Phase 1.5 用户选 `[1] 推荐默认` 时触发（项目本地/用户级优先，不 sudo、不升级已有工具）；其他安装/补装需用户明确确认。
- 外部 CI/提交后钩子已有校验 → 记录备注（如“外部校验：CI/客户钩子”）；不接入、不修改客户 CI。
- 交付就绪核验/上线验收不因本地工具未配置拒绝通过/Done，但须记录未验证项/残余风险。

## 完成标准

- **复杂**：核心路径测试覆盖（单测 + 应有集成测试）+ 已配置工具结果/缺失记录 +（若执行）质量审查 blocker/major 处置 + 证据记录。
- **常规**：必要测试 + 已配置 lint 等工具结果/缺失记录 + 三问复核。
- 所有“未配置/未运行/失败/已接受风险”在 `docs/records/<id>-record.md` 如实记录，不伪造 pass；完成后进入**交付就绪核验**（`phper666-teamflow-story-to-contract`：设计/契约/PRD/UI + QA 用例矩阵就绪；不执行 QA、不置 Done），合并后 QA/test/staging + 上线验收再 Done。

## 纪律

- **原生实现**：不调用外部编排体系（如 feature-pipeline）；工具（tdd、ocr 等）只作等价 provider 引用。
- 不设多轮强制循环：工具/审查 findings 修到处置完成；质量审查最多 2 轮；同一问题 2 次未决 → 人工。
- 检查结果（判级结论 + 工具状态/证据 + 质量审查处置 + 测试）记 `docs/records/<id>-record.md`（两节：实现记录 + 核验记录）；`<id>` 与技术方案（docs/design/）同 id——优先后端实现子任务 key，无 ticket 用子需求编号。
- **散任务留痕**：复杂/有价值散任务（复杂 Bug/重构/优化）→ `docs/records/[模块][类型]-<描述slug>-record.md`（判级+改动+验证）；调研 → ADR（`docs/spec/decisions/`）+ 结论回写共识；常规散任务 → git commit（影响说明/测试证据/回滚说明）+ tracker 状态；命中上述不可降级条件 → 立即升级走全流程。
- 实现中发现契约/共识语义问题 → 走闭环（契约 `phper666-teamflow-story-to-contract` 更新流程；共识 `phper666-teamflow-consensus-scan` Q-items），不静默绕过。
- 可复用实现决策/踩坑 → 候选 lessons（`phper666-teamflow-lesson-deposit` 三硬标准）；重复问题升级 `docs/quality` 审查清单/标准或工具规则。
- 上下文纪律：不内联 provider 目录/原始日志，不把工具原始输出倒进上下文；质量基线/lessons 用 `lessons_tool.py find` 按模块+标签/keywords/代码锚点检索（需求标识只做来源追溯），最多读 0–3 条命中项，不全量加载。
