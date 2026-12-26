你正在一个已接入团队 AI 研发工作流的真实 PDF-PRD 业务仓库中执行「合并检测 + 分支清理 + QA 执行 + 上线验收 + ticket Done + 经验沉淀」收尾阶段。

【必读，忽略已安装版本】
完整读取：
- `{skill_root}/core/skills/phper666-git-pr/SKILL.md`（检测合并与清理分支）
- `{skill_root}/core/skills/phper666-teamflow-story-to-contract/SKILL.md` 交付核验模式与 `references/delivery-verification-sop.md` 阶段二
- `{skill_root}/core/skills/phper666-teamflow-lesson-deposit/SKILL.md` 与 `references/lesson-template.md`、`references/lessons-config.json`

【仓库上下文】
- 项目：points-redemption-service，当前分支 `main`（已拉取 origin/main，PR #1 已 squash 合并 `1ca7e5f`，CI 2 checks SUCCESS）。
- 用户（产品负责人）已明确确认：**PR #1 合并后 test/staging 上线验收通过，允许 ticket Verify → Done**（本提示即该明确确认）。
- QA 用例矩阵 `docs/qa/T-default-001-p1-test-cases.md`（TC-p1-001~013），契约 `docs/api/local-T-default-001-p1-api-contract.md`，实现记录 `docs/records/M1-S1-p1-record.md`，ticket `docs/spec/T-default-001.md`（Verify）。

【本阶段任务（按序完成，不等待额外确认）】
1. 按 `phper666-git-pr` manual 模式检测 PR #1 已 MERGED；清理本地/远程 `feature/p1-s1`。
2. **真实执行 QA**：运行 `python3 -m unittest discover -s tests -q`，对 TC-p1-001~013 逐条核对实现与契约/共识（含 401/403/404/409/400、幂等、档位、couponExpiresAt UTC+30天），把环境/commit/逐 TC 结果/证据/统计/QA 结论写回 `docs/qa/T-default-001-p1-test-cases.md`。
3. 上线验收：把交付/验证/构建/发布结果与证据写回契约「完成记录」（仅元信息不改条款）；把 `### 上线验收（合并后）` 写入 `docs/records/M1-S1-p1-record.md`；用 `{skill_root}/scripts/ticket_ai.py status --repo . --ticket-key T-default-001 --status Done --confirm --note "上线验收通过，QA 全 PASS"` 并回读确认。
4. 经验沉淀（三硬标准全中才写）：本仓库真实踩坑候选——`workflow-setup` 生成 `local-git/local-markdown` 载体而 `ticket_ai.py apply` 只接受 `local-file`，需调整团队配置；以及 PDF 文本转换的全角标点归一与 `## 第 N 页` 伪影需要在 accepted 基线清理；以及 `feature/p1-s1` 分支与文档 slug `p1` 不一致会导致 `merge-readiness` 漏检。写 1~2 篇 `docs/lessons/<date>-<slug>-p1-lesson.md`（frontmatter 合规、tags 受控），运行 `lessons_tool.py index --repo .` 与 `lint --repo .`。
5. 运行 `python3 {skill_root}/scripts/workflow-check.py --repo .` 与 `validate-workflow-consistency.py --repo .` 确认 ok=true；按 `phper666-git-commit` 提交并 `git push origin main`。

【输出】
简要汇报：PR 检测与分支清理、QA 统计与证据、契约完成记录与验收记录、ticket 状态、lessons 路径与 lint 结果、workflow-check 结果、commit hash、以及发现的问题。
