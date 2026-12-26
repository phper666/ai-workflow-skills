# 共识-order-m1

> 版本：v1.1 · 更新：2026-12-26 · 维护者：张三 · 状态：已发布

## 1. 文档元信息

- 版本：v1.1（已发布）
- 日期：2026-12-26
- 本版本变更摘要：回写 U-001（Q-001）结论：新增 CON-R-m1-007 与 ACC-m1-07，缺失或为空 `X-User-Id` 统一返回 HTTP 401 `{"code":"UNAUTHORIZED"}`；详情见 `docs/spec/变更摘要-order.md`。
- 数据来源：外部 Markdown PRD `docs/prd/2026-12-26-m1-prd.md`（版本 v1.0，产品-张三，2026-12-26）；接入模式 A（直接接入，review 不要求），接受确认引用 `e2e-real-fixture`。
- 输入基线：`docs/spec/inputs/m1.json`；PRD：`docs/prd/2026-12-26-m1-prd.md`（sha256 `c73b8f680ed73879cc9188d000784a36a320b16b04d2b943df8497eff94bdf06`）；原型：`not_applicable`（非 UI 需求）。
- 历史变更摘要：2026-12-26 v1.1 回写 U-001（Q-001 结论）；2026-12-26 v1.0 共识基线发布（见 `docs/spec/变更摘要-order.md`）；v0.1 草稿版本未发布。

## 2. 文档结构总览

- 覆盖章节：§1–§15。
- 平台：后端 HTTP API（非 UI）。
- 子模块/接口范围：
  - `POST /api/v1/orders/{orderId}/cancel`：取消订单
  - `GET /api/v1/orders/{orderId}`：查看订单状态
- 适用范围：`order` 模块的订单取消与订单查询业务；内存订单仓库与内存库存回补计数器（便于本地测试）。
- 不做事项：
  - 不接支付网关、不处理退款
  - 不支持部分商品取消
  - 不支持后台人工审核流程
  - 不发送消息通知
  - 不接入真实数据库（测试环境内存存储）

## 3. 领域术语表

| 术语 | 定义 | 出处 |
|:-----|:-----|:-----|
| 订单（Order） | 以 `orderId` 唯一标识的交易记录，具有状态 `PAID` / `CANCELLED` / `SHIPPED` | PRD §4 |
| 订单所属用户本人 | 由请求头 `X-User-Id` 标识且与订单归属一致的用户 | PRD §3、§5 R1 |
| 取消订单 | 对本人 `PAID` 订单执行取消，成功后订单状态变为 `CANCELLED` 并回补库存 | PRD §4、§5 R2 |
| 幂等取消 | 对已 `CANCELLED` 订单再次取消返回 200，且不重复回补库存 | PRD §4、§5 R3 |
| 库存回补 | 订单取消成功时，内存库存回补计数器 +1；重复取消不再回补 | PRD §2、§4、§5 R2/R3 |
| `restocked` | 取消接口响应中的布尔字段，表示本次请求是否执行了库存回补 | PRD §5 R2/R3 |
| 非本人请求 | `X-User-Id` 与订单归属不一致的请求；返回 403 `FORBIDDEN`，不得泄露订单是否存在或字段 | PRD §3、§5 R1 |
| 未认证请求 | 缺失或为空 `X-User-Id` 的请求；统一返回 401 `UNAUTHORIZED`，不泄露订单信息 | PRD §3；Q-001 结论（v1.1） |

## 4. 模块概述

- 模块定位：`order` 模块，提供已支付但尚未发货订单的自助取消能力及订单状态查询。
- 业务目标：用户可自助取消已支付未发货订单；取消成功后回补库存；重复取消保持幂等。
- 参与角色：订单所属用户本人（经请求头 `X-User-Id` 标识）、其他用户（非本人）。
- 子模块/接口清单：
  - 取消订单：`POST /api/v1/orders/{orderId}/cancel`
  - 查看订单：`GET /api/v1/orders/{orderId}`
- 存储：内存订单仓库 + 内存库存回补计数器（仅本地/测试使用）。

## 5. 业务流程与状态机

### 状态定义

