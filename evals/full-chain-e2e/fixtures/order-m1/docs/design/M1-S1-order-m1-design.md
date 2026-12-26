# M1-S1 订单取消与查询 API Design Review 文档

> 使用说明：所有产品需求都必须产出本文件（1 份，不另写第二份“技术方案”）。**默认 Design-first：开发先写技术方案文档（draft）→ 团队基于这份文档做技术评审/design review（是否开会由团队决定）→ 评审问题闭环 → 文档 frozen → 再由设计收敛并冻结契约/OpenAPI → 开发；进入开发前 Design Review 文档与契约均须 frozen。接口外部已固定时可走 Contract-first：契约先冻结 → 再产出本实现设计文档 → frozen。** 常规/小需求可精简填写（不适用字段写“不适用（原因）”）；复杂/安全敏感填完整。会上问题写入 §7 并按影响路由更新相关产物。

## 0. 评审信息

- 关联 PRD / 需求 ticket：`docs/prd/2026-12-26-m1-prd.md`（v1.0，m1/order）；`docs/spec/tickets/T-default-001.md`（T-default-001）；共识 `docs/spec/共识-order-m1.md`（v1.1，已发布）
- 作者 / 日期 / 版本：BE 李四 / 2026-12-26 / v1.0
- 判级：复杂 + 安全敏感（叠加）；触发原因：涉及鉴权/权限（`X-User-Id` 身份校验、401/403、非本人信息防泄露，CON-R-m1-001/007）+ 关键状态机/幂等（`PAID->CANCELLED`、重复取消幂等、`SHIPPED` 冲突、库存回补计数，CON-R-m1-002~004）；命中判级矩阵“复杂”（状态机/契约边界）与“安全敏感”（权限/数据防泄露）硬条件，故至少复杂/安全敏感，采用完整版 Design Review。
- 文档状态：frozen
- 评审方式：self-check（团队决定不开会；按 `docs/spec/团队配置.md` 项目级默认 self-check，AI 自查通过即 frozen）
- 评审结论：通过（self-check，无 blocker）
- 评审角色建议：架构师、产品、领导、前端、QA（实际参会按团队决定填写）；本次实际：BE 李四 self-check
- 参考 lessons：lessons_checked: 0（命令：`python3 $HOME/AI/project/ai-workflow-skills/core/skills/phper666-teamflow-lesson-deposit/scripts/lessons_tool.py find --repo . --module order --text "订单取消 查询 API 鉴权 X-User-Id 状态机 幂等 库存回补 内存存储 HTTP 401 403 404 409" --tags architecture,config,performance,concurrency,data-migration --limit 10 --json`；count=0，无可复用 active lesson）

## 1. 背景与目标

- 业务目标：为已支付未发货订单提供自助取消与订单状态查询 HTTP API；取消成功回补库存；重复取消幂等；防止越权与信息泄露（来源：PRD §1、共识 §1/§2）。
- 本需求范围：`POST /api/v1/orders/{orderId}/cancel`、`GET /api/v1/orders/{orderId}`；内存订单仓库 + 内存库存回补计数器（本地/测试）；鉴权/权限/状态机/幂等/错误码按 CON-R-m1-001~007（共识 §8）。
- 非目标（不做什么）：不接支付网关/退款；不支持部分商品取消；不支持后台人工审核；不发送消息通知；不接入真实数据库（共识 §2）。
- 关键约束：时间/成本不适用（PRD 未规定）；兼容性=遵循共识/契约字段与错误码（契约冻结后为唯一权威）；合规/安全=非本人请求与未认证请求不得泄露订单是否存在或字段（CON-R-m1-001/007）；存储仅内存（PRD §2）。

## 2. 现状与问题

- 现有实现 / 调用链 / 数据流：仓库当前为最小骨架（`src/__init__.py`、`tests/test_smoke.py`、`pyproject.toml`），无业务 HTTP API、无订单领域模型、无仓储；本需求为 greenfield 单模块增量。
- 本次要解决的核心问题：实现订单取消/查询的可测试 HTTP API，正确执行鉴权顺序、归属校验、状态机迁移、幂等与库存回补，错误响应稳定且不泄露信息（CON-R-m1-001~007，ACC-m1-01~07）。
- 不做会造成什么影响：用户无法自助取消 PAID 订单；重复取消可能重复回补库存；越权/未认证请求可能泄露订单信息或造成错误状态迁移。

## 3. 方案设计

### 3.1 总体方案与流程图

