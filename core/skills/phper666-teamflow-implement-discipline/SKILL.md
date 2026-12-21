---
name: phper666-teamflow-implement-discipline
metadata.source: https://github.com/phper666/ai-workflow-skills
description: 实现纪律（分级执行）：以契约/技术方案为实现依据，TDD 核心路径 + 单测/集成测试；按 docs/spec/tools.json 的可选能力配置运行 lint/typecheck/code_review/security_scan（未配置或不可用如实记录、不阻断流程）；按需读取 docs/quality 规范/审查清单与 docs/lessons；复杂/安全需求可选单轴代码质量审查（引用 CQ/CR/L，不做 Spec 审查）。当用户说"开始实现"、"写代码"、"实现这个功能"、或技术方案/契约已冻结进入实现阶段时使用。角色中立：不绑定任何具体 agent/平台角色。
---

# 实现纪律（分级）

契约/技术方案就绪后的实现环节（**开发前门禁：Design Review 文档已 frozen 且契约已冻结（Design-first 默认先设计评审后冻结契约；Contract-first 可选）；缺一不得开始开发/创建实现子任务**）。**核心原则：流程不因缺少工具配置而停步；工具在就检查并留证据，不在就如实记录“未检查/风险”后继续。质量/安全的强制拦截交给客户自己的 CI / 提交后校验。**

- **UI 类需求前端实现前必读 `docs/ui/UI规范.md`**（模板 `templates/UI规范模板.md`），视觉以规范为基准；缺失 → 提示先建/更新（phper666-teamflow-consensus-doc / phper666-teamflow-tech-design），不静默自造视觉
- 工具能力合约：`references/tool-capabilities.md`；provider/安装提示：`references/tool-providers.md`；配置：`docs/spec/tools.json`（模板 `templates/tools.json`）
- 质量知识库：`docs/quality/代码质量标准.md`（CQ-Sxxx）、`docs/quality/代码审查清单.md`（CR-xxx）、`docs/lessons/`（三硬标准经验）

## 质量基线（实现前按需读取）

1. 读 `docs/quality/代码质量标准.md` 与 `docs/quality/代码审查清单.md`（小文件；不存在记录“质量基线未建”，继续）。
2. **查 lessons（P0）**：用 `phper666-teamflow-lesson-deposit/scripts/lessons_tool.py find --repo . --module <模块> --text "<需求/问题摘要>" [--paths <变更文件>] [--deps <依赖>] --limit 10` 检索（键=模块+标签/keywords+代码锚点，**需求标识只做来源追溯**；不全量加载）；只读命中 0–3 条 active，检查 `applies_to/not_applicable`；`promoted_to` 非空优先读目标 CR/CQ/工具规则/测试。
3. 实现记录写明引用的 `CQ-Sxxx` / `CR-xxx` / lesson（`参考 lessons: L-xxxx`）；无命中写 `lessons_checked: 0`，禁止硬凑。
4. **读代码仓开发规范**：BE/FE 代码仓根 `AGENTS.md` + `docs/development/backend-development-conventions.md` / `frontend-development-conventions.md`（由 `phper666-teamflow-workflow-setup` **Phase 0.9** 在接入时落地，模板 `templates/后端开发规范模板.md` / `templates/前端开发规范模板.md`；规范不放 docs 仓）；按规范声明的构建/测试/lint/PR CI 自动 review 命令执行，失败修复后再提交；缺失规范记录“开发规范未建”与风险，不阻断流程，并提示回 setup Phase 0.9 补。

## 工具检查（可选，不阻断流程）

- 配置 `docs/spec/tools.json` **可不存在、可只配部分能力**；未配置 / 无 runtime（node/bun/python3）/ 工具未装 / 命令不可用 → **不阻断实现、不自动安装**；记录 `工具检查状态：未配置 / 未运行（原因）` 与风险（`not_configured` / `not_run`），**不得写成 pass**。
- 已配置能力（lint / typecheck / code_review / security_scan）用 `scripts/toolchain`（优先 node/bun/python3）best-effort 执行：

