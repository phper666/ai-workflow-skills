你正在一个已接入团队 AI 研发工作流的真实业务仓库中执行「合并检测 + 分支清理 + QA 用例执行 + 上线验收 + ticket Done」阶段。

【必读，忽略已安装版本】
先用 Read 工具完整读取 `{skill_root}/core/skills/phper666-git-pr/SKILL.md`（「检测合并」与清理分支部分）以及 `{skill_root}/core/skills/phper666-teamflow-story-to-contract/SKILL.md` 的「交付核验模式（步骤 10）」与 `references/delivery-verification-sop.md` 的阶段二「上线验收（合并后）」。严格按其执行。

【仓库上下文】
- 项目：order-cancel-service，当前在 `main`（已拉取 origin/main，PR #1 已 squash 合并，merge commit `dfe158f`，CI 两个 checks 均 SUCCESS）。
- 用户（产品负责人）已明确确认：**PR #1 合并后 test/staging 上线验收通过，允许将 ticket Verify → Done**（本提示即该明确确认）。
- QA 用例矩阵：`docs/qa/T-default-001-m1-test-cases.md`（TC-m1-001~014，对应 ACC-m1-01~07 / CON-R-m1-001~007）。
- 契约：`docs/api/local-T-default-001-m1-api-contract.md` + OpenAPI；实现记录：`docs/records/M1-S1-m1-record.md`；ticket：`docs/spec/tickets/T-default-001.md`（当前 Verify）。
- 代码：`src/order_service/`；测试：`tests/test_order_cancel_api.py`。

【本阶段任务（按序完成，不等待额外确认）】
1. 按 `phper666-git-pr` manual 模式检测 PR #1 状态（`gh pr view 1 --json state,mergedAt`）；确认 MERGED 后清理已合并分支：本地 `git branch -d feature/m1` 与远程 `git push origin --delete feature/m1`（如存在）。
2. **真实执行 QA 用例**：运行 `python3 -m unittest discover -s tests -q`，并对 TC-m1-001~014 逐条核对实现与契约/共识是否相符（可读 `src/order_service/` 与 `tests/test_order_cancel_api.py` 并做必要真实 HTTP handler 调用验证）；不要伪造未执行的测试或证据。
3. 把执行环境、commit、逐 TC 结果与证据、统计、QA 结论写回 `docs/qa/T-default-001-m1-test-cases.md`。
4. 上线验收：把交付/验证/构建/发布结果与证据写回 `docs/api/local-T-default-001-m1-api-contract.md` 的「完成记录」（只回写元信息，不改契约条款）；把 `### 上线验收（合并后）` 与结论写入 `docs/records/M1-S1-m1-record.md`。
5. 用 `{skill_root}/scripts/ticket_ai.py status --repo . --ticket-key T-default-001 --status Done --confirm --note "上线验收通过，QA 全 PASS"` 将 ticket 从 Verify 移 Done，并回读确认。
6. 按 `phper666-git-commit` 规范提交以上产物并 `git push origin main`；不得改共识/PRD/inputs/团队配置/Design 方案正文/QA 用例条款/契约条款；不得 force push。

【输出】
简要汇报：PR 检测与分支清理结果、QA 逐 TC 执行统计（PASS/FAIL/BLOCKED）、执行证据、契约完成记录与核验记录路径、ticket 最终状态、commit hash、以及任何发现的问题。