- 架构 / 流程文字说明：
  - 单进程 Python 标准库 HTTP 服务（建议 `http.server.ThreadingHTTPServer` + `BaseHTTPRequestHandler` 或等价最小路由），不引入第三方框架（遵循 backend conventions：最小可运行骨架、标准库优先）。
  - 分层（最小）：`http/handler`（路由/解析/响应序列化）→ `service/order_service`（鉴权顺序、归属校验、状态机、幂等、回补编排）→ `repo/order_repo`（内存订单存储）+ `repo/stock_repo`（内存库存回补计数器）→ `domain/order`（状态枚举/实体）。
  - 鉴权顺序（硬约束）：先校验 `X-User-Id` 存在且非空（空字符串/仅空白视为空）→ 缺失/空直接 401 `{"code":"UNAUTHORIZED"}`，不做订单查询；再查订单是否存在（不存在 404）；再校验归属（非本人 403，不泄露字段）；最后按状态机处理。该顺序满足 CON-R-m1-007“鉴权先于订单查询，不泄露订单信息”与 CON-R-m1-001。
  - 并发：内存仓储对单订单取消操作使用同一把进程内锁（或按 orderId 粒度锁）保护“读状态-判定-写状态-回补计数”临界区，避免并发取消导致双回补；查询只读无副作用。
- 流程图 / 时序图（Mermaid、图片或链接；至少给出主要调用/数据流）：

```mermaid
flowchart TD
  A[HTTP Request] --> B{X-User-Id 缺失/为空?}
  B -- 是 --> U401[401 UNAUTHORIZED\n不查订单]
  B -- 否 --> C[查询订单 orderId]
  C --> D{订单存在?}
  D -- 否 --> N404[404 ORDER_NOT_FOUND]
  D -- 是 --> E{X-User-Id == owner?}
  E -- 否 --> F403[403 FORBIDDEN\n不泄露字段]
  E -- 是 --> G{操作类型}
  G -- GET --> OK200G[200 {orderId,status}]
  G -- POST cancel --> H{status}
  H -- PAID --> P[状态->CANCELLED\nrestock_count+1\n200 restocked=true]
  H -- CANCELLED --> I[状态不变\n200 restocked=false]
  H -- SHIPPED --> S409[409 ORDER_SHIPPED]
```

### 3.2 数据库表字段设计

- 新增/变更表（无则写“不适用”）：

| 表名 | 字段 | 类型 | 可空 | 默认值 | 索引/约束 | 说明 |
|:--|:--|:--|:--:|:--|:--|:--|
| （不适用） | — | — | — | — | — | PRD §2 明确“不接入真实数据库（测试环境内存存储）”；无 DB 表 |

- 数据迁移 / 索引 / 历史数据修复 / 回滚 SQL（或迁移文件链接）：不适用（无数据库）。内存结构由代码初始化；回滚为发版回退/进程重启（内存态不持久化）。

### 3.3 API 接口与数据结构

- HTTP 接口（无则写“不适用”；Design-first 可先引用/内嵌**契约草案**，技术评审后收敛为 `docs/api/...` 冻结契约；Contract-first 引用已冻结契约）；正式接口字段以契约/OpenAPI 为唯一权威：
  - 契约（待下一阶段生成/冻结，Design-first）：`docs/api/order-m1-api-contract.md`（待生成）；OpenAPI：`docs/api/order-m1-openapi.yaml`（待生成）。**本阶段不冻结契约**；接口字段/错误码/响应结构以共识 CON-R-m1-001~007 与后续冻结契约为准。
- library / cli 接口（如有；函数签名/命令）：不适用（本需求为 HTTP API；内部 Python 函数签名属实现细节，不作为对外契约）。

| 方法/标识 | 路径/入口 | 用途 | 鉴权 | 幂等 |
|:--|:--|:--|:--|:--|
| POST | `/api/v1/orders/{orderId}/cancel` | 取消订单（PAID->CANCELLED，回补库存） | 必需 `X-User-Id`（缺失/空=401）；本人校验（非本人=403） | 是：`CANCELLED` 重复取消返回 200 `restocked=false`，不重复回补（CON-R-m1-003） |
| GET | `/api/v1/orders/{orderId}` | 查询订单状态 | 必需 `X-User-Id`（缺失/空=401）；本人校验（非本人=403） | 是：只读无副作用（CON-R-m1-006） |

