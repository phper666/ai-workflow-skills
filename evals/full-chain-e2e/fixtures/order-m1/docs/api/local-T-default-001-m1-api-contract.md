# order 订单取消与查询接口契约

## 契约信息

- 工作项（Story/Task）：[T-default-001 S1 订单取消与查询 API](../spec/tickets/T-default-001.md)
- 共识文档：docs/spec/共识-order-m1.md @ v1.1（已发布；Q-001 closed；无未决项）
- 输入基线：docs/spec/inputs/m1.json（accepted PRD sha256 已记录）
- PRD / 原型：accepted PRD `docs/prd/2026-12-26-m1-prd.md`（v1.0，产品-张三，2026-12-26）；原型：不涉及（非 UI）
- 契约状态：已冻结
- 接口形态：http
- 适用版本：m1 / S1（T-default-001）
- 兼容性/废弃策略：新接口（m1 首次交付）；无旧客户端兼容/废弃窗口
- 最后更新：2026-12-26 00:00
- OpenAPI：`docs/api/local-T-default-001-m1-openapi.yaml`（OpenAPI 3.0.3，字段/Schema/示例唯一事实源）

## 需求与共识追踪

| 能力 | Story | 共识规则 | 验收标准 | 接口 | 状态 |
|---|---|---|---|---|---|
| 取消订单（PAID 首次取消） | T-default-001 | CON-R-m1-001, CON-R-m1-002, CON-R-m1-007 | ACC-m1-01, ACC-m1-03, ACC-m1-07 | POST /api/v1/orders/{orderId}/cancel | 已冻结 |
| 取消订单（CANCELLED 幂等） | T-default-001 | CON-R-m1-001, CON-R-m1-003, CON-R-m1-007 | ACC-m1-02, ACC-m1-03, ACC-m1-07 | POST /api/v1/orders/{orderId}/cancel | 已冻结 |
| 取消订单（SHIPPED 冲突） | T-default-001 | CON-R-m1-001, CON-R-m1-004, CON-R-m1-007 | ACC-m1-03, ACC-m1-04, ACC-m1-07 | POST /api/v1/orders/{orderId}/cancel | 已冻结 |
| 取消/查询不存在订单 | T-default-001 | CON-R-m1-001, CON-R-m1-005, CON-R-m1-007 | ACC-m1-03, ACC-m1-05, ACC-m1-07 | POST /api/v1/orders/{orderId}/cancel, GET /api/v1/orders/{orderId} | 已冻结 |
| 查询订单状态（本人） | T-default-001 | CON-R-m1-001, CON-R-m1-006, CON-R-m1-007 | ACC-m1-03, ACC-m1-06, ACC-m1-07 | GET /api/v1/orders/{orderId} | 已冻结 |

参考 lessons: lessons_checked: 0（命令：`python3 $HOME/AI/project/ai-workflow-skills/core/skills/phper666-teamflow-lesson-deposit/scripts/lessons_tool.py find --repo . --module order --text "订单取消 查询 API 鉴权 X-User-Id 状态机 幂等 库存回补 内存存储 HTTP 401 403 404 409 契约 OpenAPI" --tags api-contract,idempotency,error-handling,data-migration,validation --limit 10 --json`；count=0，无可复用 active lesson；与 Design lessons 检索结论一致）

## 范围与非目标

### 范围

- `POST /api/v1/orders/{orderId}/cancel`：本人取消订单；PAID->CANCELLED 成功回补库存；CANCELLED 幂等；SHIPPED 冲突。
- `GET /api/v1/orders/{orderId}`：本人查询订单状态。
- 统一鉴权：请求头 `X-User-Id`（缺失/空字符串/仅空白=401 UNAUTHORIZED，不查订单）。
- 错误语义：401 UNAUTHORIZED / 403 FORBIDDEN / 404 ORDER_NOT_FOUND / 409 ORDER_SHIPPED。
- 内存订单仓库 + 内存库存回补计数器（实现约束，来自 PRD/Design；契约不暴露存储结构）。

### 非目标

- 不接支付网关、不处理退款（PRD §2）。
- 不支持部分商品取消（PRD §2）。
- 不支持后台人工审核流程（PRD §2）。
- 不发送消息通知（PRD §2）。
- 不接入真实数据库（测试环境内存存储）（PRD §2）。
- 不提供订单创建/列表/后台管理接口；非 UI，FE N/A。

## 业务流程与状态

### 核心流程