```bash
sh <skill>/scripts/toolchain runtime
sh <skill>/scripts/toolchain validate --config docs/spec/tools.json
sh <skill>/scripts/toolchain preflight --config docs/spec/tools.json --level <regular|complex|security_sensitive>
sh <skill>/scripts/toolchain run --config docs/spec/tools.json --level <级别> --capability <能力> --evidence-dir .workflow/evidence
```

- `preflight`：`not_configured` / `not_required` 只记录；`blocked` / exit 2/3 记录问题与原因后继续，不停止流程。
- `run`：`pass` 记录证据摘要（provider/version/exit/status/counts/severity/raw_log/evidence_file/runtime）；`fail`（findings）或 `error`（exit 3）记录 findings /「错误 + 原因」与处置（修复 / 接受风险+责任人，error 需排查 provider/输出格式），修复后只重跑受影响能力；**配置了 `security_scan` 发现问题不得静默忽略**；未配置记录“安全未在本地验证（风险）”。
- stdout 仅摘要 JSON，**原始输出不贴进对话**；日志 `.workflow/evidence/raw/<capability>.stdout.log` / `.stderr.log`，证据 JSON `.workflow/evidence/<capability>.json`。
- helper 退出码供客户 CI 用：`0` pass、`1` findings/fail、`2` 配置/能力缺失、`3` provider 执行/解析错误；本流程只记录不拦截。

## 判级分流

按 `phper666-teamflow-tech-design` 判级矩阵进入：

| 级别 | 实现纪律 |
|:-----|:---------|
| **复杂** | 完整实现：TDD 核心路径 →（可选）工具检查 →（可选）单轴代码质量审查 → 测试/记录 |
| **常规** | 轻量：TDD/必要测试 +（若已配置）工具检查记录 + 工程基线三问复核 |
| **安全敏感**（密钥/权限/支付/资金/数据） | 任一级之上：若已配置 `security_scan` 必须运行并记录/处置；未配置记录“安全未本地验证风险”，不阻断流程（客户可在 CI 强制） |

> 质量/安全是目标，但本地工具配置不是流程开关；没有工具时把风险说清楚，而不是把流程卡死。

## 开工现场检查（所有判级必过）

写第一行代码前先看 git 现场并对齐 `docs/spec/团队配置.md` 的「worktree 模式」表：

```bash
git branch --show-current   # 当前分支
git worktree list           # 有哪些 worktree
git status --short          # 工作区是否干净
```

- 分支开发且模式要求 worktree（`always` 一律；`auto` 的多需求并行/持续开发）→ 当前却在主仓库主工作区 → **先建 worktree**（`git worktree add ../<repo>-<需求标识> feature/<需求标识>`，见 phper666-git-worktree）再动手。
- 主工作区有**不属于本需求**的未提交改动 → 先归位（stash / 提交到对应分支），不混改。
- 豁免：`manual` 模式，或 `auto` 的单文件单 commit 小修 → 主目录直切可以，收尾回 main。
- **不带病开工**：现场不对先归位——现场错了，后面 TDD/lint/review/核验全跑在错的底座上。

## 完整实现流程（复杂任务）

### 1. TDD（测试驱动，核心路径强制）

- 非平凡逻辑（分支、循环、解析器、资金/安全路径）必须 TDD：red → green → refactor；核心路径先写测试再实现，非核心路径可后补。
- 例外（可不 TDD）：纯 UI、原型、migration、纯配置、框架胶水代码、自动生成代码、一次性脚本。
- 测试分层：单元测试必选（核心路径）；集成测试在跨模块/外部依赖时必选（DB/API/文件系统/子进程真实协作）；e2e 可选（UI 主链路）。

### 2. 工具检查（已配置才跑）

- 按 `docs/spec/tools.json` 已配置能力执行（lint / typecheck / code_review / security_scan，可只配/只跑部分）；`fail` 修复后只重跑受影响能力，`error` 排查 provider/输出格式并记录；未配置/不可用记录 `未配置` + 风险继续。

### 3. 代码质量审查（可选，复杂/安全敏感或项目要求时）

