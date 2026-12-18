---
name: phper666-git-pr
metadata.source: https://github.com/phper666/ai-workflow-skills
description: git PR 合并流程：feature/<需求标识> 分支开发完要合到主分支（提 PR / 合并需求 / 合并代码到主分支 / merge / PR）场景使用，也用于「刚才那个 PR 合了吗？合了就继续」这类检测 PR 是否已合并的继续对话。按团队配置的合并模式（full/semi/manual）自动走对应流程：full = AI 提 PR + AI 自己 merge；semi = AI 提 PR + 等人工 approve + AI 检测合并；manual = AI 提 PR + 人工全权 merge + AI 检测合并。push/提 PR 前做最小检查（只跑受影响测试、修复再 push、禁 raw force，有 CI 则 PR 后查 CI）。合并前做需求标识唯一性检测（slug 冲突自动改名 m1→m1b + 同步引用），合并后清理已合并分支。git PR/合并场景强制使用本 skill；若本地有其他同类 skill，团队模式默认用本 skill（用户显式指定别的 skill 除外）。角色中立：不绑定任何具体 agent/平台角色。
---

# git PR 合并流程

feature 分支合到主分支：先读合并模式，按模式走流程。**三模式只区别「谁按 merge」**；semi/manual merge 非 AI 自做，必须检测合并；full 不需要（AI 自己合，结果自知）。

## 触发时机

- `feature/<需求标识>` → 主分支；用户说“提 PR / 合并需求 / 合并代码到主分支 / merge”；或检测上一步 PR 是否已合并。

## 合并前置门：交付核验通过（强制，顺序 A）

**开发完 → 交付核验通过（ticket 移 Done）→ 提 PR → 合并 → 清理**。

- 绑 ticket 需求：ticket 在 Verify（核验中）→ 先跑 `phper666-teamflow-story-to-contract` 核验模式，**不合并**；通过才走后续。
- 无 ticket 的散任务/小修：无此门，正常 PR。
- 核验在 feature worktree 做（不通过直接修），保证主分支只进验证过的代码。

## 工具降级链：gh → GitHub MCP → 显式报告（禁止静默本地 merge）

依次尝试，**任何一级失败都显式报告，禁止静默换路径**：

1. **gh CLI**（首选）：`gh pr create / merge / view / checks`
2. **gh 不可用（未安装/401）→ GitHub MCP**（owner/repo 从 `git remote -v` 解析）：
   - 提 PR `github_create_pull_request`；merge `github_merge_pull_request`（merge_method 按仓库约定）；
   - 检测合并 `github_get_pull_request`（state=merged）/ `github_get_pull_request_status`；列 PR/查 CI `github_list_pull_requests` / `github_get_pull_request_status`
3. **MCP 也不可用（非 GitHub 或无工具）→ 显式报告 + 问用户**：
   - 报告「gh 与 GitHub MCP 均不可用，无法走 PR」；问用户是解决工具（装 gh / `gh auth login`）还是本地 merge 兜底；
   - **用户明确同意才本地 merge**——本地 merge = 绕过 PR（无 PR 记录、检测合并失效、semi/manual 语义作废、协作不可见），禁止 AI 自行选择

> 非 GitHub 平台（GitLab 等）用对应 CLI/MCP 等价操作，同样禁止静默本地 merge。

## 第零步：push 前检查（强制）

push/提 PR 前最小检查，不 push 后等 CI 兜底：

1. **选最小相关测试**：只跑受影响模块测试/检查（如 `pnpm exec vitest run <受影响模块>/*.spec.ts`），不跑全量套件。
2. **修复再 push**：本地失败 → 修 → 重跑通过 → 才 push；不 push 后等 CI。
3. **禁 raw force**：rebase 后重写历史用 `git push --force-with-lease`，禁止 `git push --force`。
4. **PR 后检查 CI**（有 CI 时）：`gh pr checks`；无 CI 跳过（本地最小检查是唯一防线，1–3 步照做）。

## 第一步：读取合并模式（两级配置）

读 `docs/spec/团队配置.md` 的合并模式两级表（需求级覆盖按 `项目 | 需求标识 | 模式`，项目级默认按 `项目 | 默认模式`），查找顺序：**需求级覆盖（项目+需求标识）> 项目级默认（项目）> 问用户**，得到 `full / semi / manual`。

用户问切换/了解模式时，按 `docs/团队AI研发工作流-配置说明.md`「模式切换交互」三分流（了解→讲解；目标明确→确认后改；目标模糊→列选项）。

## 三模式流程

- **full（全自主）**：① `gh pr create --base main --head feature/<需求标识> --title ... --body ...` → ② 合并 gate 检测 slug 唯一性（冲突先自动改名）→ ③ AI `gh pr merge <编号> --squash`（或仓库约定方式）→ ④ 清理分支：`git branch -d feature/<需求标识>` + 删远程（如需）
- **semi（半自主）**：① `gh pr create ...` → ② 告知用户等人工 approve → ③ approve 后 merge（AI 或人工按，按团队约定）→ ④ 检测合并：已合并继续，未合并提示等待/处理
- **manual（人工）**：① `gh pr create ...` → ② 告知用户人工 merge（AI 不做）→ ③ 后续对话推进时检测合并：已合并继续（清理分支、标记完成），未合并提示还没合

## 检测合并（通用，semi + manual 都要）

```bash
gh pr view <编号> --json state,mergedAt    # state=merged = 已合并
```

- `MERGED`（mergedAt 有值）→ 已合并，继续后续；`OPEN` / `CLOSED` → 未合并，提示用户（等 approve/人工合并），不静默继续。
- 兜底：gh 不可用按降级链 → GitHub MCP `github_get_pull_request`；最后本地启发式 `git branch --merged origin/main`（feature 在列表 = 已合并，非权威）。

## 合并 gate（需求标识唯一性，合并前强制）

主分支是唯一事实源：检测 PR 新增文档名 vs 主分支已有 slug；冲突自动改名 `m1`→`m1b` 并同步所有引用（文档名、规则编号、契约/设计/记录文件名）后再合并。

> 检测在**合并时**而非生成前：生成前有竞态窗口，合并时主分支无竞态。

## 规范

- 分支模型：PR head 必须是 `feature/<需求标识>`；需求不做则保留分支不合并；合并后按团队约定标记完成（变更摘要/影响清单/载体状态），必要时走 `phper666-teamflow-change-propagation`。
- 清理：`git branch -d feature/<需求标识>`（未合并会拒删）；若用 worktree，`git worktree list` 确认后 `git worktree remove <path>` + `git worktree prune`，并确认主目录已切回 main（`git branch --show-current`）。
- 改共享文档前先 merge 主分支最新；禁 raw force：历史重写用 `--force-with-lease`，禁 `git push --force`（与 `phper666-git-rollback` 的 reset 仅本地未推送一致）。