- 关键请求 / 响应结构、错误码、枚举（详见契约/OpenAPI）：
  - 请求头：`X-User-Id`（字符串，必需；缺失/空白视为空）。
  - 成功响应：取消成功 `200 {"orderId":"...","status":"CANCELLED","restocked":true|false}`；查询 `200 {"orderId":"...","status":"PAID|CANCELLED|SHIPPED"}`。
  - 错误响应：`401 {"code":"UNAUTHORIZED"}`、`403 {"code":"FORBIDDEN"}`、`404 {"code":"ORDER_NOT_FOUND"}`、`409 {"code":"ORDER_SHIPPED"}`。
  - 字段/枚举唯一权威：后续 `docs/api/order-m1-api-contract.md` + `docs/api/order-m1-openapi.yaml`（冻结后）；本设计仅摘要，不复制字段表为权威。

### 3.4 关键流程与边界

- 状态机 / 幂等 / 并发 / 事务 / 一致性 / 异常 / 降级 / 重试 / 回调：
  - 状态机（唯一合法迁移）：`PAID -> CANCELLED`（取消成功，回补 1 次）；`CANCELLED -> CANCELLED`（幂等）；`SHIPPED` 不可取消（409）。来源：CON-R-m1-002/003/004，共识 §5。
  - 鉴权与查找顺序（防泄露）：(1) `X-User-Id` 缺失/空 => 401，不查订单；(2) 订单不存在 => 404；(3) 非本人 => 403；(4) 本人再执行业务。满足 CON-R-m1-007/001。
  - 幂等：取消接口对 `CANCELLED` 返回 200 `restocked=false` 且不增加库存计数（CON-R-m1-003）。实现上以订单当前状态为准，不依赖外部幂等键。
  - 并发：同一 `orderId` 取消临界区加锁（进程内 `threading.Lock` 按订单粒度或仓储全局锁，最小实现可全局锁）；锁内完成“读-判定-写-回补计数”以保证不双回补、不丢状态。GET 无锁要求（读内存引用/快照）。
  - 事务/一致性：内存单进程无分布式事务；以进程内锁保证取消+回补计数的原子性；进程重启后内存态丢失（符合 PRD 测试环境约束）。
  - 异常/降级：未知路径/方法返回 404/405（实现约定，契约阶段定稿）；请求体非 JSON/非法不影响本需求（取消/查询无 body）；内部异常返回 500 通用错误（不泄露内部细节）——契约阶段可明确。
  - 重试/回调：不适用（无外部调用、无回调）。
  - 边界：`orderId` 为空路径按路由不匹配处理；`X-User-Id` 仅空白视为空；库存回补计数器为进程内整数，仅用于验证“回补次数不重复”。

### 3.5 依赖服务与上下游

- 是否依赖其他服务/中间件/第三方（无则写“不适用”）：

| 服务/系统 | 用途 | 协议/调用方式 | 超时/重试 | 失败降级 | 负责人/联系人 |
|:--|:--|:--|:--|:--|:--|
| （不适用） | — | — | — | — | PRD 明确不接支付网关/退款/消息通知/真实 DB |

- 上下游协作方 / 版本依赖 / 环境差异：无上游/下游服务；运行依赖 Python 3.10+ 标准库；本地/测试环境内存存储。

### 3.6 权限、安全、兼容性

- 权限 / 鉴权 / 租户 / 敏感数据：
  - 身份来源：请求头 `X-User-Id`（字符串）。缺失或为空（含仅空白）=> 401 `{"code":"UNAUTHORIZED"}`，不泄露订单信息（CON-R-m1-007）。
  - 归属校验：订单 `owner_user_id == X-User-Id` 才允许查看/取消；否则 403 `{"code":"FORBIDDEN"}`，响应体不含订单字段，不泄露订单是否存在/字段（CON-R-m1-001）。
  - 鉴权先于订单查询：缺失/空 `X-User-Id` 不触发仓储查询（防侧信道泄露）。
  - 租户：不适用（PRD 未定义多租户）；按单租户用户归属处理。
  - 敏感数据：订单信息视为用户数据；错误响应仅返回 `code`，不返回订单详情/owner；日志不得记录敏感字段超出必要范围（遵循 backend conventions 安全基线）。
- 对现有调用方 / 数据 / 版本兼容性的影响：新服务/新接口，无现有调用方；内存存储无历史数据迁移；后续切换真实 DB 需新需求/契约评审（不在本期）。

### 3.7 回滚方案

