---
name: phper666-teamflow-bugfix
metadata.source: https://github.com/phper666/ai-workflow-skills
description: 发布/预发环境 BUG 修复独立流程（不绑定环境数量，默认示例 staging，也可 test/uat/preprod 等）：按 bug ticket 从发现 bug 的目标环境对应发布基线（tag/commit）拉 fix 分支 → 复现并记录证据 → TDD/回归修复 → PR CI review → 计算/创建 version+patch.x 版本 tag（人工发版到目标环境）→ 产品/QA 验证关单；另含团队启用时的生产 hotfix 最小 runbook。不强制共识/契约/Design 四件套，不影响需求主流程；若 bug 暴露规则/契约问题反向走 Q-item/变更传播。当用户说"修 staging bug"、"预发 bug"、"bugfix"、"patch 发版"、"patch.x"、"staging 验证失败"、"生产 hotfix"时使用。角色中立。
---

# 独立 BUG 修复流程（发布/预发环境；staging 为默认示例）

适用：产品/QA 在任一发布验证环境（团队可自定义环境名：test / uat / preprod / staging 等，不限环境数量；下文称「目标环境」）发现 bug、已有 bug ticket，且为**实现 bug**（共识/契约/设计正确，代码偏差）。发布环境 bug 一律走本流程，不得用轻量散任务通道。
不适用：非发布环境（本地/开发中/未发布分支）bug → 走轻量通道或需求实现；需求规则歧义或接口契约错误、DB schema/migration 或对外契约变更 → 先走 Q-item/变更传播更新共识/契约/QA/Design，再修代码；纯技术重构/优化不走本流程。

- **项目定制优先级**：执行前先读 `<docs_root>/docs/spec/flows/bugfix.md`（`workflow-setup`/`layout_setup.py apply` 自动 seed `core/templates/bugfix-flow.md`，已存在不覆盖；模板说明见 `references/bugfix-flow-custom-template.md`）；其次读 `docs/spec/团队配置.md` 的 `## 发布环境` / `## Hotfix 流程` 与项目 `AGENTS.md`「项目专属」；未覆盖的部分才用本 skill 与 `references/hotfix-flow.md` 通用默认。硬底线（不自动关单/不伪造证据/远程写确认/高风险责任人确认）不可被覆盖。

## 角色与硬边界

- BUG ticket 仍指派给对应**后端/前端开发负责人（人）**；AI 是开发辅助，不自动接管 ticket、不自动关闭 ticket、不自动发版生产。
- **发版/发布目标环境仍人工操作**；脚本只帮助计算/创建补丁 tag（需显式确认）、生成发布说明/检查清单。
- 修复分支必须从 **bug 所在目标环境的发布基线（优先版本 tag；无 tag 时用该环境部署 commit/构建号）** 拉出，不混入该环境未发布代码；禁止基于 main 修复后直接 patch。
- **PR 目标分支**：默认 `main`（若团队在 `团队配置.md` 明确启用 release 维护分支，则合到该分支并同步回 main）；合并仍遵循团队合并模式（full/semi/manual），合并后清理 `fix/<ticket-key>` 分支/worktree。
- 质量门禁：复现证据 + 回归测试 + PR CI 自动 review 通过 + 人工代码 review；修复不通过不得 patch 发版。

## 环境与发布基线约定（不绑固定环境模型）

- 环境数量和命名由团队决定：可以只有 dev/test/prod，也可以有 test/uat/preprod/staging/prod 或多套并行环境；流程不假设固定两个环境，也不要求必须有 staging。
- **目标环境** = bug ticket 记录的发现环境；ticket 未写时先问 QA/用户，不默认猜。若 `docs/spec/团队配置.md` 含 `## 发布环境`（环境标识/用途/发布引用/验证方），以该配置为准；未配置时按团队口头约定并在 ticket 记录。
- **发布基线** = 该目标环境当前已部署版本标识（优先 git tag，其次部署 commit/构建号/流水线记录）；同一团队不同环境可有不同基线。`fix/<ticket-key>` 从该基线拉。
- `patch_version.py next --base <该环境发布版本号/tag>` 计算下一个 patch（脚本只接受版本格式如 `v1.2.3`；目标环境只有部署 commit/构建号时仅用于拉分支，版本号按团队最近发布版本传入）；验证通过后按团队发布流水线晋级到后续环境/生产（跳过或合并环境也按团队流程），不预设必须且仅有两个环境。
- 目标环境 hotfix 按通用流程见 [references/hotfix-flow.md](references/hotfix-flow.md)（不绑定语言/构建平台/云平台；团队按自身环境配置，可在 `docs/spec/团队配置.md` 的 `## Hotfix 流程` 写差异）；人工操作（找环境 tag/commit、触发构建/发布、环境验证、合回开发主干确认、关单）由人执行；打 tag/push 需显式确认，配置好 GPG/remote 凭证时 AI 可直接执行命令（失败先排查配置/权限）。

