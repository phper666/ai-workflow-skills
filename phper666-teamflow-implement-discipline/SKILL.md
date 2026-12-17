---
name: phper666-teamflow-implement-discipline
metadata.source: https://github.com/phper666/ai-workflow-skills
description: 实现纪律（分级执行）：以契约/技术方案为实现依据，TDD 核心路径 + 单测/集成测试；按 docs/spec/tools.json 的可选能力配置运行 lint/typecheck/code_review/security_scan（未配置或不可用如实记录、不阻断流程）；按需读取 docs/quality 规范/审查清单与 docs/lessons；复杂/安全需求可选单轴代码质量审查（引用 CQ/CR/L，不做 Spec 审查）。当用户说"开始实现"、"写代码"、"实现这个功能"、或技术方案/契约已冻结进入实现阶段时使用。角色中立：不绑定任何具体 agent/平台角色。
---

# 实现纪律（分级）

契约/技术方案就绪后的实现环节。**核心原则：流程不因缺少工具配置而停步；工具在就检查并留证据，不在就如实记录“未检查/风险”后继续。质量/安全的强制拦截交给客户自己的 CI / 提交后校验。**

- **UI 类需求前端实现前 → 必读 `docs/ui/UI规范.md`**（项目级视觉规范：配色/字体/组件/布局，模板见 `templates/UI规范模板.md`），视觉实现以规范为基准；规范缺失 → 提示先建/更新（走 phper666-teamflow-consensus-doc / phper666-teamflow-tech-design），不静默自造视觉
- 工具检查（可选）：能力合约见 `references/tool-capabilities.md`；默认/自定义 provider 与安装提示见 `references/tool-providers.md`；配置文件 `docs/spec/tools.json`（模板 `templates/tools.json`）
- 质量知识库：`docs/quality/代码质量标准.md`（CQ-Sxxx）、`docs/quality/代码审查清单.md`（CR-xxx）、`docs/lessons/`（三硬标准经验）

## 质量基线（实现前按需读取）

1. 读 `docs/quality/代码质量标准.md` 与 `docs/quality/代码审查清单.md`（小文件；不存在则记录“质量基线未建”，继续）；
2. **查 lessons（P0）**：用 `phper666-teamflow-lesson-deposit/scripts/lessons_tool.py find --repo . --module <模块> --text "<需求/问题摘要>" [--paths <变更文件>] [--deps <依赖>] --limit 10` 检索（检索键=模块+标签/keywords+代码锚点，**需求标识只做来源追溯**；不全量加载）；只读命中 0–3 条 active，检查 `applies_to/not_applicable`；`promoted_to` 非空优先读目标 CR/CQ/工具规则/测试；
3. 记录本次实现引用了哪些 `CQ-Sxxx` / `CR-xxx` / lesson（写实现记录 `参考 lessons: L-xxxx`）；无命中写 `lessons_checked: 0`，禁止硬凑。

## 可选工具检查配置（默认不阻断流程）

读取 `docs/spec/tools.json`（**可不存在、可只配部分能力**）：

- 没配置 / 没有运行时（node/bun/python3）/ 工具没装 / 命令不可用：
  - **不阻断实现**；不自动安装；记录 `工具检查状态：未配置 / 未运行（原因）` 与对应风险；
  - 在实现/核验记录如实写 `not_configured` / `not_run`，**不得写成 pass**；
- 已配置某能力（lint / typecheck / code_review / security_scan）：
  - 用本 skill 的 `scripts/toolchain` 分发器（优先 node/bun/python3）best-effort 执行：
    ```bash
    sh <skill>/scripts/toolchain runtime
    sh <skill>/scripts/toolchain validate --config docs/spec/tools.json
    sh <skill>/scripts/toolchain preflight --config docs/spec/tools.json --level <regular|complex|security_sensitive>
    sh <skill>/scripts/toolchain run --config docs/spec/tools.json --level <级别> --capability <能力> --evidence-dir .workflow/evidence
    ```
  - `preflight` 输出中 `not_configured` / `not_required` 只记录；`blocked` / exit 2 或 exit 3 也**记录问题与原因后继续**，不停止流程；
  - 运行结果：
    - `pass` → 记录证据摘要（provider/version/exit/status/counts/severity/raw_log/evidence_file/runtime）；
    - `fail`（findings）或 `error`（exit 3）→ 记录 findings 与处置（修复 / 接受风险并说明责任人），修复后只重跑受影响能力；不自动阻断流程；
    - **配置了 `security_scan` 且发现问题，不得静默忽略**；未配置时记录“安全未在本地验证（风险）”，由客户 CI/人工承担；
  - `preflight` / `run` 的退出码仍可供客户自己的 CI/提交后钩子用作严格门禁；本流程默认只记录不拦截。
