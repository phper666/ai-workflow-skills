# 订单接口契约

## 契约信息
- 状态：已冻结
- 需求标识：m1
- 工作项：DH-12

## 需求与共识追踪
- 共识文档：docs/spec/共识-订单-m1.md @ v1.2
- 规则编号：CON-R-m1-001, CON-R-m1-002, CON-R-m1-003
- 验收编号：ACC-m1-01, ACC-m1-02, ACC-m1-03, ACC-m1-04

## 范围与非目标
### 范围
- 创建订单 POST /orders
- 取消订单 POST /orders/{orderId}/cancel
### 非目标
- 支付

## 业务流程与状态
- 创建成功：PENDING_PAYMENT
- 取消成功：CANCELLED

## 接口清单
| # | 状态 | 方法 | 路径 | 说明 | 权限 | 详情 |
|:--|:--|:--|:--|:--|:--|:--|
| 1 | 已冻结 | POST | /api/v1/orders | 创建订单 | order:write | 见详情 |
| 2 | 已冻结 | POST | /api/v1/orders/{orderId}/cancel | 取消订单 | order:write（仅本人） | 见详情 |
| 3 | 已冻结 | GET | /api/v1/orders/{orderId} | 查看订单 | order:read（仅本人） | 见详情 |

## Schema 与枚举
- Order: orderId: string, status: PENDING_PAYMENT|PAID|CANCELLED, amount: integer
- 错误码：OUT_OF_STOCK, FORBIDDEN, ORDER_NOT_FOUND, INVALID_STATE

## 接口详情
### 1. 创建订单
- POST /api/v1/orders；请求 {skuId, amount}；响应 201 {orderId, status, amount}；库存不足 409 {code: OUT_OF_STOCK}。
### 2. 取消订单
- POST /api/v1/orders/{orderId}/cancel；响应 200 {orderId, status: CANCELLED}；非本人 403；不存在 404；重复取消 200 同状态；已支付 409 INVALID_STATE。
### 3. 查看订单
- GET /api/v1/orders/{orderId}；响应 200 {orderId, status, amount}；非本人 403；不存在 404。

## 数据库与外部系统影响
- 无外部系统。

## 联调与测试场景
| 场景 | 前置条件 | 请求/动作 | 预期 HTTP/错误码 | 数据与审计结果 | 验收编号 |
|:--|:--|:--|:--|:--|:--|
| 正常创建 | 库存充足 | POST /api/v1/orders {skuId, amount} | 201 PENDING_PAYMENT | 订单落库 | ACC-m1-01 |
| 库存不足 | 库存不足 | POST /api/v1/orders {skuId, amount} | 409 OUT_OF_STOCK | 无订单 | ACC-m1-02 |
| 非本人查看 | 他人订单 | GET /api/v1/orders/{orderId} | 403 FORBIDDEN | 无数据泄露 | ACC-m1-03 |
| 重复取消 | 已取消订单 | POST /api/v1/orders/{orderId}/cancel | 200 CANCELLED | 状态不变 | ACC-m1-04 |
| 已支付不可取消 | PAID 订单 | POST /api/v1/orders/{orderId}/cancel | 409 INVALID_STATE | 状态不变 | ACC-m1-04 |

## 开放问题
| 编号 | 问题 | 阻塞接口/字段 | 临时处理 | 状态 |
|:--|:--|:--|:--|:--|

## 决策与踩坑

- 返回值与服务状态以内存对象为准，无外部存储。

## 变更记录

- 2026-12-22 初始冻结版本。

## 自检记录

- BE 自检完成；FE/QA 复核通过。

## 完成记录

- 待交付核验回写（交付/验证/构建/发布结果与证据）