```text
Client -> POST /api/v1/orders/{orderId}/cancel (X-User-Id)
  -> [1] 校验 X-User-Id 非空? 否 -> 401 UNAUTHORIZED（不查订单）
  -> [2] 订单存在? 否 -> 404 ORDER_NOT_FOUND
  -> [3] owner==X-User-Id? 否 -> 403 FORBIDDEN（不泄露）
  -> [4] status==PAID -> 状态=CANCELLED, restock_count+1 -> 200 {restocked:true}
         status==CANCELLED -> 状态不变 -> 200 {restocked:false}（幂等）
         status==SHIPPED -> 状态/库存不变 -> 409 ORDER_SHIPPED

Client -> GET /api/v1/orders/{orderId} (X-User-Id)
  -> [1] 校验 X-User-Id 非空? 否 -> 401 UNAUTHORIZED（不查订单）
  -> [2] 订单存在? 否 -> 404 ORDER_NOT_FOUND
  -> [3] owner==X-User-Id? 否 -> 403 FORBIDDEN（不泄露）
  -> [4] 200 {orderId,status}
```

### 状态转换

| 当前状态 | 动作 | 目标状态 | 前置条件 | 冲突行为 | 依据 |
|---|---|---|---|---|---|
| PAID | POST cancel（本人） | CANCELLED | X-User-Id 有效且本人；订单存在 | N/A | CON-R-m1-001, CON-R-m1-002 |
| CANCELLED | POST cancel（本人） | CANCELLED（不变） | X-User-Id 有效且本人；订单存在 | 幂等返回 200，restocked=false，不回补库存 | CON-R-m1-001, CON-R-m1-003 |
| SHIPPED | POST cancel（本人） | SHIPPED（不变） | X-User-Id 有效且本人；订单存在 | 409 ORDER_SHIPPED；状态/库存不变 | CON-R-m1-001, CON-R-m1-004 |
| PAID/CANCELLED/SHIPPED | GET（本人） | 不变（只读） | X-User-Id 有效且本人；订单存在 | N/A | CON-R-m1-001, CON-R-m1-006 |
| 任意/未知（未查） | 任一接口，X-User-Id 缺失/空白 | 不变（不查订单） | — | 401 UNAUTHORIZED；不泄露订单信息 | CON-R-m1-007 |
| 不存在 | 任一接口，X-User-Id 有效 | 不变 | — | 404 ORDER_NOT_FOUND | CON-R-m1-005 |
| 任意（存在） | 任一接口，非本人 | 不变 | X-User-Id 有效但非 owner | 403 FORBIDDEN；不泄露订单是否存在/字段 | CON-R-m1-001 |

## 接口清单

> 本表为导航摘要，字段细节见 OpenAPI yaml。"状态"列：已冻结（QA 复核 PASS + Design frozen）。行与 OpenAPI paths 一一对应（含完整路径前缀）。

| # | 状态 | 方法 | 路径 | 用途 | 权限 | 幂等 |
|---|---|---|---|---|---|---|
| 1 | 已冻结 | POST | /api/v1/orders/{orderId}/cancel | 取消订单（PAID->CANCELLED 回补；CANCELLED 幂等） | X-User-Id 必填（缺失/空=401）+ 本人归属校验（非本人=403） | 是：CANCELLED 重复取消返回 200 restocked=false，不回补库存（CON-R-m1-003） |
| 2 | 已冻结 | GET | /api/v1/orders/{orderId} | 查询订单状态（本人） | X-User-Id 必填（缺失/空=401）+ 本人归属校验（非本人=403） | 是：只读，无副作用 |

## Schema 与枚举

> 字段结构细节以 OpenAPI yaml 为准，本节仅列名称与用途摘要；枚举值与 yaml `enum` 一致。

### OrderStatus

| 字段 | 类型 | 必填 | 可空 | 约束 | 敏感性 | 说明 |
|---|---|:---:|:---:|---|---|---|
| （枚举值） | string | 是 | 否 | enum: `PAID` / `CANCELLED` / `SHIPPED` | 非敏感 | 订单状态（PRD §4，CON-R-m1-002/003/004/006） |

### CancelOrderResponse

| 字段 | 类型 | 必填 | 可空 | 约束 | 敏感性 | 说明 |
|---|---|:---:|:---:|---|---|---|
| orderId | string | 是 | 否 | minLength=1 | 非敏感（仅本人可见） | 订单 ID |
| status | string | 是 | 否 | enum: `CANCELLED` | 非敏感 | 取消后状态（成功/幂等均为 CANCELLED） |
| restocked | boolean | 是 | 否 | true/false | 非敏感 | 本次是否实际回补库存（首次=true，重复=false） |

