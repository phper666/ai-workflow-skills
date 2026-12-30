---
name: phper666-git-pr
metadata.source: https://github.com/phper666/ai-workflow-skills
description: "git PR 合并流程：feature/<需求标识> 分支开发完要合到主分支（提 PR / 合并需求 / 合并代码到主分支 / merge / PR）场景使用，也用于「刚才那个 PR 合了吗？合了就继续」这类检测 PR 是否已合并的继续对话。按团队配置的合并模式（full/semi/manual）自动走对应流程：full = AI 提 PR + AI 自己 merge；semi = AI 提 PR + 等人工 approve + AI 检测合并；manual = AI 提 PR + 人工全权 merge + AI 检测合并。push/提 PR 前做最小检查（只跑受影响测试、修复再 push、禁 raw force，有 CI 则 PR 后查 CI）。合并前要求交付就绪核验通过（顺序 B：ticket 保持 Verify，合并后 QA/staging 上线验收再移 Done），运行 merge-readiness 与 slug 唯一性 gate。合并后清理已合并分支。git PR/合并场景强制使用本 skill；若本地有其他同类 skill，团队模式默认用本 skill（用户显式指定别的 skill 除外）。角色中立：不绑定任何具体 agent/平台角色。"
---
# git PR 合并流程
feature 分支合到主分支：先读合并模式，按模式走流程。**三模式只区别「谁按 merge」**；semi/manual merge 非 AI 自做，必须检测合并；full 不需要（AI 自己合，结果自知）。
## 触发时机
- `feature/<需求标识>` → 主分支；用户说“提 PR / 合并需求 / 合并代码到主分支 / merge”；或检测上一步 PR 是否已合并。
- `fix/<ticket-key>` / `hotfix/...`（含通用 `hotfix/<base_tag>-hotfix.<X>` 或多 ticket 子分支 `hotfix/<ticket-key>`）的合并按 `phper666-teamflow-bugfix` 的证据门禁与团队合并模式执行；不套用 feature 的交付就绪文档门禁，但仍遵守 push 前检查、CI、review、合并后清理。
## 合并前置门：交付就绪核验通过（强制，顺序 B）
**开发完 → 交付就绪核验通过（ticket 保持 Verify）→ merge-readiness + PR 合并 → test/staging QA + 上线验收 → ticket Done**。
- 绑 ticket 需求：ticket 在 Verify（核验中）→ 先跑 `phper666-teamflow-story-to-contract` 的「交付就绪核验（合并前）」；通过后运行 `merge-readiness.py`，缺一不合并。**核验通过不把 ticket 置 Done**；Done 仅在合并后 QA/staging 上线验收通过且用户/产品负责人明确确认后设置。
- **PR/commit ticket 强关联**（存在 `docs/spec/inputs/<slug>.json` 的 `ticket` 映射时强制）：PR 描述必须包含当前 ticket 映射的 `Refs: <ticket.url>`（local-file 用 canonical_ref），同一提交范围每个 commit 也必须带；用 `scripts/commit_ticket_check.py --repo <code-repo> --base <base> --head HEAD --pr-body-file <file>` 校验，失败禁止合并；**产品 ticket 禁止 `Closes/Fixes/Resolves`**（合并后验收才 Done），只用 `Refs:`。
- 无 ticket 的散任务/小修：仅限不触碰高风险条件（鉴权/权限、支付/资金、PII/合规、DB migration、对外/跨模块契约、关键状态机/幂等/事务）的极小改动；无文档门禁，正常 PR（仍走 push 检查/CI/review）。
- 核验与合并前检查在 feature worktree 做（不通过直接修），保证主分支只进满足就绪门禁的代码；PR review 后若代码/契约变动，重跑受影响检查。
## 工具降级链（PR 适配器）
PR 操作按 `adapters/pr-tool.md`（托管平台 PR 工具适配器）执行，**任何一级失败都显式报告，禁止静默换路径**：
1. 优先使用托管平台 CLI；
2. CLI 不可用 → 托管平台工具适配器；
3. 均不可用 → 显式报告 + 问用户（解决工具还是本地 merge 兜底）；**用户明确同意才本地 merge**——本地 merge = 绕过 PR（无 PR 记录、检测合并失效、semi/manual 语义作废、协作不可见），禁止 AI 自行选择。
> 非默认托管平台用对应 CLI/工具等价操作，同样禁止静默本地 merge。
## 第零步：push 前检查（强制）
push/提 PR 前最小检查，不 push 后等 CI 兜底：
1. **选最小相关测试**：只跑受影响模块测试/检查（如 `pnpm exec vitest run <受影响模块>/*.spec.ts`），不跑全量套件。
2. **修复再 push**：本地失败 → 修 → 重跑通过 → 才 push；不 push 后等 CI。
3. **禁 raw force**：rebase 后重写历史用 `git push --force-with-lease`，禁止 `git push --force`。
4. **PR 后检查 CI**（有 CI 时）：按 PR 适配器检查 CI；无 CI 跳过（本地最小检查是唯一防线，1–3 步照做）。
## 第一步：读取合并模式（两级配置）
读 `docs/spec/团队配置.md` 的合并模式两级表（需求级覆盖按 `项目 | 需求标识 | 模式`，项目级默认按 `项目 | 默认模式`），查找顺序：**需求级覆盖（项目+需求标识）> 项目级默认（项目）> 问用户**，得到 `full / semi / manual`。
用户问切换/了解模式时，按 `docs/团队AI研发工作流-配置说明.md`「模式切换交互」三分流（了解→讲解；目标明确→确认后改；目标模糊→列选项）。
## 三模式流程
- **full（全自主）**：① 按 PR 适配器创建 PR（base main / head feature/<需求标识>）→ ② 合并 gate（就绪 + slug 唯一性；冲突先自动改名）→ ③ AI 按适配器合并 PR（squash 或仓库约定方式）→ ④ 清理分支：`git branch -d feature/<需求标识>` + 删远程（如需）
- **semi（半自主）**：① 按 PR 适配器创建 PR → ② 告知用户等人工 approve → ③ approve 后 merge（AI 或人工按，按团队约定）→ ④ 检测合并：已合并继续，未合并提示等待/处理
- **manual（人工）**：① 按 PR 适配器创建 PR → ② 告知用户人工 merge（AI 不做）→ ③ 后续对话推进时检测合并：已合并继续（清理分支、标记完成），未合并提示还没合
## 检测合并（通用，semi + manual 都要）
按 PR 适配器查询 PR 状态（`state`/`mergedAt`；`MERGED`/`merged` = 已合并）：
- 已合并 → 继续后续；`OPEN` / `CLOSED` → 未合并，提示用户（等 approve/人工合并），不静默继续。
- 兜底：适配器不可用按降级链 → 本地启发式 `git branch --merged origin/main`（feature 在列表 = 已合并，非权威）。
## 合并 gate（合并前强制）
1. **交付就绪 gate**（绑 ticket 需求）：
   ```bash
   python3 <ai-workflow-skills>/scripts/merge-readiness.py --repo . --base origin/main
   # 退出 1：按输出补齐 design/contract/QA 用例矩阵/交付就绪核验记录后重跑
   ```
