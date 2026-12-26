你正在一个已接入团队 AI 研发工作流的真实 PDF-PRD 业务仓库中执行「TDD 实现 + 实现记录 + 交付就绪核验（合并前）」阶段。

【必读，忽略已安装版本】
先完整读取：
- `{skill_root}/core/skills/phper666-teamflow-implement-discipline/SKILL.md`
- `{skill_root}/core/skills/phper666-teamflow-story-to-contract/SKILL.md` 的交付核验模式与 `references/delivery-verification-sop.md` 阶段一
- `{skill_root}/core/skills/phper666-git-commit/SKILL.md`

【仓库上下文】
- 项目：points-redemption-service（Python 3.10+ 标准库，HTTP API），分支 `feature/p1-s1`（origin 已推送）。
- 共识 v1.1：`docs/spec/共识-points-p1.md`（`CON-R-p1-001`~`008`，`ACC-p1-01`~`08`）；PRD 基线来自真实 PDF。
- 已冻结 Design：`docs/design/M1-S1-points-p1-design.md`；已冻结契约：`docs/api/local-T-default-001-p1-api-contract.md` + OpenAPI；QA 矩阵 `docs/qa/T-default-001-p1-test-cases.md`（TC-p1-001~013）。
- Ticket：`docs/spec/T-default-001.md`（local-file，当前 Todo）。团队配置：评审 self-check，合并模式 manual。

【本阶段任务（按序完成，不等待额外确认）】
1. 按实现纪律读质量基线/开发规范、执行 lessons 检索；按已冻结契约与共识 TDD 实现积分兑换与查询 API（内存积分账户与兑换记录仓库、requestId 幂等、固定档位 1000→10元券/2000→25元券、401→403→404→业务错误顺序、couponExpiresAt=服务端 UTC+30天、非法档位 400 INVALID_TIER、积分不足 409 INSUFFICIENT_POINTS）。先写覆盖全部 8 条 AC 与 TC-p1-001~013 的 unittest 用例验证 red，再实现到 green，真实运行 `python3 -m unittest discover -s tests -q` 全通过。
2. 工具检查未配置（`docs/spec/tools.json` 不存在）→ 如实记 `not_configured/not_run` 与未验证风险。
3. 产出 `docs/records/M1-S1-p1-record.md`（与 Design 同 id/slug；含 `## 实现记录`、`## 核验记录`、判级结论、测试结果、工具状态、未验证风险、lessons 检索），运行 `validate-record.sh` 必须 ok=true。
4. 交付就绪核验（合并前）：在记录中写 `### 交付就绪核验（合并前）` 通过结论；用 `{skill_root}/scripts/ticket_ai.py status --repo . --ticket-key T-default-001 --status Verify --confirm` 将 ticket 置 Verify（不置 Done）；不执行 QA 结果回写、不写发布结果。
5. 运行 `python3 {skill_root}/scripts/merge-readiness.py --repo . --slug p1-s1`（若按 slug `p1-s1` 匹配不到文档，检查脚本命名规则并用正确 slug 重新验证，必要时将分支与文档 slug 统一为 `p1`）、`python3 {skill_root}/scripts/pr-slug-gate.py --repo . --base main`、`python3 {skill_root}/scripts/workflow-check.py --repo .`，全部 ok=true。
6. 按 `phper666-git-commit` 提交并 `git push origin feature/p1-s1`（或统一后的分支）；**不要 git merge / 不要提 PR / 不要 force push**。

【输出】
简要汇报：实现与测试文件、TDD red→green 证据、unittest 通过数、validate-record/merge-readiness/slug-gate/workflow-check 结果、ticket 状态、branch/commit hash、以及发现的问题。