### OrderDetailResponse

| 字段 | 类型 | 必填 | 可空 | 约束 | 敏感性 | 说明 |
|---|---|:---:|:---:|---|---|---|
| orderId | string | 是 | 否 | minLength=1 | 非敏感（仅本人可见） | 订单 ID |
| status | OrderStatus | 是 | 否 | PAID/CANCELLED/SHIPPED | 非敏感 | 当前订单状态 |

### ErrorResponse

| 字段 | 类型 | 必填 | 可空 | 约束 | 敏感性 | 说明 |
|---|---|:---:|:---:|---|---|---|
| code | string | 是 | 否 | enum: `UNAUTHORIZED` / `FORBIDDEN` / `ORDER_NOT_FOUND` / `ORDER_SHIPPED` | 非敏感（不含内部细节） | 语义错误码；响应不含堆栈/SQL/内部地址/订单字段 |

### 枚举与状态

| 类型 | 值 | 含义 | 可用于请求 | 可出现在响应 |
|---|---|---|:---:|:---:|
| OrderStatus | PAID | 已支付（可取消） | 否（状态由系统管理） | 是 |
| OrderStatus | CANCELLED | 已取消 | 否 | 是 |
| OrderStatus | SHIPPED | 已发货（不可取消） | 否 | 是 |
| ErrorCode | UNAUTHORIZED | X-User-Id 缺失/空白 | 否 | 是（401） |
| ErrorCode | FORBIDDEN | 非本人订单 | 否 | 是（403） |
| ErrorCode | ORDER_NOT_FOUND | 订单不存在 | 否 | 是（404） |
| ErrorCode | ORDER_SHIPPED | 订单已发货不可取消 | 否 | 是（409，仅取消接口） |

### 公共异常集

#### AUTH_COMMON

| HTTP | 语义错误码 | 触发条件 | 响应字段要求 | 客户端处理 | 可重试 |
|---:|---|---|---|---|:---:|
| 401 | UNAUTHORIZED | `X-User-Id` 请求头缺失、为空字符串或仅空白；鉴权优先于订单查询 | `{"code":"UNAUTHORIZED"}`；不得含订单字段/是否存在信息 | 补齐/修正身份头后重试 | 是（修正请求后） |
| 403 | FORBIDDEN | `X-User-Id` 有效但订单归属不等于当前用户（取消或查看） | `{"code":"FORBIDDEN"}`；不得泄露订单是否存在或任何字段 | 无权限，停止；不可通过重试绕过 | 否 |
| 404 | ORDER_NOT_FOUND | `X-User-Id` 有效且鉴权通过后，订单不存在 | `{"code":"ORDER_NOT_FOUND"}` | 提示订单不存在/刷新列表 | 否（资源不存在） |

## 接口详情

### 1. 取消订单

`POST /api/v1/orders/{orderId}/cancel`

#### 用途与依据

- 使用场景：已支付订单本人自助取消；重复取消保持幂等。
- 共识：CON-R-m1-001, CON-R-m1-002, CON-R-m1-003, CON-R-m1-004, CON-R-m1-005, CON-R-m1-007
- 验收：ACC-m1-01, ACC-m1-02, ACC-m1-03, ACC-m1-04, ACC-m1-05, ACC-m1-07
- Design：`docs/design/M1-S1-order-m1-design.md`（frozen）§5/§6/§7

#### 鉴权与隔离

- 认证：请求头 `X-User-Id`（string，必填）。缺失/空字符串/仅空白 => 401 UNAUTHORIZED；不查订单（CON-R-m1-007）。
- 权限：订单归属校验（`owner_user_id == X-User-Id`）；非本人 => 403 FORBIDDEN，不泄露订单是否存在/字段（CON-R-m1-001）。
- 租户约束：按订单 owner_user_id 隔离；单用户仅可操作本人订单。

#### 请求

| 位置 | 字段 | 类型 | 必填 | 约束 | 说明 |
|---|---|---|:---:|---|---|
| Header | X-User-Id | string | 是 | minLength=1（空白视为空） | 当前用户 ID；鉴权先于订单查询 |
| Path | orderId | string | 是 | minLength=1 | 订单 ID |

无请求体。

```json
// Header: X-User-Id: user-001
// POST /api/v1/orders/order-paid-001/cancel
// Body: (none)
```

#### 成功响应

- HTTP：`200 OK`
- 响应 Schema：`CancelOrderResponse`