- 上线后发现问题如何回退（发版本身可人工处理，这里只给回滚策略）：
  - 代码回滚：回退到上一版本/提交（git revert 或回滚部署包）；服务无 DB 迁移，无需数据回滚脚本。
  - 运行态：进程重启即清空内存订单/库存计数（测试环境可接受）；回滚后行为恢复到上一版本。
  - 触发条件：取消后状态错误、库存重复回补、鉴权/越权泄露、5xx 飙升。
  - 数据/兼容：无持久化数据；若后续引入 DB，需补充迁移回滚（本期不适用）。

### 3.8 工程约束与基线

- git 现场 / worktree：git 仓库已存在；当前分支 `feature/m1`（需求专属分支，clean）；符合“feature 分支=需求专属”规则。
- 脚手架 / 依赖 / 技术栈决策：已有 `pyproject.toml`（`name=order-cancel-service`，`requires-python>=3.10`，无第三方依赖）、`src/__init__.py`、`README.md`；技术栈=Python 3.10+ 标准库（与 PRD/AGENTS/约定一致）。实现将补齐最小包结构（`src/order_cancel_service/` 或等价可运行模块）与启动入口，不引入框架。
- 测试框架 / 分层：已存在 `tests/test_smoke.py`；`unittest`（标准库，`python -m unittest discover -s tests -p "test*.py"`）为基线。分层：单测必选（状态机/鉴权顺序/幂等/回补计数/错误码）；集成测试=HTTP 层通过 `http.client`/`ThreadingHTTPServer` 进程内调用验证（必选，因跨 handler-service-repo 协作）；e2e 不适用（无真实 DB/外部系统）。
- 代码仓开发规范（BE/FE 各自代码仓，不放 docs 仓）：`AGENTS.md` 指向 `docs/development/backend-development-conventions.md`（模板 `core/templates/后端开发规范模板.md` / `前端开发规范模板.md`）；本方案引用该规范。构建/测试/lint/PR CI review 命令：
  - 测试：`python3 -m unittest discover -s tests -p "test*.py" -q`
  - 构建：不适用（纯 Python 标准库，无编译构建）；可选语法检查 `python3 -m compileall src tests`
  - lint/typecheck：未配置（`docs/spec/tools.json` 不存在）；按规范可选 `ruff`/`mypy`，本期未配置，记录未验证风险
  - PR/CI review：`.github/workflows/ci.yml`（PR 自动跑单测）；合并模式 manual（`docs/spec/团队配置.md`）
- 质量/安全检查状态（可选工具未配置时如实记录风险）：`docs/spec/tools.json` 未配置；lint/typecheck/code_review/security_scan 均未本地验证，记录为“未验证风险”（不阻断流程）；安全敏感项通过设计约束+单测/集成测试覆盖（鉴权顺序、403/401 防泄露、并发回补）。

## 4. 备选方案与取舍

| 方案 | 优点 | 风险/成本 | 是否选择/原因 |
|:--|:--|:--|:--|
| A. Python 标准库 `http.server` + 内存仓储 + 分层（handler/service/repo/domain） | 零依赖、与 PRD/约定一致、可测、实现最小且清晰 | 需手写路由/JSON/错误映射；并发需显式锁 | **选择**：满足范围与约束，最小可运行，符合“最小改动/标准库优先” |
| B. FastAPI/Flask 等框架 | 路由/校验/文档便利 | 引入第三方依赖，与“标准库、无第三方依赖”当前骨架不一致；对 2 个接口过重 | 不选：YAGNI，超出最小范围 |
| C. 单文件脚本无分层 | 代码更少 | 状态机/鉴权/仓储耦合，测试难定位，后续扩展差 | 不选：可测性差，不利于 AC 覆盖 |

## 5. 测试与验收重点

- 单元测试：
  - service/repo 层：PAID 取消成功（状态+restocked+库存计数+1）；CANCELLED 重复取消幂等（不回补）；SHIPPED 拒绝（409，状态/库存不变）；不存在 404；非本人 403（不泄露）；缺失/空 `X-User-Id` 401（不查订单）。
  - 鉴权顺序：缺失/空 `X-User-Id` 时仓储查询不被调用（可用 fake repo 断言）。
  - 并发（可选但建议）：同一 PAID 订单并发取消仅一次回补。
- 接口/集成/联调测试：
  - 通过 `ThreadingHTTPServer` + `http.client`（或 `urllib`）做进程内 HTTP 集成测试，覆盖 2 个端点、全部错误码/成功响应体字段。
  - 验证响应 JSON、HTTP status、`Content-Type`、错误体仅含 `code`（防泄露）。