- 单轴**代码质量**审查（不做 Spec/需求审查，不重猜业务规则）：
  - 可选 fresh-context 审查（不同 session/subagent，减少自证偏差）；平台不支持时如实记录。
  - 输入：固定点 diff（`git diff --merge-base` + 未跟踪文件）、`docs/quality/` 标准/清单、按模块/需求筛选的 lessons、已运行工具检查摘要。
  - 输出：findings 表（ID、文件:行、严重度、问题、依据 `CQ-Sxxx`/`CR-xxx`/lesson/工具规则、处置 fixed/accepted/deferred/owner）；**必须引用依据**，无依据只作建议/backlog，不阻断；只把 `blocker/major` 纳入处置，`minor`/建议可 deferred。
  - 最多 2 轮（初审 + delta 复核）：第 2 轮只复核原 blocker/major 是否关闭 + 修复 diff 是否引入新 blocker；仍未关闭 → 停止并报告，由人拍板。
  - 结果/处置写 `docs/records/<id>-record.md`（或 `docs/records/<id>-quality-review.md` 并链接）。

### 4. 安全扫描（若已配置）

- 已配置 `security_scan` → 必须运行并记录证据；findings/errors 修复或明确记录处置/责任人，**不得静默忽略**。
- 未配置 → 记录“安全未在本地验证（风险）”，不阻断流程；客户可在 CI/提交后钩子执行硬门禁；安全敏感需求建议配置。

## 状态处理补充

- 不自动安装工具；安装/补装在 `workflow-setup` Phase 1.5 或用户明确要求时进行（用户确认后执行）。
- 外部 CI/提交后钩子已有校验 → 记录备注（如“外部校验：CI/客户钩子”）；不接入、不修改客户 CI。
- 交付核验不因本地工具未配置而拒绝 Done，但必须记录未验证项/残余风险。

## 完成标准

- 复杂：测试覆盖核心路径（单测 + 该有的集成测试）+ 已配置工具的结果/缺失记录 +（若执行）质量审查 blocker/major 处置 + 证据记录。
- 常规：必要测试 + 已配置 lint 等工具结果/缺失记录 + 三问复核。
- 所有“未配置/未运行/失败/已接受风险”在 `docs/records/<id>-record.md` 如实记录，不伪造 pass；完成后进入交付核验（phper666-teamflow-story-to-contract：设计/契约/PRD/UI + QA 用例执行 + 工具/质量状态核对）。

## 纪律

- **原生实现**：不调用外部编排体系（如 feature-pipeline）的 skill；工具（tdd、ocr 等）只作等价 provider 引用。
- 不设多轮强制循环：工具/审查 findings 修到处置完成；质量审查最多 2 轮；同一问题 2 次未决 → 人工。
- 检查结果（判级结论 + 工具状态/证据 + 质量审查处置 + 测试）记录在 `docs/records/<id>-record.md`（两节：实现记录 + 核验记录）；`<id>` 与技术方案（docs/design/）同 id——优先后端实现子任务 key，无 ticket 用子需求编号。
- **散任务类留痕**：复杂/有价值的散任务（复杂 Bug/重构/优化）→ `docs/records/[模块][类型]-<描述slug>-record.md`（判级+改动+验证）；调研 → ADR（`docs/spec/decisions/`）+ 结论回写共识；常规散任务 → git commit + tracker 状态即可。
- 实现中发现的契约/共识语义问题 → 走对应闭环（契约走 `phper666-teamflow-story-to-contract` 更新流程，共识走 `phper666-teamflow-consensus-scan` Q-items），不静默绕过。
- 可复用的实现决策/踩坑 → 候选 lessons（`phper666-teamflow-lesson-deposit` 三硬标准）；重复问题升级到 `docs/quality` 审查清单/标准或工具规则。
- 上下文纪律：不内联 provider 目录/原始日志；不把工具原始输出倒进上下文；质量基线/lessons 用 `lessons_tool.py find` 按模块+标签/keywords+代码锚点检索（需求标识只做来源追溯），最多读 0–3 条命中项，不全量加载。