## BUG 归属与指派（QA 提单 → 确认 → assign）

1. **QA 提单（人工）**：先由 QA 识别范围（模块/环境/现象），在 PM 载体创建 bug ticket（字段：发现环境、该环境发布基线 tag/commit、复现、期望/实际、证据）；`local-file` 按 `core/templates/ticket.md` 写 `docs/spec/tickets/`。当前没有自动创建 bug ticket 的命令（`ticket_ai.py` 只创建需求产品 ticket/子任务）；AI 可协助整理/校验字段，不代替 QA 确认；不直接猜负责人。
2. **AI 预判归属与候选**：
   - 属于需求内 bug → 读该需求 `inputs/<slug>.json`（`owners` + 最新 `workstreams`）与对应 ticket（`模块/需求标识/工作流`），给出候选负责人（成员 id）+ 依据（工作流/最近提交/模块边界）；
   - 独立线上 bug（无对应需求）→ 读代码归属/模块 + 团队 `roles` 候选名册给出候选，**不自动拍板**；
   - 边界不清/跨团队 → 依据 `cross_team` 双方对接人（`contact`/`our_contact`）对账，定责后指派，争议升级到 `lead`/双方负责人。
3. **QA/负责人确认** → 按成员目录 `accounts[platform]` 得到平台账号 → assign（回读确认已挂上；缺账号报 `MISSING_PLATFORM_ACCOUNT`，`local-file` 写姓名+负责人ID）。未确认前保持未指派。脚本入口（确定性、只提议不拍板）：
   - 候选：`python3 scripts/bug_assign.py propose --repo <docs-repo> --business <id|alias> [--slug <需求标识>] [--role be|fe|qa|pm] [--ticket-key <KEY>]`（有 `--slug` 读 inputs 的 owners/workstreams；无 slug 读团队 `roles` 名册；`requires_confirmation=true`）
   - 指派：`python3 scripts/bug_assign.py assign --repo <docs-repo> --business <id|alias> --member <成员id> --ticket-key <KEY> [--confirm]`（local-file 预览→`--confirm` 改工单并回读；外部载体预览返回含平台账号的 adapter 载荷，确认后返回 `ASSIGN_ADAPTER_REQUIRED` 提示交由平台 adapter 执行；离职 `MEMBER_LEFT`、缺账号 `MISSING_PLATFORM_ACCOUNT` 直接拒绝）
4. **换人/离职处理**：成员 `status=left` 时 `workflow_config.py impact --member <id>` 列出全部引用，由负责人人工把未完成 ticket 转派给新的 owner（`ticket_ai.py apply --sync-assignees --confirm` 只改未完成票；已完成保留历史）；请假不改目录，只临时改未完成 ticket。

## 标准流程

1. **读 bug ticket / 证据**：ticket key、目标环境、该环境发布基线 tag/commit（或构建号）、复现步骤、日志/截图、期望/实际、影响范围；确认 bug 属于该目标环境已发布版本。
2. **拉修复分支**：从该目标环境发布基线拉 `fix/<ticket-key>`（例：`git switch -c fix/DH-12 <baseline-tag>`；无 tag 时用记录的部署 commit）；记录基线 commit。worktree 可用（推荐并行时）。
3. **复现与定位**：
   - 在本地/测试环境按 ticket 复现；保存最小复现步骤/日志；
   - 记录根因（代码 bug / 遗漏边界 / 并发/数据问题）；
   - 同一前提连续两次修复仍失败同一门禁时，停止叠补丁：写出该前提并核对（必要时升级评审/共识），先减复杂度再修；
   - 如果发现是规则/契约问题，停止“只改代码”：先走 `phper666-teamflow-consensus-scan` 建/更新 Q-item → 回写共识 → `phper666-teamflow-change-propagation` 更新契约/QA/Design（必要时 Design Review），再继续修复。
