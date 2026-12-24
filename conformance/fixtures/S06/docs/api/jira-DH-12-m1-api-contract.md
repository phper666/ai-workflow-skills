# 订单接口契约

## 契约信息

- 工作项（Story/Task）：DH-12 订单创建与取消
- 共识文档：docs/spec/共识-订单-m1.md @ v1.2
- PRD / 原型：无
- 需求标识：m1
- 契约状态：待评审
- 接口形态：http
- 适用版本：m1
- 兼容性/废弃策略：无
- 最后更新：2026-12-16
- OpenAPI：docs/api/jira-DH-12-m1-openapi.yaml

## 需求与共识追踪

| 能力 | Story | 共识规则 | 验收标准 | 接口 | 状态 |
|:--|:--|:--|:--|:--|:--|
| 创建订单 | DH-12 | CON-R-m1-001 | ACC-m1-01, ACC-m1-02 | POST /api/v1/orders | 待评审 |
| 取消订单 | DH-12 | CON-R-m1-003 | ACC-m1-04 | POST /api/v1/orders/{orderId}/cancel | 待评审 |
| 查看订单 | DH-12 | CON-R-m1-002 | ACC-m1-03 | GET /api/v1/orders/{orderId} | 待评审 |

## 范围与非目标

### 范围

- 创建订单 `POST /api/v1/orders`
- 取消订单 `POST /api/v1/orders/{orderId}/cancel`
- 查询订单 `GET /api/v1/orders/{orderId}`

### 非目标

- 支付、履约、退款

## 业务流程与状态

### 核心流程

用户 -> 创建订单 -> 校验库存 -> PENDING_PAYMENT
用户 -> 取消待支付订单 -> CANCELLED

### 状态转换

| 当前状态 | 动作 | 目标状态 | 前置条件 | 冲突行为 | 依据 |
|:--|:--|:--|:--|:--|:--|
| 无 | 创建订单 | PENDING_PAYMENT | 库存充足 | 409 OUT_OF_STOCK | CON-R-m1-001 |
| PENDING_PAYMENT | 取消订单 | CANCELLED | 订单本人 | 403 FORBIDDEN | CON-R-m1-003 |
| CANCELLED | 重复取消 | CANCELLED | 订单本人 | 200 幂等 | CON-R-m1-003 |

## 接口清单

> 本表为导航摘要；字段细节在接口详情/OpenAPI。

| # | 状态 | 方法 | 路径 | 说明 | 权限 | 详情 |
|:--|:--|:--|:--|:--|:--|:--|
| 1 | 已冻结 | POST | /api/v1/orders | 创建订单 | order:write | 见详情 |
| 2 | 已冻结 | POST | /api/v1/orders/{orderId}/cancel | 取消订单 | order:write（仅本人） | 见详情 |
| 3 | 已冻结 | GET | /api/v1/orders/{orderId} | 查看订单 | order:read（仅本人） | 见详情 |

## Schema 与枚举

- Order: orderId: string, status: PENDING_PAYMENT|PAID|CANCELLED, amount: integer
- 错误码：OUT_OF_STOCK, FORBIDDEN, ORDER_NOT_FOUND

### 枚举与状态

| 类型 | 值 | 含义 | 可用于请求 | 可出现在响应 |
|:--|:--|:--|:--|:--|
| 订单状态 | PENDING_PAYMENT | 待支付 | 否 | 是 |
| 订单状态 | PAID | 已支付 | 否 | 是 |
| 订单状态 | CANCELLED | 已取消 | 否 | 是 |

### 公共异常集

> 本契约公共异常集尚未补齐，待 QA 复核。

## 接口详情

### 1. 创建订单

- POST /api/v1/orders；请求 {skuId, amount}；响应 201 {orderId, status, amount}；库存不足 409 {code: OUT_OF_STOCK}。

### 2. 取消订单

- POST /api/v1/orders/{orderId}/cancel；响应 200 {orderId, status: CANCELLED}；非本人 403；不存在 404；重复取消 200 同状态。

### 3. 查看订单

- GET /api/v1/orders/{orderId}；响应 200 {orderId, status, amount}；非本人 403；不存在 404。

## 数据库与外部系统影响

- 无外部系统；订单状态持久化到 orders 表。

## 联调与测试场景

| 场景 | 前置条件 | 请求/动作 | 预期结果（HTTP 状态/错误码/返回值） | 数据与审计结果 | 验收编号 |
|:--|:--|:--|:--|:--|:--|
| 正常创建 | 库存充足 | POST /api/v1/orders {skuId, amount} | 201 PENDING_PAYMENT | 订单落库 | ACC-m1-01 |
| 库存不足 | 库存不足 | POST /api/v1/orders {skuId, amount} | 409 OUT_OF_STOCK | 无订单 | ACC-m1-02 |
| 非本人查看 | 他人订单 | GET /api/v1/orders/{orderId} | 403 FORBIDDEN | 无数据泄露 | ACC-m1-03 |
| 重复取消 | 已取消订单 | POST /api/v1/orders/{orderId}/cancel | 200 CANCELLED | 状态不变 | ACC-m1-04 |

## 开放问题

| 编号 | 问题 | 阻塞接口/字段 | 临时处理 | 状态 |
|:--|:--|:--|:--|:--|
| U-001 | 无 | — | — | closed |

## 协调事项

| 事项 | 跨模块/第三方 | 责任人 | 截止时间 | 状态 |
|:--|:--|:--|:--|:--|
| 无 | — | — | — | — |

## 完成记录

> 待上线验收（合并后）填写；当前契约处于待评审，未进入实现。

| 项 | 结果 |
|:--|:--|
| 交付时间 | 待填写 |
| 验证结果 | 待填写 |
| 构建/发布 | 待填写 |
| 偏差处理 | 待填写 |

## 决策与踩坑

- 无

## 变更记录

| 时间 | 类型 | 摘要 |
|:--|:--|:--|
| 2026-12-16 | 初次生成 | 基于 DH-12 和共识 v1.2 生成契约草案 |

## 自检记录

- 追踪完整性：PASS
- OpenAPI 一致性：PASS
- 示例与错误场景：FAIL（接口详情/公共异常集待补齐）
- 安全与敏感字段：PASS
- 链接与格式：PASS
