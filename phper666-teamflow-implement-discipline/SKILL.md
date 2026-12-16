---
name: phper666-teamflow-implement-discipline
metadata.source: https://github.com/phper666/ai-workflow-skills
description: 实现纪律（分级执行）：按 docs/spec/tools.json 的工具链能力槽位（lint/typecheck/code_review/security_scan）执行——复杂需求完整流水线（TDD 核心路径 → lint → typecheck → code_review → security_scan），常规需求轻量检查（lint 单次 + 工程基线三问复核），安全敏感需求强制安全扫描（不可豁免）。实现前必须通过 scripts/toolchain preflight；provider 可按配置替换/fallback，缺 required 能力硬阻断；原始日志只落磁盘，stdout 只回摘要。原生实现，不依赖任何外部 skill 编排。当用户说"开始实现"、"写代码"、"实现这个功能"、或技术方案/契约已冻结进入实现阶段时使用。角色中立：不绑定任何具体 agent/平台角色。
---

# 实现纪律（分级）

契约/技术方案就绪后的实现环节。**核心原则：能力可替换，纪律不能跳——实现前 preflight 必须通过，required 能力缺失阻断，安全敏感不可豁免。**

- **UI 类需求前端实现前 → 必读 `docs/ui/UI规范.md`**（项目级视觉规范：配色/字体/组件/布局，模板见 `templates/UI规范模板.md`），视觉实现以规范为基准；规范缺失 → 提示先建/更新（走 phper666-teamflow-consensus-doc / phper666-teamflow-tech-design），不静默自造视觉
- 工具链合约见 `references/tool-capabilities.md`；默认 provider / 自定义适配见 `references/tool-providers.md`
- 配置单一源：`docs/spec/tools.json`（由 phper666-teamflow-workflow-setup Phase 1.5 生成；模板 `templates/tools.json`）

## 判级分流

按 phper666-teamflow-tech-design 判级矩阵进入：

| 级别 | 实现纪律 |
|:-----|:---------|
| **复杂** | 完整流水线：TDD（核心路径）→ lint → typecheck → code_review；security_scan 按 `required_for`（安全敏感强制，有绑定建议执行） |
| **常规** | 轻量：lint 单次 + 工程基线三问复核（typecheck/code_review 若 `required_for` 包含常规也须执行） |
| **安全敏感**（密钥/权限/支付/资金/数据） | 在任一级之上**强制 security_scan（永不豁免）**，保留安全证据 |

## 工具链能力 preflight（实现前置，所有判级必过）

写第一行代码前先跑能力 preflight（读取 `docs/spec/tools.json`，按级别检查 `required_for`）：

```bash
sh <skill>/scripts/toolchain preflight --config docs/spec/tools.json --level <regular|complex|security_sensitive>
```

`<skill>` = 本 skill 目录（安装后即 `<skills_dir>/phper666-teamflow-implement-discipline`）；`scripts/toolchain` 是分发器，按 node → bun → python3 自动选择（任一即可；无第三方依赖）；证据记录 `runtime`/`runtime_version`。

- **退出码 0** → 进入开工现场检查与实现；
- **退出码 2** → **不得写第一行业务代码**：按输出 `blocked[].hint` 安装/绑定 provider、更新 `docs/spec/tools.json` 后重跑；若没有任何运行时（node/bun/python3），先安装任一后重跑；
- `docs/spec/tools.json` 缺失/未校验 → 停止实现，提示跑 `phper666-teamflow-workflow-setup` Phase 1.5（四个槽位必须选择；security_scan 不可豁免）；
- provider 自动解析顺序：`provider → fallback`（fallback 只能同 capability；被使用则 `fallback_used: true`）；
- 非安全能力仅允许配置显式 `waived: true` + `waiver_reason`（setup 已向用户确认）；`security_scan` 永不豁免。

## 开工现场检查（实现第一步，所有判级必过）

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

每个能力独立运行（多次 `run` 分别写证据，避免全量重跑）：

```bash
sh <skill>/scripts/toolchain run --config docs/spec/tools.json \
  --level <级别> --capability <lint|typecheck|code_review|security_scan> \
  --evidence-dir .workflow/evidence
```

- stdout 仅输出摘要 JSON（`provider`/`version`/`fallback_used`/`status`/`exit_code`/`counts`/`severity_counts`/`raw_log`/`evidence_file`）；**原始输出不贴进对话**；
- 原始日志：`.workflow/evidence/raw/<capability>.stdout.log` / `.stderr.log`；证据 JSON：`.workflow/evidence/<capability>.json`；
- 退出码：`0` pass；`1` findings/fail（修复后重跑该能力）；`2` 配置/缺 required 能力（阻断）；`3` provider 执行/解析错误（**不得当作通过**）；
- 实现/核验记录只写 4–6 行能力证据表（字段与示例见 `references/tool-capabilities.md`），不复制原始输出。

## 完整流水线（复杂任务）

### 1. TDD（测试驱动，核心路径强制）