4. **TDD 修复 + 回归**：
   - 先写能复现 bug 的失败回归测试（非平凡逻辑必须 TDD），修复前运行并确认按预期原因失败（保存测试名/失败输出）；
   - 不可行时（如纯 UI/生产专属/高成本集成/无可靠自动化）改用最接近的可执行回归检查（复现命令、日志/快照断言、聚焦集成）并记录未红原因；宁可不写坏测试；
   - 最小修复，补回归/边界测试；禁止改/放宽既有断言迁就实现（需求/契约变更除外并注明依据）；
   - 运行受影响测试/本地校验；检查是否回归影响同模块其他行为；flaky 尽量确定性并记录信号。
5. **PR + CI review**：
   - 提交到修复分支并提 PR（目标按上条 PR 目标分支约定）；commit/PR 必须按 `phper666-git-commit`/`git-pr` 写 `Refs: <ticket.url>`（或 local-file canonical_ref；需求内 bug 先确保 inputs 映射可用并由 `commit_ticket_check.py` 校验；独立 bug 无 inputs 映射时 checker 跳过强校验，仍须手写 Refs；禁止用 `Closes/Fixes` 自动关单）；
   - 触发仓库 PR CI/自动代码 review 脚本，修复所有 blocker/major；
   - 人工代码 review/approve；记录 PR、CI 结果、测试证据；
   - 分支同步/PR 合并遇 merge/rebase 冲突 → 按 `phper666-git-resolve-conflicts` 解决后继续，不绕过证据门禁。
6. **Patch 版本计算/打 tag**：
   ```bash
   # 计算下一个 patch 版本（--base 传目标环境发布版本号/tag，如 v1.2.3；默认 <base>-patch.N；--style plus 可选）
   python3 <skills_root>/phper666-teamflow-bugfix/scripts/patch_version.py next \
     --base v1.2.3 --repo . --style dash
   # 用户明确确认后加 --create-tag --confirm 创建本地 tag（脚本不 push/发版）
   ```
   - 同一基线多次修复：`patch.1`、`patch.2` 依现有 tag 累加，不能复用/覆盖旧号；
   - 版本/tag 规则按团队实际发布规范配置（`dash`: `v1.2.3-patch.1`；`plus`: `v1.2.3+patch.1`；`hotfix`: `0.0.83-hotfix.1`，通用 hotfix 流程用）；
   - 脚本只在显式 `--confirm` 时创建本地 git tag；不 push、不部署。
7. **人工 patch 发版到目标环境**：
   - 按团队发布流程构建 patch 包并发布到发现 bug 的目标环境（以及团队约定的后续验证环境）；
   - 产品/QA 在目标环境按原 bug 场景 + 回归场景验证；
   - 验证失败 → 继续修复 → 下一 `patch.x+1`，重新验证；不得静默覆盖旧 patch。
8. **关闭与留痕**：
   - 验证通过后由产品/QA 人工关闭 bug ticket；
   - 修复记录（ticket/PR/commit/tag/测试证据/根因/影响/验证结果）写入 bug ticket 评论或 `docs/records/<ticket>-bugfix-record.md`（如团队需要）；
   - 若发现可复用经验，按 `phper666-teamflow-lesson-deposit` 三硬标准沉淀。

## Hotfix 流程（通用，详见 [references/hotfix-flow.md](references/hotfix-flow.md)）

> 通用流程不绑定语言/构建平台/云平台：目标环境、版本文件、构建/发布平台、开发主干均按团队实际配置（reference 内含可配置项表、Ticket 输入、AI+人工流程图与通用性边界）。人工步骤（找环境 tag/commit、构建平台操作、发布与验证、合回开发主干确认、关单）由人执行；打签名 tag 可在显式确认后由 AI 自动化；AI 辅助分支/版本号/修复/测试/命令与检查清单。

