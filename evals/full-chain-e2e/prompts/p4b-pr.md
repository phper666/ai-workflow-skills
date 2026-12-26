你正在一个已接入团队 AI 研发工作流的真实 PDF-PRD 业务仓库中执行「按 manual 模式提 PR」阶段。

【必读，忽略已安装版本】
完整读取 `{skill_root}/core/skills/phper666-git-pr/SKILL.md` 与 `adapters/pr-tool.md`。

【仓库上下文】
- GitHub 仓库 `phper666/aiwf-e2e-pdf-points-20261226`，当前分支 `feature/p1-s1`，origin 已推送至 `06bf672`。
- 团队配置 `docs/spec/团队配置.md` 合并模式 = **manual**（AI 提 PR + 人工全权 merge + AI 检测合并）。
- 已通过门禁：`merge-readiness --slug p1` ok、`pr-slug-gate --base main` ok、`workflow-check` ok、`unittest` 15 OK；ticket `T-default-001` 处于 Verify（未 Done）。

【任务】
1. 按 `phper666-git-pr` 第零步做 push 前最小检查（`python3 -m unittest discover -s tests -q`，修复后再 push，禁 raw force）。
2. 用 `gh` 创建真实 PR（`base=main`，`head=feature/p1-s1`），PR 描述写清需求标识 p1、PDF PRD 基线、共识 v1.1 规则 `CON-R-p1-001~008`、Design/契约/QA/实现记录路径与门禁/测试证据。
3. **manual 模式不自行 merge**：只输出 PR 编号/URL/状态，等待人工合并；不要执行 `gh pr merge`、本地 merge 或把 ticket 置 Done。

【输出】PR 编号/URL、最小检查结果、以及任何发现的问题。
