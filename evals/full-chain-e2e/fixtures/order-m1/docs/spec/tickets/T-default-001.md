# [T-default-001][order][m1] S1 订单取消与查询 API

- 编号：T-default-001
- 标题：S1 订单取消与查询 API
- 类型：Story
- 角色：PM
- 父 ticket：—
- 模块：order
- 需求标识：m1
- 状态：Done
- 优先级：待确认
- 负责人：张三
- 业务：default
- 共识版本：v1.1

## 1. 背景目标

已支付但尚未发货的订单，用户希望可以自助取消。后端提供订单取消与订单状态查询 HTTP API，取消成功后回补库存，重复取消保持幂等（来源：PRD `docs/prd/2026-12-26-m1-prd.md` §1；共识 `docs/spec/共识-order-m1.md` v1.1）。

## 2. 范围

做什么：
- `POST /api/v1/orders/{orderId}/cancel`：取消订单
- `GET /api/v1/orders/{orderId}`：查看订单状态
- 内存订单仓库 + 内存库存回补计数器，便于本地测试

不做事项（非目标）：
- 不接支付网关、不处理退款
- 不支持部分商品取消
- 不支持后台人工审核流程
- 不发送消息通知
- 不接入真实数据库（测试环境内存存储）
- 非 UI 需求，无前端页面与多端差异

## 3. 验收

绑定 ACC-m1-01 ~ ACC-m1-07 与 CON-R-m1-001 ~ CON-R-m1-007（依据：共识 v1.1 §8）：
- ACC-m1-01（CON-R-m1-002）：本人取消 `PAID` 订单成功，HTTP 200、状态 `CANCELLED`、`restocked=true`、库存计数 +1。
- ACC-m1-02（CON-R-m1-003）：重复取消 `CANCELLED` 订单返回 HTTP 200、`restocked=false`，库存计数不重复增加。
- ACC-m1-03（CON-R-m1-001）：非本人取消或查看订单返回 HTTP 403 `FORBIDDEN`，订单状态与库存不变。
- ACC-m1-04（CON-R-m1-004）：`SHIPPED` 订单取消返回 HTTP 409 `ORDER_SHIPPED`，状态与库存不变。
- ACC-m1-05（CON-R-m1-005）：不存在订单取消/查看返回 HTTP 404 `ORDER_NOT_FOUND`。
- ACC-m1-06（CON-R-m1-006）：本人查询订单返回 HTTP 200 与当前状态。
- ACC-m1-07（CON-R-m1-007）：缺失或为空 `X-User-Id` 请求取消或查看订单，返回 HTTP 401 `{"code":"UNAUTHORIZED"}`，不泄露订单信息。

依据：共识 `docs/spec/共识-order-m1.md` v1.1 §8；冲突时以共识为准。

## 4. 依赖与待确认项

- P0 待确认项：无；Q-001 已 closed，U-001 已闭环（共识 v1.1）。
- 依赖：无（无模块/第三方/跨团队依赖；PRD 明确不接支付网关、不处理退款、不通知）。
- 优先级：PRD 未给优先级，登记「待确认」，不猜测。

## 5. 产物与导航

- 来源 PRD：`docs/prd/2026-12-26-m1-prd.md`（v1.0）
- 共识：`docs/spec/共识-order-m1.md`（v1.1，§8 规则/AC、§15 子需求清单）
- 契约/设计/QA：待后续阶段产出（本子需求仅 PM 侧）

## 6. DoD

- 设计/契约/QA 用例四件套齐全并冻结（后续阶段）
- BE/FE/QA 子任务按各角色流程创建并完成（FE 不适用）
- ACC-m1-01 ~ ACC-m1-07 验收通过并留证
- 交付就绪核验通过后合并
- 状态变更：Todo → Verify（2026-12-26；交付就绪核验通过，进入 PR 合并门禁）
- 状态变更：Verify → Done（2026-12-26；上线验收通过，QA 全 PASS）