1. **确认目标环境基线（人工）**：在目标环境找当前部署 tag 或对应 commit；tag 与构建代码不一致时用 commit id 拉分支；记录基线；确认 bug ticket 内容/证据。
2. **读取 ticket + 拉 hotfix 分支（AI 辅助）**：AI 读取 bug ticket（描述、复现、期望/实际、日志、基线、验收要求）作为修复输入，信息不足先问 QA/用户；从基线 tag/commit 拉 `hotfix/<base_tag>-hotfix.<X>`（带 `hotfix/` 前缀、以 `-hotfix.<X>` 结尾）。默认一 ticket 一 hotfix：首个 bug 从环境 tag 拉 `hotfix/<base_tag>-hotfix.1`；第二个 bug 从上一 `hotfix/<base_tag>-hotfix.1` 分支/tag 拉 `hotfix/<base_tag>-hotfix.2`，依此类推（后者默认包含前者修复）；`patch_version.py next --base <base_tag> --style hotfix` 可算下一个序号。
3. **改版本 + 修复（AI）**：按项目实际版本文件（如 Maven `pom.xml` 含子 module、前端 `package.json`、其他语言对应版本文件）改为 `<base_tag>-hotfix.<X>`（无统一版本字段可跳过）；基于 ticket 做复现/TDD/回归；规则/契约问题先走 Q-item/变更传播；commit/push 由人工确认。
4. **打 tag / 构建 / 发布验证（AI/人工）**：该 ticket 修复提交后即可打签名 tag `<base_tag>-hotfix.<X>`（一 ticket 一 hotfix，不需等其它 ticket）；AI 可在显式确认后校验 tag、创建本地签名 tag 并执行 `git push origin <tag>`（本地 GPG/remote 凭证配置好即可；失败先排查 GPG/remote 凭证/分支保护，不假设必须人工）；push 属远程写，执行前按 git 纪律显式确认。构建平台新建构建分支选 hotfix 分支触发构建（无权限找发布/运维工程师）→ 发布者触发目标环境发布 plan/流水线 → 验证通过；tag 后追加提交需删本地+远端 tag 重打（或按团队 CI 自动打 tag 规范）。
5. **合回开发主干（人工确认，AI 辅助版本修改）**：验证通过后按项目/团队约定恢复开发态版本并合回开发主干（如采用 SNAPSHOT 的项目：建 `hotfix-to-dev` 类临时分支，version 改回 `x.x.(x+1)-SNAPSHOT` 后合入 `v1-dev`/`main`；开发主干自动同步测试分支则不再单独管测试分支）；合并/PR 由人工确认。
6. **收尾（人工）**：ticket 由负责人确认关闭 + 留痕/复盘；可复用经验按 `phper666-teamflow-lesson-deposit`；线上问题适合撤销时仍可先按 `phper666-git-rollback` revert 止血（保留历史，不 reset 已推送分支）。

## 契约/文档更新判断

| Bug 性质 | 契约/Design 更新 |
|:--|:--|
| 纯实现 bug（规则/契约正确，代码错） | 不更新；补代码+回归测试；QA 缺场景则补 `docs/qa/` 用例 |
| QA 漏测场景 | 不改契约；补 QA 验收用例矩阵 |
| 规则歧义/契约错误（接口、字段、状态、错误码、权限） | **必须更新**：Q-item → 共识升版本 → 变更传播 → 契约/OpenAPI + QA + Design 同步 → 再 patch；禁止用 patch 绕过契约 |
| 主动变更行为/接口或 DB schema/migration | 走需求/契约/变更流程，不走纯 bugfix |
| 命中硬条件（跨模块/数据/权限/资金/安全/状态机/幂等/事务/外部集成） | 仍走 bugfix 入口，但须对应责任人/架构师确认 + 回滚/验证方案，`security_scan` 已配置必须运行记录；高风险非纯 bug 或需改契约/Design 先走变更传播/设计评审（frozen） |

## 产出检查

- [ ] bug ticket 目标环境/发布基线/复现/期望/实际明确
- [ ] fix 分支从目标环境发布基线（tag/commit）拉出并记录
- [ ] 失败测试/复现证据 + 修复 + 回归测试通过
- [ ] PR CI / 自动 review 通过 + 人工 review
- [ ] 下一个 `patch.x` 版本 tag 计算/创建正确（无重复覆盖）
- [ ] 人工发目标环境 + 产品/QA 验证通过
- [ ] bug ticket 关闭 + 证据留痕
- [ ] 若规则/契约为根因：共识/契约/QA/Design 已同步更新并复核
