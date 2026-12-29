---
name: phper666-teamflow-bugfix
metadata.source: https://github.com/phper666/ai-workflow-skills
description: 发布/预发环境 BUG 修复独立流程（不绑定环境数量，默认示例 staging，也可 test/uat/preprod 等）：按 bug ticket 从发现 bug 的目标环境对应发布基线（tag/commit）拉 fix 分支 → 复现并记录证据 → TDD/回归修复 → PR CI review → 计算/创建 version+patch.x 版本 tag（人工发版到目标环境）→ 产品/QA 验证关单；另含团队启用时的生产 hotfix 最小 runbook。不强制共识/契约/Design 四件套，不影响需求主流程；若 bug 暴露规则/契约问题反向走 Q-item/变更传播。当用户说"修 staging bug"、"预发 bug"、"bugfix"、"patch 发版"、"patch.x"、"staging 验证失败"、"生产 hotfix"时使用。角色中立。
---

# 独立 BUG 修复流程（发布/预发环境；staging 为默认示例）

适用：产品/QA 在任一发布验证环境（团队可自定义环境名：test / uat / preprod / staging 等，不限环境数量；下文称「目标环境」）发现 bug、已有 bug ticket，且为**实现 bug**（共识/契约/设计正确，代码偏差）。
不适用：需求规则歧义或接口契约错误 → 先走 Q-item/变更传播更新共识/契约/QA/Design，再修代码；纯技术重构/优化不走本流程。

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
- `patch_version.py next --base <该环境发布基线>` 计算下一个 patch；验证通过后按团队发布流水线晋级到后续环境/生产（跳过或合并环境也按团队流程），不预设必须且仅有两个环境。
- 生产 hotfix 仍是团队可选扩展；不启用时只走发布环境 bugfix 主线。

## BUG 归属与指派（QA 提单 → 确认 → assign）

1. **QA 提单**：先由 QA 识别范围（模块/环境/现象），提交 bug ticket（字段：发现环境、该环境发布基线 tag/commit、复现、期望/实际、证据）；不直接猜负责人。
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
   - 提交到修复分支并提 PR（目标按上条 PR 目标分支约定）；commit/PR 必须按 `phper666-git-commit`/`git-pr` 写 `Refs: <ticket.url>`（或 local-file canonical_ref；先确保 bug ticket 映射可用，禁止用 `Closes/Fixes` 自动关单）；
   - 触发仓库 PR CI/自动代码 review 脚本，修复所有 blocker/major；
   - 人工代码 review/approve；记录 PR、CI 结果、测试证据；
   - 分支同步/PR 合并遇 merge/rebase 冲突 → 按 `phper666-git-resolve-conflicts` 解决后继续，不绕过证据门禁。
6. **Patch 版本计算/打 tag**：
   ```bash
   # 计算下一个 patch 版本（--base 传目标环境发布基线 tag/版本；默认 <base>-patch.N；--style plus 可选）
   python3 <skills_root>/phper666-teamflow-bugfix/scripts/patch_version.py next \
     --base v1.2.3 --repo . --style dash
   # 用户明确确认后加 --create-tag --confirm 创建本地 tag（脚本不 push/发版）
   ```
   - 同一基线多次修复：`patch.1`、`patch.2` 依现有 tag 累加，不能复用/覆盖旧号；
   - 版本/tag 规则按团队实际发布规范配置（`dash`: `v1.2.3-patch.1`；`plus`: `v1.2.3+patch.1`）；
   - 脚本只在显式 `--confirm` 时创建本地 git tag；不 push、不部署。
7. **人工 patch 发版到目标环境**：
   - 按团队发布流程构建 patch 包并发布到发现 bug 的目标环境（以及团队约定的后续验证环境）；
   - 产品/QA 在目标环境按原 bug 场景 + 回归场景验证；
   - 验证失败 → 继续修复 → 下一 `patch.x+1`，重新验证；不得静默覆盖旧 patch。
8. **关闭与留痕**：
   - 验证通过后由产品/QA 人工关闭 bug ticket；
   - 修复记录（ticket/PR/commit/tag/测试证据/根因/影响/验证结果）写入 bug ticket 评论或 `docs/records/<ticket>-bugfix-record.md`（如团队需要）；
   - 若发现可复用经验，按 `phper666-teamflow-lesson-deposit` 三硬标准沉淀。

## 生产 hotfix（团队启用时，最小 runbook）

> 原团队流程未定义正式环境紧急 hotfix；团队启用生产事故修复时按以下最小流程，不改变发布环境 bugfix 主线。

1. **止血判断**：优先 `phper666-git-rollback` revert 最近引入问题的合并提交（保留历史）；无法 revert 或需前向修复才走 hotfix。
2. **拉分支**：从生产对应 tag 拉 `hotfix/<ticket-key>`，记录基线 commit；不混入未发布改动。
3. **最小修复 + 回归证据**：同上 TDD/复现证据、回归测试、受影响检查；涉及权限/数据/资金必须人工评审确认。
4. **PR + CI/review**：目标分支默认 main（+ 已启用的发布维护分支），按团队合并模式合并；不绕过 PR。
5. **发布与 tag**：人工发布并验证生产；补 `patch.x`/发布 tag（脚本仅计算/确认后打本地 tag，不自动 push/部署）；ticket 由负责人确认后关闭。
6. **复盘**：根因、止血/回滚、监控/测试缺口写入记录；可复用经验按 lesson-deposit 沉淀。

## 契约/文档更新判断

| Bug 性质 | 契约/Design 更新 |
|:--|:--|
| 纯实现 bug（规则/契约正确，代码错） | 不更新；补代码+回归测试；QA 缺场景则补 `docs/qa/` 用例 |
| QA 漏测场景 | 不改契约；补 QA 验收用例矩阵 |
| 规则歧义/契约错误（接口、字段、状态、错误码、权限） | **必须更新**：Q-item → 共识升版本 → 变更传播 → 契约/OpenAPI + QA + Design 同步 → 再 patch；禁止用 patch 绕过契约 |
| 主动变更行为/接口 | 走需求/契约变更流程，不走纯 bugfix |
| 涉及跨模块/数据/权限/资金/安全 | 需对应责任人/架构师确认，补回滚/验证方案；高风险非纯 bug 走设计评审 |

## 产出检查

- [ ] bug ticket 目标环境/发布基线/复现/期望/实际明确
- [ ] fix 分支从目标环境发布基线（tag/commit）拉出并记录
- [ ] 失败测试/复现证据 + 修复 + 回归测试通过
- [ ] PR CI / 自动 review 通过 + 人工 review
- [ ] 下一个 `patch.x` 版本 tag 计算/创建正确（无重复覆盖）
- [ ] 人工发目标环境 + 产品/QA 验证通过
- [ ] bug ticket 关闭 + 证据留痕
- [ ] 若规则/契约为根因：共识/契约/QA/Design 已同步更新并复核