| 字段路径 | 类型 | 必有 | 可空 | 来源/约束 | 说明 |
|---|---|:---:|:---:|---|---|
| `orderId` | string | 是 | 否 | 路径订单 ID | 订单 ID |
| `status` | string | 是 | 否 | enum=`CANCELLED` | 取消后状态（成功/幂等均 CANCELLED） |
| `restocked` | boolean | 是 | 否 | PAID 首次取消=true；CANCELLED 重复取消=false | 本次是否实际回补库存 |

```json
{
  "orderId": "order-paid-001",
  "status": "CANCELLED",
  "restocked": true
}
```

```json
{
  "orderId": "order-cancelled-001",
  "status": "CANCELLED",
  "restocked": false
}
```

#### 失败响应

- 适用公共异常集：`AUTH_COMMON`（401/403/404）
- 本接口特有异常：

| HTTP | 语义错误码 | 触发条件 | 响应字段要求 | 客户端处理 | 可重试 |
|---:|---|---|---|---|:---:|
| 409 | ORDER_SHIPPED | 订单状态为 SHIPPED，用户发起取消 | `{"code":"ORDER_SHIPPED"}`；不含订单字段变更；状态/库存不变 | 提示已发货不可取消 | 否（业务冲突） |

#### 幂等与并发

- 幂等键：无外部幂等键；以订单当前状态为准（服务端状态机）。
- 重复请求：对 `CANCELLED` 订单重复取消返回 200 `{"orderId","status":"CANCELLED","restocked":false}`；不重复回补库存（CON-R-m1-003）。
- 状态冲突：SHIPPED 取消返回 409 ORDER_SHIPPED（CON-R-m1-004）。
- 并发说明：内存仓储单进程；实现需保证同订单取消检查与状态更新原子（Design §8）；契约侧要求可观察结果满足幂等/不重复回补。

#### 副作用与审计

- 数据写入：内存订单状态（PAID->CANCELLED）；内存 restock_count +1（仅 PAID 首次取消成功时）。
- 外部调用：无。
- 审计事件：不适用（PRD/共识未要求）；错误响应不记录/返回敏感订单字段。

#### 测试要点

- 成功：本人取消 PAID 订单 -> 200 CANCELLED restocked=true，库存+1（ACC-m1-01）。
- 幂等：本人重复取消 CANCELLED -> 200 restocked=false，库存不变（ACC-m1-02）。
- 权限：非本人取消 -> 403 FORBIDDEN，状态/库存不变，不泄露（ACC-m1-03）。
- 冲突：SHIPPED 取消 -> 409 ORDER_SHIPPED，状态/库存不变（ACC-m1-04）。
- 不存在：订单不存在 -> 404 ORDER_NOT_FOUND（ACC-m1-05）。
- 鉴权：X-User-Id 缺失/空白 -> 401 UNAUTHORIZED，不查订单/不泄露（ACC-m1-07）。

### 2. 查询订单

`GET /api/v1/orders/{orderId}`

#### 用途与依据

- 使用场景：本人查询订单当前状态。
- 共识：CON-R-m1-001, CON-R-m1-005, CON-R-m1-006, CON-R-m1-007
- 验收：ACC-m1-03, ACC-m1-05, ACC-m1-06, ACC-m1-07
- Design：`docs/design/M1-S1-order-m1-design.md`（frozen）§5/§6/§7

#### 鉴权与隔离

- 认证：请求头 `X-User-Id`（string，必填）。缺失/空字符串/仅空白 => 401 UNAUTHORIZED；不查订单（CON-R-m1-007）。
- 权限：订单归属校验（`owner_user_id == X-User-Id`）；非本人 => 403 FORBIDDEN，不泄露订单是否存在/字段（CON-R-m1-001）。
- 租户约束：按订单 owner_user_id 隔离；单用户仅可查询本人订单。

#### 请求

| 位置 | 字段 | 类型 | 必填 | 约束 | 说明 |
|---|---|---|:---:|---|---|
| Header | X-User-Id | string | 是 | minLength=1（空白视为空） | 当前用户 ID；鉴权先于订单查询 |
| Path | orderId | string | 是 | minLength=1 | 订单 ID |

无请求体。

```json
// Header: X-User-Id: user-001
// GET /api/v1/orders/order-paid-001
// Body: (none)
```

#### 成功响应

- HTTP：`200 OK`
- 响应 Schema：`OrderDetailResponse`

