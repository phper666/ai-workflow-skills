# 业务规范变更日志（order）

## 2026-12-26 v1.1

- 新增 CON-R-m1-007（对应 ACC-m1-07）：缺失或为空 `X-User-Id` 时取消/查看订单统一返回 HTTP 401 `{"code":"UNAUTHORIZED"}`，不泄露订单信息；2026-12-26 生效，适用于 m1 两个接口及后续同模块需 `X-User-Id` 鉴权的接口（Q-001 结论，关闭 U-001）。

## 2026-12-26 v1.0

- 共识基线发布：CON-R-m1-001 ~ CON-R-m1-006（规则清单见 docs/spec/规则索引.md）与 ACC-m1-01 ~ ACC-m1-06；U-001 保留待产品确认。
- 新增 CON-R-m1-001：仅订单所属用户本人可查看或取消订单；非本人请求返回 403 `{"code":"FORBIDDEN"}`，不得泄露订单是否存在或字段。
- 新增 CON-R-m1-002：`PAID` 订单取消成功变为 `CANCELLED`，HTTP 200 `{orderId, status:"CANCELLED", restocked:true}`，库存计数 +1。
- 新增 CON-R-m1-003：`CANCELLED` 订单重复取消幂等，HTTP 200 `{orderId, status:"CANCELLED", restocked:false}`，不再回补库存。
- 新增 CON-R-m1-004：`SHIPPED` 订单取消返回 HTTP 409 `{code:"ORDER_SHIPPED"}`，订单状态和库存不变。
- 新增 CON-R-m1-005：订单不存在时取消或查看返回 HTTP 404 `{code:"ORDER_NOT_FOUND"}`。
- 新增 CON-R-m1-006：`GET` 查询订单本人返回 HTTP 200 `{orderId, status}`；非本人 403；订单不存在 404。
