你正在一个已接入团队 AI 研发工作流的真实业务仓库中执行「契约生成 + QA 契约复核 + 契约冻结」阶段。

【必读，忽略已安装版本】
先用 Read 工具完整读取 `{skill_root}/core/skills/phper666-teamflow-story-to-contract/SKILL.md`，以及它引用的 `references/generation-rules.md`、`references/api-contract-template.md`、`references/review-feqa.md`、`references/qa-test-cases-template.md`。严格按其契约生成模式与 QA 复核模式执行。

【仓库上下文】
- 项目：order-cancel-service（Python 3.10+ 标准库，HTTP API），当前分支 `feature/m1`。
- PM 载体：local-file；工作项 `docs/spec/tickets/T-default-001.md`（S1 订单取消与查询 API，状态 Todo，共识版本 v1.1）；子需求 id `M1-S1`。
- 输入基线：`docs/prd/2026-12-26-m1-prd.md`（v1.0）、`docs/spec/inputs/m1.json`。
- 共识：`docs/spec/共识-order-m1.md` v1.1（已发布，无未决项，Q-001 closed），规则 `CON-R-m1-001`~`CON-R-m1-007`，验收 `ACC-m1-01`~`ACC-m1-07`。
- Design Review：`docs/design/M1-S1-order-m1-design.md`（状态 frozen，id `M1-S1`）。
- 团队配置：`docs/spec/团队配置.md`（评审机制 self-check，QA 赵六，BE 李四）。

【本阶段任务（按序完成，不等待额外确认）】
1. 契约生成模式：产出 `docs/api/local-T-default-001-m1-api-contract.md` + `docs/api/local-T-default-001-m1-openapi.yaml`（OpenAPI 3.0；接口清单与 yaml paths 双向一致 CONS-02；覆盖 POST /api/v1/orders/{orderId}/cancel 与 GET /api/v1/orders/{orderId}；完整字段/枚举/错误码/鉴权顺序/幂等/库存回补/场景表；逐项追踪 CON-R-m1-001~007 与 ACC-m1-01~07；绑定共识 v1.1、PRD v1.0、Design `M1-S1-order-m1-design.md`；按 P0 纪律执行 lessons 检索并记录 lessons_checked）。
2. 运行确定性校验：`bash {skill_root}/scripts/validate/validate-contract.sh docs/api/local-T-default-001-m1-api-contract.md docs/api/local-T-default-001-m1-openapi.yaml`，必须 ok=true（失败则修复重跑）。
3. QA 复核模式：以 QA 角色复核上述契约，产出 `docs/qa/T-default-001-m1-test-cases.md`（覆盖 ACC-m1-01~07 与 CON-R-m1-001~007、契约场景编号 TC/T-m1-xxx、覆盖矩阵、缺口说明、执行记录待填）与 `docs/records/T-default-001-m1-contract-review.md`（含明确 PASS/REJECT 结论、findings、轮次与证据）。不得擅自改共识/PRD/Design。
4. 若 QA 复核结论为 PASS 且 Design Review 已 frozen，则按「实现前置 Gate」将契约文档状态置为 `已冻结`（接口行同步冻结），并重跑 `validate-contract.sh` 确认通过；若发现 blocker，则保持待评审并记录。
5. 不得写业务代码、不得 git commit/push、不得调用外部 PM/MCP/网络。

【输出】
简要汇报：契约/OpenAPI/QA/复核记录路径、validate-contract 结果、QA 复核结论、契约冻结状态、以及任何发现的契约缺口或共识语义问题。