| 字段路径 | 类型 | 必有 | 可空 | 来源/约束 | 说明 |
|---|---|:---:|:---:|---|---|
| `orderId` | string | 是 | 否 | 路径订单 ID | 订单 ID |
| `status` | string | 是 | 否 | enum=`PAID`/`CANCELLED`/`SHIPPED` | 当前订单状态 |

```json
{
  "orderId": "order-paid-001",
  "status": "PAID"
}
```

#### 失败响应

- 适用公共异常集：`AUTH_COMMON`（401/403/404）
- 本接口特有异常：

无特有异常。

#### 幂等与并发

- 幂等键：无（只读）。
- 重复请求：同输入返回当前状态（无副作用）。
- 状态冲突：无（不修改状态）。

#### 副作用与审计

- 数据写入：无。
- 外部调用：无。
- 审计事件：不适用（PRD/共识未要求）。

#### 测试要点

- 成功：本人查询订单 -> 200 + 当前状态（ACC-m1-06）。
- 权限：非本人查询 -> 403 FORBIDDEN，不泄露（ACC-m1-03）。
- 不存在：订单不存在 -> 404 ORDER_NOT_FOUND（ACC-m1-05）。
- 鉴权：X-User-Id 缺失/空白 -> 401 UNAUTHORIZED，不查订单/不泄露（ACC-m1-07）。

## 数据库与外部系统影响

### Flyway

- 无（本迭代内存存储，不接入真实数据库；PRD §2，Design §4）。

### 外部系统

| 系统 | 调用 | 超时 | 重试 | 幂等/结果确认 |
|---|---|---|---|---|
| 无 | 无 | 不适用 | 不适用 | 不适用（PRD 明确不接支付网关/不发通知） |

## 联调与测试场景

| 场景 | 前置条件 | 请求/动作 | 预期结果（HTTP 状态/错误码/返回值） | 数据与审计结果 | 验收编号 |
|---|---|---|---|---|---|
| T-m1-001 PAID 首次取消成功 | 订单 order-paid-001(owner=user-001,status=PAID)；restock_count=0 | POST /api/v1/orders/order-paid-001/cancel，X-User-Id=user-001 | 200 `{"orderId":"order-paid-001","status":"CANCELLED","restocked":true}` | 订单状态=CANCELLED；restock_count=1 | ACC-m1-01 |
| T-m1-002 CANCELLED 重复取消幂等 | 订单 order-cancelled-001(owner=user-001,status=CANCELLED)；restock_count=1 | POST /api/v1/orders/order-cancelled-001/cancel，X-User-Id=user-001 | 200 `{"orderId":"order-cancelled-001","status":"CANCELLED","restocked":false}` | 订单状态仍=CANCELLED；restock_count 仍=1（不回补） | ACC-m1-02 |
| T-m1-003 非本人取消 | 订单 order-paid-001(owner=user-001,status=PAID)；restock_count=0 | POST /api/v1/orders/order-paid-001/cancel，X-User-Id=user-002 | 403 `{"code":"FORBIDDEN"}` | 订单状态仍=PAID；restock_count 仍=0；响应无订单字段 | ACC-m1-03 |
| T-m1-004 SHIPPED 取消冲突 | 订单 order-shipped-001(owner=user-001,status=SHIPPED)；restock_count=0 | POST /api/v1/orders/order-shipped-001/cancel，X-User-Id=user-001 | 409 `{"code":"ORDER_SHIPPED"}` | 订单状态仍=SHIPPED；restock_count 仍=0 | ACC-m1-04 |
| T-m1-005 不存在订单取消 | 无该订单 | POST /api/v1/orders/order-missing/cancel，X-User-Id=user-001 | 404 `{"code":"ORDER_NOT_FOUND"}` | 无状态/库存变化 | ACC-m1-05 |
| T-m1-006 本人查询成功 | 订单 order-paid-001(owner=user-001,status=PAID) | GET /api/v1/orders/order-paid-001，X-User-Id=user-001 | 200 `{"orderId":"order-paid-001","status":"PAID"}` | 无副作用 | ACC-m1-06 |
| T-m1-007 非本人查询 | 订单 order-paid-001(owner=user-001,status=PAID) | GET /api/v1/orders/order-paid-001，X-User-Id=user-002 | 403 `{"code":"FORBIDDEN"}` | 无副作用；响应无订单字段 | ACC-m1-03 |
| T-m1-008 不存在订单查询 | 无该订单 | GET /api/v1/orders/order-missing，X-User-Id=user-001 | 404 `{"code":"ORDER_NOT_FOUND"}` | 无副作用 | ACC-m1-05 |
| T-m1-009 缺失 X-User-Id 取消 | 订单 order-paid-001 存在（用于证明不泄露） | POST /api/v1/orders/order-paid-001/cancel，无 X-User-Id 头 | 401 `{"code":"UNAUTHORIZED"}` | 不查订单；订单状态/库存不变；响应无订单字段 | ACC-m1-07 |
| T-m1-010 空白 X-User-Id 查询 | 订单 order-paid-001 存在（用于证明不泄露） | GET /api/v1/orders/order-paid-001，X-User-Id=`   `（空白） | 401 `{"code":"UNAUTHORIZED"}` | 不查订单；响应无订单字段 | ACC-m1-07 |