- `PAID`：已支付、尚未发货，可取消。
- `CANCELLED`：已取消，终态；再次取消幂等返回成功且不回补库存。
- `SHIPPED`：已发货，不可取消。

### 合法迁移矩阵

| 当前状态 | 动作 | 触发条件 | 目标状态 | 响应 | 库存影响 | 冲突/异常行为 |
|:---------|:-----|:---------|:---------|:-----|:---------|:--------------|
| `PAID` | 取消订单 | 请求人为订单所属用户本人 | `CANCELLED` | HTTP 200 `{orderId, status:"CANCELLED", restocked:true}` | 库存回补 1 次（计数 +1） | — |
| `CANCELLED` | 取消订单 | 请求人为订单所属用户本人 | `CANCELLED`（不变） | HTTP 200 `{orderId, status:"CANCELLED", restocked:false}` | 不再回补库存 | 幂等，不报错 |
| `SHIPPED` | 取消订单 | 请求人为订单所属用户本人 | `SHIPPED`（不变） | HTTP 409 `{code:"ORDER_SHIPPED"}` | 不变 | 拒绝取消 |
| 订单不存在 | 取消订单 / 查看订单 | 已认证请求（`X-User-Id` 非空） | — | HTTP 404 `{code:"ORDER_NOT_FOUND"}` | 不变 | — |
| 任意存在状态 | 查看订单 | 请求人为订单所属用户本人 | 不变 | HTTP 200 `{orderId, status}` | 不变 | — |
| 任意存在状态 | 取消订单 / 查看订单 | 请求人为非本人 | 不变 | HTTP 403 `{code:"FORBIDDEN"}` | 不变 | 不得泄露订单是否存在或字段 |
| 任意（含不存在） | 取消订单 / 查看订单 | 缺失或为空 `X-User-Id` | 不变 | HTTP 401 `{code:"UNAUTHORIZED"}` | 不变 | 鉴权先于订单查询，不泄露订单信息 |

### 正常流程（取消 PAID 订单）

1. 请求携带 `X-User-Id` 进入 `POST /api/v1/orders/{orderId}/cancel`。
2. 校验订单存在且请求人为订单所属用户本人。
3. 订单状态为 `PAID`：状态迁移为 `CANCELLED`，库存回补计数 +1，返回 HTTP 200 与 `{orderId, status:"CANCELLED", restocked:true}`。

### 异常分支

- 重复取消：状态为 `CANCELLED`，返回 HTTP 200 与 `{orderId, status:"CANCELLED", restocked:false}`，库存不重复增加。
- 已发货：状态为 `SHIPPED`，返回 HTTP 409 `{code:"ORDER_SHIPPED"}`，状态和库存不变。
- 订单不存在：返回 HTTP 404 `{code:"ORDER_NOT_FOUND"}`。
- 非本人操作：返回 HTTP 403 `{code:"FORBIDDEN"}`，不泄露订单是否存在或字段，状态和库存不变。
- 缺失或为空 `X-User-Id`：统一返回 HTTP 401 `{"code":"UNAUTHORIZED"}`，不泄露订单信息（鉴权先于订单查询）；适用于 m1 两个接口及后续同模块需要 `X-User-Id` 鉴权的接口；2026-12-26 生效（Q-001 结论，原 U-001）。

## 6. 角色与权限矩阵

| 角色 | 查看订单（GET） | 取消订单（POST） | 数据范围 | 说明 |
|:-----|:----------------|:-----------------|:---------|:-----|
| 订单所属用户本人（`X-User-Id` 与订单归属一致） | 允许，200 `{orderId, status}` | 允许（按状态机执行） | 仅本人订单 | — |
| 其他用户（非本人） | 拒绝，403 `{"code":"FORBIDDEN"}` | 拒绝，403 `{"code":"FORBIDDEN"}` | 无 | 不得泄露订单是否存在或字段 |
| 缺失或为空 `X-User-Id`（未认证） | 拒绝，401 `{"code":"UNAUTHORIZED"}` | 拒绝，401 `{"code":"UNAUTHORIZED"}` | 无 | 鉴权先于订单查询，不泄露订单信息；适用于 m1 两个接口及后续同模块需要 `X-User-Id` 鉴权的接口；2026-12-26 生效 |