- 用户可以只配其中一两项；其余能力在记录里标 `未配置`；后续可在 `workflow-setup` 补装/补配置。

## 判级分流

按 phper666-teamflow-tech-design 判级矩阵进入：

| 级别 | 实现纪律 |
|:-----|:---------|
| **复杂** | 完整实现：TDD 核心路径 →（可选）工具检查 lint/typecheck/code_review/security_scan →（可选）单轴代码质量审查 → 测试/记录 |
| **常规** | 轻量：TDD/必要测试 +（若已配置）lint 等工具检查记录 + 工程基线三问复核 |
| **安全敏感**（密钥/权限/支付/资金/数据） | 在任一级之上：若已配置 `security_scan` 必须运行并记录/处置；未配置 → 记录“安全未本地验证风险”，不阻断流程（客户可在 CI 强制） |

> 质量/安全是目标，但**本地工具配置不是流程开关**；没有工具时把风险说清楚，而不是把流程卡死。

## 开工现场检查（所有判级必过）

写第一行代码前，先看 git 现场并对齐团队配置：

```bash
git branch --show-current   # 当前在哪个分支
git worktree list           # 有哪些 worktree
git status --short          # 工作区是否干净
```

对照 `docs/spec/团队配置.md` 的「worktree 模式」表：

- 分支开发且模式要求 worktree（`always` 一律；`auto` 的多需求并行/持续开发）→ 当前却在主仓库主工作区 → **先建 worktree（`git worktree add ../<repo>-<需求标识> feature/<需求标识>`，见 phper666-git-worktree）再动手**
- 主工作区有**不属于本需求**的未提交改动 → 先归位（stash / 提交到对应分支），不混改
- 豁免：`manual` 模式，或 `auto` 的单文件单 commit 小修 → 主目录直切可以，收尾回 main
- **不带病开工**：现场不对先归位——现场错了，后面 TDD/lint/review/核验全跑在错的底座上

## 工具执行与证据（stdout 只回摘要）

对**已配置且可用**的能力逐个执行（避免重复全量重跑）：

```bash
sh <skill>/scripts/toolchain run --config docs/spec/tools.json \
  --level <级别> --capability <lint|typecheck|code_review|security_scan> \
  --evidence-dir .workflow/evidence
```

- stdout 仅输出摘要 JSON；**原始输出不贴进对话**；
- 原始日志：`.workflow/evidence/raw/<capability>.stdout.log` / `.stderr.log`；证据 JSON：`.workflow/evidence/<capability>.json`；
- 退出码（helper 语义，供调用方/客户 CI 使用）：`0` pass；`1` findings/fail；`2` 配置/能力缺失；`3` provider 执行/解析错误；
- 本流程把上述结果**记录**在实现/核验记录，不把 exit 1/2/3 当流程阻断；若客户要在 CI 里硬卡，可自行使用退出码；
- 证据记录见 `references/tool-capabilities.md` 的字段与示例；没配置的能力写 `未配置`，执行失败写 `错误 + 原因`，禁止伪造 pass。

## 完整实现流程（复杂任务）

### 1. TDD（测试驱动，核心路径强制）

- 非平凡逻辑（分支、循环、解析器、资金/安全路径）必须 TDD：red → green → refactor
- 核心路径先写测试再实现；非核心路径可后补测试
- 例外（可不 TDD）：纯 UI、原型、migration、纯配置、框架胶水代码、自动生成代码、一次性脚本
- **测试分层**：单元测试必选（核心路径）；集成测试在跨模块/外部依赖时必选（模块协作、DB/API/文件系统/子进程真实协作）；e2e 可选（UI 主链路）

### 2. 工具检查（已配置才跑，记录证据）

- 按 `docs/spec/tools.json` 已配置的能力执行（lint / typecheck / code_review / security_scan，顺序按级别需要，可只跑部分）；
- `fail` → 修复 → 只重跑受影响能力；`error` → 排查 provider/输出格式并记录；处理结果写记录；
- 未配置/不可用 → 记录 `未配置` + 风险，继续后续步骤；
- 可只配 1–2 个能力；不要求四项齐全。

### 3. 代码质量审查（可选，复杂/安全敏感或项目要求时）