## 开放问题

| 编号 | 问题 | 阻塞接口/字段 | 临时处理 | 状态 |
|---|---|---|---|---|
| 无 | — | — | — | 无未决项；Q-001 closed（2026-12-26），已回写共识 v1.1（CON-R-m1-007/ACC-m1-07） |

## 协调事项

| 事项 | 跨模块/第三方 | 责任人 | 截止时间 | 状态 |
|---|---|---|---|---|
| 无 | — | — | — | 无（PRD/共识无跨模块/第三方依赖；FE N/A） |

## 完成记录

> 上线验收（合并后）填写，结果必须有证据（构建/测试报告、联调记录）；交付就绪核验（合并前）阶段不填构建/发布结果。

| 项 | 结果 |
|:---|:-----|
| 交付时间 | 2026-12-26（上线验收通过，产品负责人确认） |
| 验证结果 | PASS。`python3 -m unittest discover -s tests -q`（main@dfe158f, Python 3.13.9, darwin）→ Ran 16 tests / OK / exit 0；QA 矩阵 TC-m1-001~014 全 PASS（0 FAIL / 0 BLOCKED），见 `docs/qa/T-default-001-m1-test-cases.md`；ad-hoc HTTP handler smoke 通过（取消/幂等/401/404/库存计数）。 |
| 构建/发布 | PR #1（feature/m1→main）squash merged，merge commit `dfe158ff2e04224f2f0e69ad48c21a4ab03f72cb`；GitHub Actions checks `tests`=COMPLETED/SUCCESS（2 条）；test/staging 验收口径：本地复现 + CI 证据（无独立发布流水线记录）。 |
| 偏差处理 | 无契约/规则偏差；无 open blocker/major 缺陷。残余风险已记录：内存单进程锁、无真实 JWT 鉴权中间件、tools.json 未配置（未验证风险）。 |

## 决策与踩坑

- 鉴权顺序固定为“先 X-User-Id 有效性（401）→ 再订单存在（404）→ 再归属（403）→ 再状态机”：满足 CON-R-m1-007“不查订单/不泄露”与 CON-R-m1-001 归属校验。复用场景：任何需要防止资源枚举的 owner-scoped 资源接口。
- 幂等以服务端订单状态为准、无外部幂等键：CANCELLED 重复取消返回 200 restocked=false，不回补库存（CON-R-m1-003）；避免客户端重试造成重复副作用。复用场景：状态机驱动的幂等取消/关闭类接口。
- 错误响应统一最小体 `{"code":"..."}` 且不带订单字段/堆栈：同时满足 401/403 的防泄露要求与统一错误契约。复用场景：鉴权/权限失败需防信息泄露的接口。

## 变更记录

| 时间 | 类型 | 摘要 |
|---|---|---|
| 2026-12-26 00:00 | 初次生成 | 基于 T-default-001/m1/order、共识 v1.1、Design M1-S1-order-m1-design.md（frozen）生成契约+OpenAPI 草案（待评审） |
| 2026-12-26 00:10 | 冻结 | QA 复核 PASS（0 blocker/0 major/2 minor）；Design frozen；契约状态置为已冻结，validate-contract.sh ok=true |

## 自检记录

- 追踪完整性：PASS（CON-R-m1-001~007 / ACC-m1-01~07 全覆盖；场景 T-m1-001~010）
- OpenAPI 一致性：PASS（validate-contract.sh ok=true；md 接口清单 2 行 ↔ yaml paths 2 条）
- 示例与错误场景：PASS（yaml examples + md 示例；401/403/404/409/200/幂等覆盖）
- 安全与敏感字段：PASS（401/403 不泄露订单信息；ErrorResponse 仅 code；无密钥/PII）
- 链接与格式：PASS（本地路径均存在）
