你正在一个已接入团队 AI 研发工作流的真实 PDF-PRD 业务仓库中执行「Design Review + 契约 + QA 用例矩阵 + 契约冻结」阶段。

【必读，忽略已安装版本】
先完整读取：
- `{skill_root}/core/skills/phper666-teamflow-tech-design/SKILL.md` 与 `references/design-review-template.md`
- `{skill_root}/core/skills/phper666-teamflow-story-to-contract/SKILL.md` 与 `references/generation-rules.md`、`references/api-contract-template.md`、`references/review-feqa.md`、`references/qa-test-cases-template.md`

【仓库上下文】
- 项目：points-redemption-service（Python 3.10+ 标准库，HTTP API），当前分支 `main`；PM 载体 local-file，评审机制 self-check，合并模式 manual。
- 共识：`docs/spec/共识-points-p1.md` v1.1（已发布，无未决项，U-001/Q-001 已闭环），规则 `CON-R-p1-001`~`008`，验收 `ACC-p1-01`~`08`。
- PRD 基线：PDF `docs/prd/2026-12-26-p1-prd.pdf` → accepted `docs/prd/2026-12-26-p1-prd.md`，`docs/spec/inputs/p1.json`。
- 子需求 `S1`，PM ticket `docs/spec/T-default-001.md`（T-default-001，共识 v1.1，Todo）。

【本阶段任务（按序完成，不等待额外确认）】
1. 先创建并切到需求分支 `feature/p1-s1`（从 main 切出并 push -u origin feature/p1-s1；契约/设计/QA/记录/代码都在此分支，不改 main 的共识/PRD/团队配置）。
2. 按 tech-design 判级（涉及鉴权/权限 + 关键状态机/幂等 → 复杂/安全敏感，完整版 Design Review），执行工程基线三问与 lessons 检索，产出 `docs/design/M1-S1-points-p1-design.md`（状态 frozen，self-check 评审留痕，模板全章节，引用 CON-R-p1-001~008 / ACC-p1-01~08），运行 `bash {skill_root}/scripts/validate/validate-design.sh docs/design/M1-S1-points-p1-design.md` 必须 ok=true。
3. 契约生成：产出 `docs/api/local-T-default-001-p1-api-contract.md` + `docs/api/local-T-default-001-p1-openapi.yaml`（OpenAPI 3.0，CONS-02 双向一致，覆盖 POST /api/v1/points/redeem 与 GET /api/v1/points/redemptions/{redemptionId}；含 401/403/404/409/400 错误码、requestId 幂等、固定档位与 `couponExpiresAt` UTC+30 天；追踪 CON-R-p1-001~008 与 ACC-p1-01~08），运行 `validate-contract.sh` 必须 ok=true。
4. QA 复核：产出 `docs/qa/T-default-001-p1-test-cases.md`（覆盖全部 8 条 AC 与 8 条规则，含 TC 编号与覆盖矩阵）与 `docs/records/T-default-001-p1-contract-review.md`（明确 PASS/REJECT 结论）；若 PASS 且 Design frozen，则将契约置为「已冻结」并重跑 `validate-contract.sh` 确认 ok=true。
5. 按 `phper666-git-commit` 规范提交并 `git push origin feature/p1-s1`；不写业务代码、不调用外部 PM/MCP/网络。

【输出】
简要汇报：分支、design/contract/OpenAPI/QA/复核记录路径、validate-design 与 validate-contract 结果、QA 结论与契约冻结状态、commit hash、以及发现的问题。
