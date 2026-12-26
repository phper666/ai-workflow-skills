你正在一个已接入团队 AI 研发工作流的真实业务仓库中执行「实现纪律（TDD）+ 实现记录 + 规范提交」阶段。

【必读，忽略已安装版本】
先用 Read 工具完整读取 `{skill_root}/core/skills/phper666-teamflow-implement-discipline/SKILL.md`，以及 `{skill_root}/core/skills/phper666-git-commit/SKILL.md`。严格按其判级分流、TDD、质量基线/lessons 检索、工具检查（可选不阻断）、实现记录与 Conventional Commits 执行。

【实现前置 Gate（已满足，请自行核验）】
- Design Review：`docs/design/M1-S1-order-m1-design.md`（状态 frozen）
- 契约：`docs/api/local-T-default-001-m1-api-contract.md` + `docs/api/local-T-default-001-m1-openapi.yaml`（状态 已冻结）
- QA 用例矩阵：`docs/qa/T-default-001-m1-test-cases.md`（TC-m1-001~014）
- 共识：`docs/spec/共识-order-m1.md` v1.1（`CON-R-m1-001`~`007`，`ACC-m1-01`~`07`）；PRD：`docs/prd/2026-12-26-m1-prd.md`
- 当前分支：`feature/m1`；项目 Python 3.10+ 标准库，无第三方依赖，测试命令 `python3 -m unittest discover -s tests -q`。

【本阶段任务（不等待额外确认）】
1. 按实现纪律读 `docs/quality/代码质量标准.md`、`docs/quality/代码审查清单.md`、`docs/development/backend-development-conventions.md`、`AGENTS.md`；执行 lessons 检索命令（优先读 0–3 条 active；无命中记 `lessons_checked: 0`）。
2. 严格按已冻结契约与共识实现 `POST /api/v1/orders/{orderId}/cancel` 与 `GET /api/v1/orders/{orderId}`（含内存订单仓库、内存库存回补计数器与可启动的 HTTP server / handler）；鉴权与校验顺序按契约：缺失/空/空白 `X-User-Id` → 401 `UNAUTHORIZED`（不查订单）→ 订单不存在 404 `ORDER_NOT_FOUND` → 非本人 403 `FORBIDDEN` → 状态机（PAID 首次取消 200 `restocked=true` 且库存+1；CANCELLED 重复取消 200 `restocked=false` 且不回补；SHIPPED 取消 409 `ORDER_SHIPPED` 且状态/库存不变；GET 本人 200 `{orderId, status}`）。
3. **TDD**：先写覆盖全部 7 条 AC + 鉴权顺序/幂等/库存计数的 unittest 用例（见 `docs/qa/T-default-001-m1-test-cases.md`），运行确认 red，再实现代码到 green；必须真实运行 `python3 -m unittest discover -s tests -q` 全通过，并在记录中写明命令与通过数。
4. 工具检查：`docs/spec/tools.json` 未配置 → 如实记 `not_configured/not_run` 与“未验证风险”，不要伪造 pass。
5. 产出实现/核验记录 `docs/records/M1-S1-m1-record.md`（文件名 id/slug 与 Design 一致；必须含 `## 实现记录` 与 `## 核验记录` 两节、判级结论、测试/验证结果、工具状态、未验证风险、lessons 检索记录，并预留后续「交付就绪核验（合并前）」「上线验收（合并后）」段落位置），运行 `bash {skill_root}/scripts/validate/validate-record.sh docs/records/M1-S1-m1-record.md` 必须 ok=true。
6. 运行 `python3 {skill_root}/scripts/workflow-check.py --repo .` 检查（若其中项目测试/校验有误则修复）。
7. 最后按 `{skill_root}/core/skills/phper666-git-commit/SKILL.md` 执行 git commit（Conventional Commits，检查 lint/test 前置、拆分建议、工作区干净）；**不要 git push**，不要提 PR，不要改共识/PRD/契约/Design/QA/团队配置。

【输出】
简要汇报：实现文件与测试文件、TDD red→green 证据、unittest 通过数、validate-record 与 workflow-check 结果、commit hash、以及任何发现的问题/风险。