- 单轴 **代码质量**审查（不做 Spec/需求审查，不重新猜测业务规则）：
  - 可选使用 fresh-context 审查（不同 session/subagent，减少自证偏差）；平台不支持时如实记录；
  - 输入：固定点 diff（`git diff --merge-base` + 未跟踪文件）、`docs/quality/代码质量标准.md`、`docs/quality/代码审查清单.md`、按模块/需求筛选的相关 `docs/lessons/`、已运行的工具检查摘要；
  - 输出：findings 表（ID、文件:行、严重度、问题、依据 `CQ-Sxxx`/`CR-xxx`/lesson/工具规则、处置 fixed/accepted/deferred/owner）；
  - **必须引用依据**（CQ/CR/L/工具规则）；没有依据的只能作为建议/backlog，不阻断；
  - 只把 `blocker/major` 纳入处置；`minor`/建议可 deferred；
  - 最多 2 轮（初审 + delta 复核）：第 2 轮只复核原 blocker/major 是否关闭 + 修复 diff 是否引入新 blocker；仍未关闭 → 停止并报告，由人拍板；不无限往返；
  - 质量审查结果/处置写进 `docs/records/<id>-record.md`（或 `docs/records/<id>-quality-review.md` 并链接）。

### 4. 安全扫描（若已配置）

- 已配置 `security_scan` → 必须运行并记录证据；findings/errors 修复或明确记录处置，**不得静默忽略**；
- 未配置 → 记录“安全未在本地验证（风险）”，不阻断流程；客户可在 CI/提交后钩子执行硬门禁；
- 安全敏感需求建议配置；未配置只记录“安全未本地验证”风险，配置后 findings 不得静默忽略（见 `references/tool-capabilities.md`）。

## 质量/工具状态处理原则

- 工具**未配置、未安装、无 runtime** → 记录 `未配置 / 未运行` 与风险，继续流程；**不得写成 pass**；
- 工具**已配置但 findings/error** → 记录发现与处置（修复/接受风险），修复后只重跑受影响能力；不自动阻断流程；
- **不自动安装工具**；安装/补装在 `workflow-setup` Phase 1.5 或用户明确要求时进行（用户确认后执行）；
- 外部 CI / 提交后钩子已有校验 → 在记录里备注（如“外部校验：CI / 客户钩子”）；不接入、不修改客户 CI；
- `security_scan` 若配置则 findings 不得静默忽略（修复或记录处置/责任人）；完全未配置只是“未验证风险”，不阻断流程；
- 交付核验不因本地工具未配置而拒绝 Done；但必须记录未验证项/残余风险。

## 完成标准

- 复杂：测试覆盖核心路径（单测 + 该有的集成测试）+ 已配置工具的结果/缺失记录 + （若执行）质量审查 blocker/major 处置 + 证据记录
- 常规：必要测试 + 已配置 lint 等工具结果/缺失记录 + 三问复核
- 所有“未配置/未运行/失败/已接受风险”在 `docs/records/<id>-record.md` 如实记录，不伪造 pass
- 完成后进入交付核验（phper666-teamflow-story-to-contract：设计/契约/PRD/UI + QA 用例执行 + 工具/质量状态核对）

## 纪律

- **原生实现**：本 skill 为完整内化实现，不调用外部编排体系（如 feature-pipeline 等）的 skill；工具（tdd、ocr 等）只作等价 provider 引用
- 不设多轮强制循环：工具/审查 findings 修到处置完成；质量审查最多 2 轮；同一问题 2 次未决 → 人工
- 检查结果（判级结论 + 工具状态/证据 + 质量审查处置 + 测试）记录在 `docs/records/<id>-record.md`（两节：实现记录 + 核验记录）；`<id>` 与技术方案（docs/design/）同 id——优先后端实现子任务 key，无 ticket 用子需求编号
- **散任务类留痕**（无 id/契约，见需求分类路由「散任务类」）：复杂/有价值的散任务（复杂 Bug/重构/优化）→ `docs/records/[模块][类型]-<描述slug>-record.md`（同两节：判级+改动+验证）；调研 → 产出 ADR（docs/spec/decisions/）+ 结论回写共识；常规散任务 → git commit + tracker 状态即可，不强求 record 文档
- 实现中发现的契约/共识语义问题 → 走对应闭环（契约走 phper666-teamflow-story-to-contract 更新流程，共识走 phper666-teamflow-consensus-scan Q-items），不静默绕过
- 可复用的实现决策/踩坑 → 候选 lessons（phper666-teamflow-lesson-deposit 三硬标准）；重复问题升级到 `docs/quality` 审查清单/标准或工具规则
- 上下文纪律：不内联 provider 目录/原始日志；不把工具原始输出倒进上下文；质量基线/lessons 用 `lessons_tool.py find` 按模块+标签/keywords+代码锚点检索（需求标识只做来源追溯），最多读 0–3 条命中项，不全量加载