## 7. 字段业务定义

| 字段 | 位置 | 语义 | 类型/枚举 | 必填 | 默认值/计算 | 敏感性/约束 |
|:-----|:-----|:-----|:----------|:-----|:------------|:------------|
| `orderId` | 路径参数、响应 | 订单唯一标识 | 字符串（PRD 未限定格式） | 是 | — | — |
| `status` | 响应 | 订单当前状态 | `PAID` / `CANCELLED` / `SHIPPED` | 是 | 取订单当前状态 | — |
| `restocked` | 取消接口响应 | 本次取消是否执行库存回补 | boolean | 是（取消成功响应） | `PAID -> CANCELLED` 首次取消为 `true`；`CANCELLED` 重复取消为 `false` | — |
| `code` | 错误响应 | 错误码 | `UNAUTHORIZED` / `FORBIDDEN` / `ORDER_SHIPPED` / `ORDER_NOT_FOUND` | 是（错误响应） | 按场景返回 | 非本人请求不得泄露订单是否存在或字段；缺失/空 `X-User-Id` 仅返回 `UNAUTHORIZED` |
| `X-User-Id` | 请求头 | 当前请求用户标识 | 字符串 | 是（鉴权必需） | 缺失或为空 → HTTP 401 `{"code":"UNAUTHORIZED"}` | 用于本人身份校验；缺失或为空不泄露订单信息 |
| 库存回补计数器 | 内存状态 | 记录已回补库存次数 | 整数 | — | 每次 `PAID -> CANCELLED` 取消成功 +1 | 测试环境内存存储 |

## 8. 业务规则清单

| 编号 | 规则描述 | 来源 | 当前结论 | 变更状态 |
|:-----|:---------|:-----|:---------|:---------|
| CON-R-m1-001 | 仅订单所属用户本人可查看或取消订单；非本人请求返回 403 + `{"code":"FORBIDDEN"}`，不得泄露订单是否存在或字段。 | PRD §3、§5 R1 | 已明确 | 稳定 |
| CON-R-m1-002 | `PAID` 订单取消成功：状态变为 `CANCELLED`，HTTP 200，响应 `{orderId, status:"CANCELLED", restocked:true}`，库存计数 +1。 | PRD §4、§5 R2 | 已明确 | 稳定 |
| CON-R-m1-003 | `CANCELLED` 订单重复取消幂等：HTTP 200，响应 `{orderId, status:"CANCELLED", restocked:false}`，不再回补库存。 | PRD §4、§5 R3 | 已明确 | 稳定 |
| CON-R-m1-004 | `SHIPPED` 订单取消返回 HTTP 409 `{code:"ORDER_SHIPPED"}`，订单状态和库存不变。 | PRD §4、§5 R4 | 已明确 | 稳定 |
| CON-R-m1-005 | 订单不存在时取消或查看返回 HTTP 404 `{code:"ORDER_NOT_FOUND"}`。 | PRD §4、§5 R5 | 已明确 | 稳定 |
| CON-R-m1-006 | `GET` 查询订单：本人返回 HTTP 200 `{orderId, status}`；非本人 403；订单不存在 404。 | PRD §5 R6 | 已明确 | 稳定 |
| CON-R-m1-007 | 请求头 `X-User-Id` 缺失或为空时，`POST /api/v1/orders/{orderId}/cancel` 与 `GET /api/v1/orders/{orderId}` 统一返回 HTTP 401 + `{"code":"UNAUTHORIZED"}`，不泄露订单信息；适用于 m1 两个接口及后续同模块需要 `X-User-Id` 鉴权的接口。 | PRD §3、§7 U-1；Q-001 结论（2026-12-26 生效） | 已明确 | 新增 |

### 验收标准（AC）

