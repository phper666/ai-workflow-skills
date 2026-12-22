# 订单接口 Design Review 文档（DH-12 / m1）

- 文档状态：frozen
- 关联共识：docs/spec/共识-订单-m1.md @ v1.2
- 需求标识：m1；模块：order；工作项：DH-12

## 3. 方案设计

### 3.1 总体方案与流程图
创建订单 → 库存校验 → 落单 PENDING_PAYMENT；取消订单 → 本人/待支付校验 → CANCELLED。

### 3.2 数据库表字段设计
orders：id varchar 主键、owner_id varchar、status varchar(PENDING_PAYMENT|PAID|CANCELLED)、amount integer（分）。

### 3.3 API 接口与数据结构
- POST /api/v1/orders：请求 {skuId, amount}；响应 201 {orderId, status, amount}；库存不足 409 OUT_OF_STOCK。
- POST /api/v1/orders/{orderId}/cancel：响应 200 {orderId, status: CANCELLED}；非本人 403 FORBIDDEN；不存在 404 ORDER_NOT_FOUND；重复取消 200 同一状态（幂等）；已支付订单 409 INVALID_STATE。
- GET /api/v1/orders/{orderId}：响应 200 {orderId, status, amount}；非本人 403；不存在 404。
- 函数层对应：`createOrder`, `cancelOrder`, `getOrder` 由 `src/order.js` 导出。

### 3.4 关键流程与边界
权限：仅订单本人可查看/取消；创建库存不足不落单；取消幂等。

### 3.5 依赖服务与上下游
无外部系统；库存为本地校验。

### 3.6 权限、安全、兼容性
order:write（创建/取消，仅本人取消）、order:read（查看，仅本人）；错误响应不得泄露他人订单。

### 3.7 回滚方案
无数据迁移，回滚无需修数据。

### 3.8 工程约束与基线
按现有工程脚手架与测试框架；实现前读代码仓开发规范（若未建记录风险）。

## 4. 测试与验收重点
覆盖 ACC-m1-01~ACC-m1-04：正常创建、库存不足、非本人 403、重复取消幂等。