- QA 验收重点场景（绑定 `docs/qa/` 用例编号）：
  - ACC-m1-01~ACC-m1-07 全覆盖（QA 用例下一阶段产出于 `docs/qa/`，用例 ID 将绑定 ACC/CON-R；本设计要求至少 TC 覆盖 ACC-01 本人取消 PAID、ACC-02 重复取消、ACC-03 非本人、ACC-04 SHIPPED、ACC-05 不存在、ACC-06 本人查询、ACC-07 缺失/空 X-User-Id）。
- 可观测性 / 日志 / 监控 / 告警（如需要）：最小结构化日志（请求路径/方法/status/耗时，不记录敏感订单字段/完整用户标识明文策略按实现约定）；无监控告警平台（本地/测试服务）。

## 6. 风险与未决问题

| 风险/问题 | 影响 | 缓解措施 / 负责人 | 截止 | 状态 |
|:--|:--|:--|:--|:--|
| 鉴权顺序实现错误（先查订单再判 401） | 可能泄露订单存在性（违反 CON-R-m1-007） | service 层首步校验 header；单测断言缺失/空 header 时 repo 未被查询；代码评审检查（BE 李四） | 实现前/PR | open->实现关闭 |
| 并发取消导致双回补 | 库存计数错误（违反 CON-R-m1-002/003） | orderId 粒度锁包裹读-判定-写-回补；补并发测试（BE 李四） | 实现阶段 | open->实现关闭 |
| 非本人对不存在订单的响应语义（404 vs 403）存在信息可推断空间 | 认证用户可区分不存在/非本人（矩阵导致） | 严格按共识矩阵实现（已认证不存在=404，非本人存在=403）；CON-R-m1-001 防泄露目标按已发布共识执行；如需更严策略需产品新 Q-item（PM 张三） | 已记录 | open（已知约束，按共识执行） |
| 内存存储重启丢失 | 测试数据不持久 | PRD 明确接受；不做 DB（BE 李四） | N/A | closed（按范围接受） |
| `docs/spec/tools.json` 未配置 lint/typecheck/security_scan | 自动化质量/安全信号缺失 | 记录未验证风险；PR CI 跑 unittest；后续可补配 tools.json（BE 李四） | 后续 | open（风险已记录） |

## 7. 评审问题与行动项

> 会上或异步评审提出的每个问题都要登记；blocker 未关闭前文档保持 draft/有条件通过，不得进入开发拆票。级别：blocker / major / minor；影响产物：design / consensus / contract / QA / code。

| ID | 提出角色 | 问题 / 结论 | 级别 | 影响产物 | 处理方式 | 负责人 | 截止 | 状态 |
|:--|:--|:--|:--|:--|:--|:--|:--|:--|
| DR-001 | BE（李四，self-check） | 鉴权/状态机/幂等/防泄露均在共识 v1.1 明确；无未决 U/Q；Design 按 Design-first 产出，契约下一阶段冻结。结论：可进入契约阶段。 | minor | design / contract | 自检确认；契约阶段按本设计+共识收敛字段 | 李四 | 2026-12-26 | closed |

**问题更新路由**：
- 纯实现方案调整 → 只更新本文档 + §9 变更记录；
- 业务规则/边界歧义 → 建/更新 Q-item → 回写共识升版本 → 变更传播（`ref_scan.py` + 影响清单）→ 契约/QA/Design 同步；
- 接口/字段/错误码/数据模型变化 → 更新契约 + OpenAPI（如 HTTP）+ QA 用例 + 本文档；
- 验收场景变化 → 更新 QA 验收文档；
- 更新后运行 `python3 scripts/workflow-check.py --repo .` / `validate-workflow-consistency.py` 校验一致性；blocker 关闭并经复核确认后再置 frozen。

## 8. Design Review 会议记录

- 评审方式（团队决定）：未开会（团队决定 / 文档走查 / 作者自检） / 会议评审：**团队决定不开会，采用作者 self-check**（依据 `docs/spec/团队配置.md` 评审机制 self-check）。
- 参会角色：BE 李四（self-check）；PM 张三 / FE 王五 / QA 赵六未参会（非会议评审）。
- 会议结论：通过 / 有条件通过 / 退回（无 blocker 才能 frozen）：**通过**（无 blocker，DR-001 closed）。
- 复评记录（如有）：不适用。

## 9. 变更记录

| 日期 | 版本 | 变更摘要 | 是否影响共识/契约/QA |
|:--|:--|:--|:--|
| 2026-12-26 | v1.0 | 初稿+自检通过并 frozen；覆盖 CON-R-m1-001~007/ACC-m1-01~07；Design-first，契约待下一阶段生成 | 否（契约/QA 下一阶段产出） |
