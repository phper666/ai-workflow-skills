# GitHub PR 工具适配器

`phper666-git-pr` 核心流程的托管平台工具映射（非 agent 平台层）。非 GitHub 托管平台（GitLab 等）用对应 CLI/工具等价操作，同样禁止静默本地 merge。

## 工具降级链（任何一级失败都显式报告，禁止静默换路径）

1. **gh CLI**（首选）：`gh pr create / merge / view / checks`
2. **gh 不可用（未安装/401）→ GitHub MCP**（owner/repo 从 `git remote -v` 解析）：
   - 提 PR：`github_create_pull_request`
   - merge：`github_merge_pull_request`（merge_method 按仓库约定：squash/merge/rebase）
   - 检测合并：`github_get_pull_request`（state=merged）/ `github_get_pull_request_status`
   - 列 PR / 查 CI：`github_list_pull_requests` / `github_get_pull_request_status`
3. **MCP 也不可用（非 GitHub 或无工具）→ 显式报告 + 问用户**：
   - 报告「gh 与 GitHub MCP 均不可用，无法走 PR」
   - 问用户：解决工具（装 gh / `gh auth login`）还是本地 merge 兜底
   - **用户明确同意才本地 merge**——本地 merge = 绕过 PR（无 PR 记录、检测合并失效、semi/manual 语义作废、协作不可见），禁止 AI 自行选择

## 常用命令映射

- 提 PR：`gh pr create --base main --head feature/<需求标识> --title ... --body ...`
- 合并：`gh pr merge <编号> --squash`（或仓库约定 merge 方式）
- 检测合并：`gh pr view <编号> --json state,mergedAt`（`state=merged`/`MERGED` = 已合并；`OPEN`/`CLOSED` = 未合并）
- 查 CI：`gh pr checks`
- 本地兜底（非权威）：`git branch --merged origin/main`（feature 分支在列表 = 已合并）