| 编号 | 验收标准（可测试） | 关联规则 | 来源 |
|:-----|:-------------------|:---------|:-----|
| ACC-m1-01 | 本人取消 `PAID` 订单成功，HTTP 200、状态 `CANCELLED`、`restocked=true`、库存计数 +1。 | CON-R-m1-002 | PRD §6 ACC-1 |
| ACC-m1-02 | 重复取消 `CANCELLED` 订单返回 HTTP 200、`restocked=false`，库存计数不重复增加。 | CON-R-m1-003 | PRD §6 ACC-2 |
| ACC-m1-03 | 非本人取消或查看订单返回 HTTP 403 `FORBIDDEN`，订单状态与库存不变。 | CON-R-m1-001 | PRD §6 ACC-3 |
| ACC-m1-04 | `SHIPPED` 订单取消返回 HTTP 409 `ORDER_SHIPPED`，状态与库存不变。 | CON-R-m1-004 | PRD §6 ACC-4 |
| ACC-m1-05 | 不存在订单取消/查看返回 HTTP 404 `ORDER_NOT_FOUND`。 | CON-R-m1-005 | PRD §6 ACC-5（含取消与查看） |
| ACC-m1-06 | 本人查询订单返回 HTTP 200 与当前状态。 | CON-R-m1-006 | PRD §6 ACC-6 |
| ACC-m1-07 | 缺失或为空 `X-User-Id` 请求取消或查看订单，返回 HTTP 401 `{"code":"UNAUTHORIZED"}`，响应体不泄露订单信息（含订单是否存在或字段）。 | CON-R-m1-007 | Q-001 结论（原 U-001，2026-12-26 生效） |

### 非功能与数据合规约束（按需）

| 类别 | 要求 | 验收方式/来源 |
|:-----|:-----|:--------------|
| 性能/容量/可用性 | 不适用（PRD 未规定） | — |
| 数据保留/删除/归档 | 不适用（PRD 规定测试环境使用内存存储，不接入真实数据库） | PRD §2 |
| 审计/PII/合规 | 不适用（PRD 未规定；非本人请求不得泄露订单是否存在或字段） | PRD §3、§5 R1 |

## 9. 枚举值与常量

- 订单状态：`PAID`、`CANCELLED`、`SHIPPED`。
- 错误码：`UNAUTHORIZED`（401）、`FORBIDDEN`（403）、`ORDER_SHIPPED`（409）、`ORDER_NOT_FOUND`（404）。
- 响应字段 `restocked`：`true` / `false`。
- 库存回补数量：首次取消成功回补 1 次（库存计数 +1）。
- 身份请求头：`X-User-Id`（鉴权必需；缺失或为空 → HTTP 401 `UNAUTHORIZED`）。
- 接口路径：`POST /api/v1/orders/{orderId}/cancel`、`GET /api/v1/orders/{orderId}`。
- 缺失或为空 `X-User-Id` 统一返回 HTTP 401 `{"code":"UNAUTHORIZED"}`，不泄露订单信息；适用于 m1 两个接口及后续同模块所有需要 `X-User-Id` 鉴权的接口；生效时间 2026-12-26（Q-001 结论，原 §11 U-001）。

## 10. 第三方对接

本模块不涉及第三方对接：PRD 明确不接支付网关、不处理退款、不发送消息通知。

## 11. 未决项登记

| 编号 | 问题 | 负责人 | 阻断等级 | 状态 | 结论 | 回写位置 |
|:-----|:-----|:-------|:---------|:-----|:-----|:---------|
| U-001 | 请求头缺失 `X-User-Id` 时应返回 401 `UNAUTHORIZED` 还是按匿名拒绝？ | 张三（PM） | P1 | closed | 缺失或为空 `X-User-Id` 时，`POST /api/v1/orders/{orderId}/cancel` 与 `GET /api/v1/orders/{orderId}` 统一返回 HTTP 401 `{"code":"UNAUTHORIZED"}`，不泄露订单信息；适用范围：order 模块 m1 两个接口及后续同模块需要 `X-User-Id` 鉴权的接口；生效时间：2026-12-26 | §5、§6、§7、§8、§9、§13；Q-001（2026-12-26） |

- 说明：U-001 对应 PRD §7 未决项 U-1，已由 Q-001 结论关闭并回写共识 v1.1（PM 张三，2026-12-26）；Q-001 已由 BE 李四复核并关闭（closed，2026-12-26）。

## 12. 页面交互规范

本模块不涉及：非 UI 需求（`ui_impact=false`），无前端页面交互。