2. **需求标识唯一性 gate**：主分支是唯一事实源；检测 PR 新增文档名 vs 主分支已有 slug；冲突自动改名 `m1`→`m1b` 并同步所有引用（文档名、规则编号、契约/设计/记录文件名）后再合并。
   ```bash
   python3 <ai-workflow-skills>/scripts/pr-slug-gate.py --repo . --base origin/main --head feature/<需求标识>
   # 冲突时返回 exit 1 + suggestion；按 suggestion 改名并同步引用后重跑
   ```
3. **ticket 引用 gate**（绑 ticket 需求；存在 `docs/spec/inputs/<slug>.json` 的 `ticket` 映射）：每个 commit 与 PR 描述必须按映射写 `Refs: <url>`（local-file 用 canonical_ref）；禁止产品 ticket 用 `Closes/Fixes/Resolves`（合并后验收才 Done）。缺映射先补 ticket/映射。
   ```bash
   python3 <ai-workflow-skills>/scripts/commit_ticket_check.py --repo <code-repo> --docs-repo <docs-repo> --base <base> --head HEAD --pr-body-file <pr-body.md>
   # 退出 1：补 Refs/移除 Closes 后重跑
   ```
> 检测在**合并时**而非生成前：生成前有竞态窗口，合并时主分支无竞态。
## 规范
- 分支模型：feature 需求 PR head 必须是 `feature/<需求标识>`；需求不做则保留分支不合并；合并后按团队约定标记完成（变更摘要/影响清单），必要时走 `phper666-teamflow-change-propagation`。
- 清理：`git branch -d feature/<需求标识>`（未合并会拒删）；若用 worktree，`git worktree list` 确认后 `git worktree remove <path>` + `git worktree prune`，并确认主目录已切回 main（`git branch --show-current`）。合并即清理 worktree，不等 ticket Done。
- 改共享文档前先 merge 主分支最新；禁 raw force：历史重写用 `--force-with-lease`，禁 `git push --force`（与 `phper666-git-rollback` 的 reset 仅本地未推送一致）。
- merge / rebase / cherry-pick / revert 遇冲突 → 按 `phper666-git-resolve-conflicts` 解决（读意图、保留双方或记录取舍、跑检查、完成操作），再回到本流程继续 PR 合并。