- 非平凡逻辑（分支、循环、解析器、资金/安全路径）必须 TDD：red → green → refactor
- 核心路径先写测试再实现；非核心路径可后补测试
- 例外（可不 TDD）：纯 UI、原型、migration、纯配置、框架胶水代码、自动生成代码、一次性脚本
- **测试分层**：单元测试必选（核心路径）；集成测试在跨模块/外部依赖时必选（模块协作、DB/API/文件系统/子进程真实协作）；e2e 可选（UI 主链路）

### 2. lint + typecheck（单遍）

- 按 `docs/spec/tools.json` 的 `lint` / `typecheck` 能力槽位运行 provider（默认处方 eslint / tsc，可替换为客户已有工具）
- 依次执行 `scripts/toolchain run --capability lint`、`--capability typecheck`（当前级别 required_for 要求哪个就跑哪个）
- 报错 → 修复 → 重跑干净；编译 error → 退回实现，修复后再继续；`exit 3` 先修 provider/输出格式

### 3. code_review

- 按 `code_review` 能力槽位运行 provider（默认 ocr；也可替换 SonarQube / 团队 review wrapper / AI review，见 `references/tool-providers.md`）
- 高/中问题 → 修复 → 重跑 `code_review` 到无新增问题（有终止条件，不无限循环）
- **solo 场景 AI review 明确算数**，证据记录在核验记录；`exit 2/3` 不得当作通过

### 4. security_scan（安全敏感强制）

- 按 `security_scan` 能力槽位运行 provider（默认 semgrep；等价工具 gitleaks/trivy/依赖扫描/CodeQL 等通过 provider 绑定）
- 普通需求：若 `required_for` 不包含当前级别且未绑定 provider，可跳过（not_required）；若已绑定建议执行
- **安全敏感需求：永远必须，不可 waived / 不可 waiver**；缺工具必须安装或绑定等价工具
- findings / errors → 修复 → 重跑；`exit 3` 不得当作通过

## 工具降级 / 豁免原则（能力槽位）

- 当前级别 `required_for` 内的能力没有可用 provider（provider 与 fallback 的 detect 都失败）→ **preflight exit 2 阻断**，不得静默跳过；不得把 required 降级成风险记录。
- provider 执行超时/崩溃/输出解析失败 → exit 3（status=error），不得当作 pass；修复 provider 后重跑。
- `fallback` 只允许同 capability 的备用 provider；使用后记录 `fallback_used: true`。
- 非安全能力只有在配置显式 `waived: true` + `waiver_reason`（setup 已确认）才可跳过；记录豁免理由。
- **`security_scan` 永不豁免**：validate 对 `waived` / `waiver: allowed` 直接判非法；缺工具必须安装或绑定等价工具。
- `not_required`（当前级别不在 `required_for`）可跳过，但不得据此绕过安全敏感要求。
- 旧规则“工具缺失 → 跳过 + 记风险项”仅适用于非 required 能力；required 能力一律硬阻断。

## 完成标准

- 复杂：测试覆盖核心路径（单测 + 该有的集成测试）+ 能力证据：`lint` pass、`typecheck` pass、`code_review` pass/无新增高·中问题、`security_scan` pass（required 或已绑定；安全敏感必须）
- 常规：`lint` pass + 三问复核通过 + 证据表
- 所有 required 能力证据写入 `docs/records/<id>-record.md`；`security_scan` 永无豁免记录
- 完成后进入交付核验（phper666-teamflow-story-to-contract：设计/契约/PRD 三层核验）

## 纪律

- **原生实现**：本 skill 为完整内化实现，不调用外部编排体系（如 feature-pipeline 等）的 skill；工具（tdd 方法论、ocr 等）只作等价 provider 引用
- 不设多轮强制循环：lint/review/security 各一遍，findings 修到 pass；修复后只重跑受影响能力，不搞轮次仪式
- 检查结果（判级结论 + 工具链能力证据表 + 测试）记录在 `docs/records/<id>-record.md`（两节：实现记录 + 核验记录；核验结论与风险项记核验记录节），交付核验时核对（执行钩子）；`<id>` 与技术方案（docs/design/）同 id——优先后端实现子任务 key，无 ticket 用子需求编号
- **散任务类留痕**（无 id/契约，见需求分类路由「散任务类」）：复杂/有价值的散任务（复杂 Bug/重构/优化）→ `docs/records/[模块][类型]-<描述slug>-record.md`（同两节：判级+改动+验证）；调研 → 产出 ADR（docs/spec/decisions/）+ 结论回写共识；常规散任务 → git commit + tracker 状态即可，不强求 record 文档
- 实现中发现的契约/共识语义问题 → 走对应闭环（契约走 phper666-teamflow-story-to-contract 更新流程，共识走 phper666-teamflow-consensus-scan Q-items），不静默绕过
- 可复用的实现决策/踩坑 → 候选 lessons（phper666-teamflow-lesson-deposit 三硬标准）
- 上下文纪律：不内联 provider 目录/原始日志；`docs/spec/tools.json` 只读所需槽位摘要；原始输出落 `.workflow/evidence/raw/`