## 13. 后端任务规范

### 取消订单（`POST /api/v1/orders/{orderId}/cancel`）

- 触发条件：收到取消订单请求，携带请求头 `X-User-Id`。
- 处理范围：按 `orderId` 查询订单，校验请求人是否为订单所属用户本人，再按订单状态执行取消。
- 跳过条件：无（订单不存在直接返回 404）。
- 执行逻辑：
  - 请求头 `X-User-Id` 缺失或为空 → 401 `{code:"UNAUTHORIZED"}`，不泄露订单信息（鉴权先于订单查询）。
  - 订单不存在 → 404 `{code:"ORDER_NOT_FOUND"}`。
  - 非本人 → 403 `{code:"FORBIDDEN"}`，不泄露订单是否存在或字段。
  - `PAID` → 状态置为 `CANCELLED`，库存回补计数 +1，返回 200 `{orderId, status:"CANCELLED", restocked:true}`。
  - `CANCELLED` → 幂等返回 200 `{orderId, status:"CANCELLED", restocked:false}`，不再回补库存。
  - `SHIPPED` → 返回 409 `{code:"ORDER_SHIPPED"}`，状态和库存不变。
- 异常：缺失或为空 `X-User-Id` → HTTP 401 `{"code":"UNAUTHORIZED"}`，不泄露订单信息（Q-001 结论，原 U-001；2026-12-26 生效，适用于 m1 两个接口及后续同模块需要 `X-User-Id` 鉴权的接口）。
- 幂等性：`CANCELLED` 订单重复取消幂等，不重复回补库存。

### 查看订单（`GET /api/v1/orders/{orderId}`）

- 触发条件：收到订单查询请求，携带请求头 `X-User-Id`。
- 处理范围：按 `orderId` 查询订单，校验请求人是否为订单所属用户本人。
- 执行逻辑：
  - 请求头 `X-User-Id` 缺失或为空 → 401 `{code:"UNAUTHORIZED"}`，不泄露订单信息（鉴权先于订单查询）。
  - 订单不存在 → 404 `{code:"ORDER_NOT_FOUND"}`。
  - 非本人 → 403 `{code:"FORBIDDEN"}`，不泄露订单是否存在或字段。
  - 本人 → 200 `{orderId, status}`。
- 异常：缺失或为空 `X-User-Id` → HTTP 401 `{"code":"UNAUTHORIZED"}`，不泄露订单信息（Q-001 结论，原 U-001；2026-12-26 生效，适用于 m1 两个接口及后续同模块需要 `X-User-Id` 鉴权的接口）。
- 幂等性：只读查询，无副作用。

## 14. 端差异汇总

本模块不涉及多端差异：仅后端 HTTP API，无前端与多端载体。

## 15. 附录与版本记录

- 页面清单：不适用（非 UI 需求）。
- 子需求清单（Phase 4 拆解，绑定共识 v1.1；仅 PM 侧）：

| 编号 | 名称 | 规则绑定 | 验收标准 | 来源 PRD | 依赖 | 顺序 | PM ticket id |
|:-----|:-----|:---------|:---------|:---------|:-----|:-----|:-------------|
| S1 | 订单取消与查询 API | CON-R-m1-001 ~ CON-R-m1-007 | ACC-m1-01 ~ ACC-m1-07 | `docs/prd/2026-12-26-m1-prd.md` | 无 | 1 | T-default-001（`docs/spec/tickets/T-default-001.md`） |
- 规则索引：`docs/spec/规则索引.md`（CON-R-m1-001 ~ CON-R-m1-007）。
- 验收标准索引：ACC-m1-01 ~ ACC-m1-07。
- 未决项：U-001 已关闭（Q-001 结论，回写 v1.1）；无其他未决项。

| 版本 | 日期 | 变更摘要条目引用 |
|:-----|:-----|:-----------------|
| v1.1 | 2026-12-26 | 见 `docs/spec/变更摘要-order.md`「## 2026-12-26 v1.1」 |
| v1.0 | 2026-12-26 | 见 `docs/spec/变更摘要-order.md`「## 2026-12-26 v1.0」 |
