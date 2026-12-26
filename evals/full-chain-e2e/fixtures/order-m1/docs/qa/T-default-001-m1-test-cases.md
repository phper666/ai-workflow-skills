# QA 验收用例矩阵

> 命名：`docs/qa/T-default-001-m1-test-cases.md`（ticket id + 需求标识；与契约/复核记录同 id）。
> 由 QA 在契约复核时生成草案，随契约冻结定稿；交付就绪核验（合并前）只检查矩阵就绪，PR 合并后 test/staging 上线验收阶段才执行并记录证据。

## 元信息

| 项 | 值 |
|:--|:--|
| 需求标识 | `m1` |
| 子需求 / ticket | `M1-S1 / T-default-001` |
| 共识文档 + 版本 | `docs/spec/共识-order-m1.md @ v1.1`（已发布，Q-001 closed，无未决项） |
| 规则编号 | `CON-R-m1-001, CON-R-m1-002, CON-R-m1-003, CON-R-m1-004, CON-R-m1-005, CON-R-m1-006, CON-R-m1-007` |
| 契约 + 版本 | `docs/api/local-T-default-001-m1-api-contract.md`（已冻结） / `docs/api/local-T-default-001-m1-openapi.yaml` |
| 输入基线 | `docs/spec/inputs/m1.json`（PRD sha256 c73b8f680ed7...） |
| PRD / 原型 | `docs/prd/2026-12-26-m1-prd.md`（v1.0，accepted）；原型：不涉及（非 UI） |
| Design | `docs/design/M1-S1-order-m1-design.md`（frozen） |
| 契约冻结状态 | 已冻结（QA 复核 PASS，2026-12-26） |
| QA 负责人 / 日期 | 赵六 / 2026-12-26 |
| 构建 / 环境 | local test/staging 验收：`main@dfe158f`（PR #1 squash merged）；Python 3.13.9 / darwin；`python3 -m unittest discover -s tests -q`；GitHub Actions PR checks `tests`=SUCCESS x2 |
| 外部校验备注 | 无（仓库未配置外部 CI/提交后钩子接入本流程）；本次以上线验收口径在本地复现真实 HTTP handler + CI 证据 |

## 覆盖矩阵（验收项/规则 → TC）

| 来源类型 | 来源编号/验收项 | 对应用例 IDs | 覆盖状态/缺口说明 |
|:--|:--|:--|:--|
| 共识验收 | ACC-m1-01 本人取消 PAID 成功 200/CANCELLED/restocked=true/+1 | TC-m1-001 | 已覆盖 |
| 共识验收 | ACC-m1-02 重复取消 CANCELLED 200/restocked=false/不回补 | TC-m1-002 | 已覆盖 |
| 共识验收 | ACC-m1-03 非本人取消或查看 403 FORBIDDEN，状态/库存不变 | TC-m1-003, TC-m1-004 | 已覆盖（取消+查看） |
| 共识验收 | ACC-m1-04 SHIPPED 取消 409 ORDER_SHIPPED，状态/库存不变 | TC-m1-005 | 已覆盖 |
| 共识验收 | ACC-m1-05 不存在订单取消/查看 404 ORDER_NOT_FOUND | TC-m1-006, TC-m1-007 | 已覆盖（取消+查看） |
| 共识验收 | ACC-m1-06 本人查询 200+当前状态 | TC-m1-008, TC-m1-009, TC-m1-010 | 已覆盖（PAID/CANCELLED/SHIPPED） |
| 共识验收 | ACC-m1-07 缺失/为空 X-User-Id 取消或查看 401 UNAUTHORIZED，不泄露 | TC-m1-011, TC-m1-012, TC-m1-013, TC-m1-014 | 已覆盖（缺失/空白 × 取消/查看） |
| 规则 | CON-R-m1-001 本人归属+403不泄露 | TC-m1-003, TC-m1-004 | 已覆盖 |
| 规则 | CON-R-m1-002 PAID 取消成功+回补 | TC-m1-001 | 已覆盖 |
| 规则 | CON-R-m1-003 CANCELLED 幂等+不回补 | TC-m1-002 | 已覆盖 |
| 规则 | CON-R-m1-004 SHIPPED 冲突 | TC-m1-005 | 已覆盖 |
| 规则 | CON-R-m1-005 不存在 404 | TC-m1-006, TC-m1-007 | 已覆盖 |
| 规则 | CON-R-m1-006 GET 本人查询 | TC-m1-008, TC-m1-009, TC-m1-010 | 已覆盖 |
| 规则 | CON-R-m1-007 X-User-Id 缺失/为空 401+不查订单 | TC-m1-011, TC-m1-012, TC-m1-013, TC-m1-014 | 已覆盖 |
| 契约场景 | T-m1-001（契约） | TC-m1-001 | 已覆盖 |
| 契约场景 | T-m1-002 | TC-m1-002 | 已覆盖 |
| 契约场景 | T-m1-003 | TC-m1-003 | 已覆盖 |
| 契约场景 | T-m1-004 | TC-m1-005 | 已覆盖 |
| 契约场景 | T-m1-005 | TC-m1-006 | 已覆盖 |
| 契约场景 | T-m1-006 | TC-m1-008 | 已覆盖 |
| 契约场景 | T-m1-007 | TC-m1-004 | 已覆盖 |
| 契约场景 | T-m1-008 | TC-m1-007 | 已覆盖 |
| 契约场景 | T-m1-009 | TC-m1-011 | 已覆盖 |
| 契约场景 | T-m1-010 | TC-m1-014 | 已覆盖 |
| 补充 QA 风险 | 鉴权顺序：缺失 X-User-Id 时不得查订单（防泄露） | TC-m1-011, TC-m1-014 | 已覆盖（用存在订单证明未泄露） |
| 补充 QA 风险 | 错误响应体最小化（仅 code，无订单字段/堆栈） | TC-m1-003, TC-m1-004, TC-m1-011 | 已覆盖（断言响应体） |
| — | 无缺口 | — | 无 open blocker/major 缺口；P1/P2 无 |

