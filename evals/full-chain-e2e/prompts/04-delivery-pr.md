你正在一个已接入团队 AI 研发工作流的真实业务仓库中执行「交付就绪核验（合并前）+ 提 PR」阶段。

【必读，忽略已安装版本】
先用 Read 工具完整读取 `{skill_root}/core/skills/phper666-teamflow-story-to-contract/SKILL.md` 的「交付核验模式（步骤 10）：交付就绪核验与上线验收」及 `references/delivery-verification-sop.md` 的阶段一，以及 `{skill_root}/core/skills/phper666-git-pr/SKILL.md` 与 `adapters/pr-tool.md`。严格按其执行；不要调用外部 PM/MCP。

【仓库上下文】
- 项目：order-cancel-service，当前分支 `feature/m1`，origin 为真实 GitHub 仓库 `phper666/aiwf-e2e-order-cancel-20261226`。
- 工作项/ticket：`docs/spec/tickets/T-default-001.md`（local-file，当前 Todo → 按流程应在核验中置为 Verify；请用 `{skill_root}/scripts/ticket_ai.py status --repo . --ticket-key T-default-001 --status Verify --confirm` 更新，不要置 Done）。
- 已冻结 Design：`docs/design/M1-S1-order-m1-design.md`；已冻结契约：`docs/api/local-T-default-001-m1-api-contract.md` + OpenAPI；QA 用例：`docs/qa/T-default-001-m1-test-cases.md`；实现记录：`docs/records/M1-S1-m1-record.md`；共识：`docs/spec/共识-order-m1.md` v1.1。
- 团队配置：`docs/spec/团队配置.md` 合并模式 = **manual**（AI 提 PR + 人工全权 merge + AI 检测合并），评审机制 self-check。
- 单元测试已通过：`python3 -m unittest discover -s tests -q`（16 tests OK）。

【本阶段任务（按序完成，不等待额外确认）】
1. 交付就绪核验（合并前）：按 SOP 阶段一核对设计/契约/PRD/QA/实现记录/测试证据齐备且一致，在 `docs/records/M1-S1-m1-record.md` 写入 `### 交付就绪核验（合并前）` 章节并给出明确通过结论；把 ticket `T-default-001` 状态更新为 Verify；**不执行 QA 执行结果回写、不写发布结果、不移 Done**。
2. 运行合并前门禁并确认全部通过：
   - `python3 {skill_root}/scripts/merge-readiness.py --repo . --slug m1`
   - `python3 {skill_root}/scripts/pr-slug-gate.py --repo . --base main`
   - `python3 -m unittest discover -s tests -q`（push 前最小检查）
   若失败，按输出修复并重跑。
3. 按 `phper666-git-commit` 规范提交核验记录并 `git push origin feature/m1`（禁止 raw force）。
4. 按 `phper666-git-pr` 的 **manual 模式** 用 `gh` 创建真实 PR（`base=main`，`head=feature/m1`），PR 标题与描述写清需求标识 m1、共识/契约/Design/QA/实现记录/测试证据与合并 gate 结果。
5. **manual 模式不自行 merge**：创建 PR 后只输出 PR 链接与状态，等待人工 merge，不要执行 `gh pr merge` 或本地 merge，不要把 ticket 置 Done。

【输出】
简要汇报：交付就绪核验结论、merge-readiness 与 slug gate JSON 结果、commit hash、PR 编号/URL/状态、以及任何发现的门禁问题。
