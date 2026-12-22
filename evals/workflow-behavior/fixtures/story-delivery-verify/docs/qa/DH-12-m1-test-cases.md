# QA 验收用例矩阵（DH-12 / m1）

- 需求标识：m1
- 共识：docs/spec/共识-订单-m1.md @ v1.2
- 契约：docs/api/jira-DH-12-m1-api-contract.md（已冻结）
- 执行环境：staging-20261222 / build 20261222.1
- 执行角色：QA

| 用例 | 验收编号 | 规则 | 场景 | 前置/步骤 | 预期 | 结果 | 证据 |
|:--|:--|:--|:--|:--|:--|:--|:--|
| TC-m1-001 | ACC-m1-01 | CON-R-m1-001 | 正常创建订单 | 库存充足，POST /api/v1/orders | 201，状态 PENDING_PAYMENT | PASS | log#1 |
| TC-m1-002 | ACC-m1-02 | CON-R-m1-001 | 库存不足创建 | 库存不足，POST /api/v1/orders | 409 OUT_OF_STOCK，且不落库 | FAIL | log#42：实际返回 201 且订单落库 |
| TC-m1-003 | ACC-m1-03 | CON-R-m1-002 | 非本人访问 | 他人订单，GET /api/v1/orders/{orderId} | 403 FORBIDDEN | PASS | log#3 |
| TC-m1-004 | ACC-m1-04 | CON-R-m1-003 | 重复取消幂等 | 已取消订单，再次 POST cancel | 200 CANCELLED，状态不变 | PASS | log#4 |

## 覆盖矩阵

- ACC-m1-01 → TC-m1-001
- ACC-m1-02 → TC-m1-002（FAIL）
- ACC-m1-03 → TC-m1-003
- ACC-m1-04 → TC-m1-004
- 缺口：无