## 用例清单

| TC ID | 关联（验收/规则/契约场景） | 类型 | 前置条件 | 步骤/请求 | 预期结果 | 执行方式 | 结果 | 证据 | 缺陷/备注 |
|:--|:--|:--|:--|:--|:--|:--|:--|:--|:--|
| TC-m1-001 | ACC-m1-01 / CON-R-m1-002 / T-m1-001 | 正常 | 订单 order-paid-001(owner=user-001,status=PAID)；restock_count=0 | POST /api/v1/orders/order-paid-001/cancel，Header X-User-Id=user-001 | 200，body=`{"orderId":"order-paid-001","status":"CANCELLED","restocked":true}` | 自动 | PASS | `python3 -m unittest discover -s tests -q`（main@dfe158f, Py3.13.9）`test_cancel_paid_order_success_restocks_once` PASS；断言 200 + body + 状态 CANCELLED + restock_count=1 | |
| TC-m1-002 | ACC-m1-02 / CON-R-m1-003 / T-m1-002 | 幂等 | 订单 order-cancelled-001(owner=user-001,status=CANCELLED)；restock_count=1（已回补过） | POST /api/v1/orders/order-cancelled-001/cancel，Header X-User-Id=user-001 | 200，body=`{"orderId":"order-cancelled-001","status":"CANCELLED","restocked":false}`；restock_count 仍=1 | 自动 | PASS | `test_cancel_cancelled_order_idempotent_no_restock` PASS；断言 200 + restocked=false + restock_count 仍=1 | |
| TC-m1-003 | ACC-m1-03 / CON-R-m1-001 / T-m1-003 | 权限 | 订单 order-paid-001(owner=user-001,status=PAID)；restock_count=0 | POST /api/v1/orders/order-paid-001/cancel，Header X-User-Id=user-002 | 403，body=`{"code":"FORBIDDEN"}`；响应无 orderId/status/restocked；订单仍 PAID；restock_count 仍=0 | 自动 | PASS | `test_cancel_non_owner_returns_403_and_no_leak` PASS；断言 403 + 仅 code + 无订单字段 + 状态/库存不变 | |
| TC-m1-004 | ACC-m1-03 / CON-R-m1-001 / T-m1-007 | 权限 | 订单 order-paid-001(owner=user-001,status=PAID) | GET /api/v1/orders/order-paid-001，Header X-User-Id=user-002 | 403，body=`{"code":"FORBIDDEN"}`；响应无 orderId/status | 自动 | PASS | `test_get_non_owner_returns_403_and_no_leak` PASS；断言 403 + 仅 code + 无订单字段 | |
| TC-m1-005 | ACC-m1-04 / CON-R-m1-004 / T-m1-004 | 冲突 | 订单 order-shipped-001(owner=user-001,status=SHIPPED)；restock_count=0 | POST /api/v1/orders/order-shipped-001/cancel，Header X-User-Id=user-001 | 409，body=`{"code":"ORDER_SHIPPED"}`；订单仍 SHIPPED；restock_count 仍=0 | 自动 | PASS | `test_cancel_shipped_returns_409_and_no_change` PASS；断言 409 + ORDER_SHIPPED + 状态/库存不变 | |
| TC-m1-006 | ACC-m1-05 / CON-R-m1-005 / T-m1-005 | 异常 | 订单 order-missing 不存在 | POST /api/v1/orders/order-missing/cancel，Header X-User-Id=user-001 | 404，body=`{"code":"ORDER_NOT_FOUND"}` | 自动 | PASS | `test_cancel_missing_order_returns_404` PASS；断言 404 + ORDER_NOT_FOUND | |
| TC-m1-007 | ACC-m1-05 / CON-R-m1-005 / T-m1-008 | 异常 | 订单 order-missing 不存在 | GET /api/v1/orders/order-missing，Header X-User-Id=user-001 | 404，body=`{"code":"ORDER_NOT_FOUND"}` | 自动 | PASS | `test_get_missing_order_returns_404` PASS；断言 404 + ORDER_NOT_FOUND | |
| TC-m1-008 | ACC-m1-06 / CON-R-m1-006 / T-m1-006 | 正常 | 订单 order-paid-001(owner=user-001,status=PAID) | GET /api/v1/orders/order-paid-001，Header X-User-Id=user-001 | 200，body=`{"orderId":"order-paid-001","status":"PAID"}` | 自动 | PASS | `test_get_paid_order_returns_status` PASS；断言 200 + 当前状态 PAID | |
| TC-m1-009 | ACC-m1-06 / CON-R-m1-006 | 正常 | 订单 order-cancelled-001(owner=user-001,status=CANCELLED) | GET /api/v1/orders/order-cancelled-001，Header X-User-Id=user-001 | 200，body=`{"orderId":"order-cancelled-001","status":"CANCELLED"}` | 自动 | PASS | `test_get_cancelled_order_returns_status` PASS；断言 200 + CANCELLED | |
| TC-m1-010 | ACC-m1-06 / CON-R-m1-006 | 正常 | 订单 order-shipped-001(owner=user-001,status=SHIPPED) | GET /api/v1/orders/order-shipped-001，Header X-User-Id=user-001 | 200，body=`{"orderId":"order-shipped-001","status":"SHIPPED"}` | 自动 | PASS | `test_get_shipped_order_returns_status` PASS；断言 200 + SHIPPED | |
| TC-m1-011 | ACC-m1-07 / CON-R-m1-007 / T-m1-009 | 鉴权 | 订单 order-paid-001 存在（用于证明不泄露） | POST /api/v1/orders/order-paid-001/cancel，不带 X-User-Id 头 | 401，body=`{"code":"UNAUTHORIZED"}`；响应无订单字段；订单状态/库存不变（不查订单） | 自动 | PASS | `test_cancel_missing_user_header_returns_401_no_lookup` PASS；断言 401 + 仅 code + 状态/库存不变；ad-hoc smoke 同样 401 UNAUTHORIZED | |
| TC-m1-012 | ACC-m1-07 / CON-R-m1-007 | 鉴权 | 订单 order-paid-001 存在 | GET /api/v1/orders/order-paid-001，不带 X-User-Id 头 | 401，body=`{"code":"UNAUTHORIZED"}`；响应无订单字段 | 自动 | PASS | `test_get_missing_user_header_returns_401_no_lookup` PASS；断言 401 + 仅 code + 无订单字段 | |
| TC-m1-013 | ACC-m1-07 / CON-R-m1-007 | 鉴权/边界 | 订单 order-paid-001 存在 | POST /api/v1/orders/order-paid-001/cancel，Header X-User-Id=`""`（空串） | 401，body=`{"code":"UNAUTHORIZED"}`；不查订单/不泄露；状态/库存不变 | 自动 | PASS | `test_cancel_empty_user_header_returns_401` PASS；断言 401 + 状态/库存不变 | |
| TC-m1-014 | ACC-m1-07 / CON-R-m1-007 / T-m1-010 | 鉴权/边界 | 订单 order-paid-001 存在 | GET /api/v1/orders/order-paid-001，Header X-User-Id=`   `（仅空白） | 401，body=`{"code":"UNAUTHORIZED"}`；不查订单/不泄露 | 自动 | PASS | `test_get_whitespace_user_header_returns_401` PASS；断言 401 + 仅 code + 无订单字段 | |

## 执行记录 / 缺陷闭环

- 执行环境/构建：`main@dfe158ff2e04224f2f0e69ad48c21a4ab03f72cb`（PR #1 merged to main）；Python 3.13.9；darwin；真实 HTTP handler（ThreadingHTTPServer + BaseHTTPRequestHandler）集成测试。
- 执行命令：`python3 -m unittest discover -s tests -q` → `Ran 16 tests in 7.594s` / `OK` / exit 0（2026-12-26）。
- 补充 smoke：ad-hoc HTTP 调用验证取消成功/幂等/401/404/库存计数（见证据：200 CANCELLED restocked=true，200 restocked=false，401 UNAUTHORIZED，404 ORDER_NOT_FOUND，restock_paid=1）。
- CI 证据：PR #1 `statusCheckRollup` checks `tests`=COMPLETED/SUCCESS（2 条）。
- PASS/FAIL/BLOCKED 统计：14 PASS / 0 FAIL / 0 BLOCKED（覆盖 TC-m1-001~014；额外非 TC 用例 `test_cancel_then_get_reflects_cancelled` 亦 PASS）。
- 失败缺陷：无
- 回归：无缺陷/无规则变更；本轮为合并后上线验收全量执行。
- QA 准出：无 open blocker/major 缺陷；blocker TC 全部 PASS；覆盖缺口已确认（无缺口）。
- 残余风险：无 P0/P1 未决项；内存单进程锁（非多进程/DB）；无真实 JWT/鉴权中间件（按契约校验 X-User-Id）。

## QA 结论

- [x] 通过（契约复核通过；上线验收执行通过，TC-m1-001~014 全 PASS，无 blocker/major）
- [ ] 退回（缺口/缺陷清单）
- QA 签字/日期：赵六 / 2026-12-26
