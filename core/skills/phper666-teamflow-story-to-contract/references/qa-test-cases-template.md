# QA 验收用例矩阵（模板）

> 命名：新需求推荐 `docs/qa/<id>-<slug>-test-cases.md`（含需求标识防跨项目重名）；旧 `docs/qa/<id>-test-cases.md` 仍兼容（校验/glob 均支持 `*-test-cases.md`）。

> 写入项目 `docs/qa/<id>-<slug>-test-cases.md`（`<id>` 与契约/设计/记录同 id + 需求标识）。
> 由 QA 在契约复核（`phper666-teamflow-story-to-contract` 复核模式）时生成草稿，随契约冻结定稿；**交付就绪核验（合并前）只检查矩阵就绪，PR 合并后 test/staging 上线验收阶段才执行并记录证据**。
> 用例绑定：需求标识 + 共识版本 + 规则编号 + 验收编号 + 契约场景；变更传播时可按规则编号定位受影响用例。

## 元信息

| 项 | 值 |
|:--|:--|
| 需求标识 | `<prd_slug / 需求 slug>` |
| 子需求 / ticket | `<子需求编号 / ticket ID>` |
| 共识文档 + 版本 | `docs/spec/共识-<模块>-<需求标识>.md @ v<X.Y>` |
| 规则编号 | `CON-R-<需求标识>-001, ...` |
| 契约 + 版本 | `docs/api/<platform>-<item>-<prd_slug>-api-contract.md`（冻结版本） |
| 输入基线 | `docs/spec/inputs/<slug>.json`（不兼容无 inputs 元数据的旧路径） |
| PRD / 原型 | `docs/prd/<首次日期>-<slug>-prd.md` / UI 类 `docs/prototype/<首次日期>-<slug>-prototype`（非 UI 写不涉及；缺失记录风险） |
| 契约冻结状态 | `待评审 / 已冻结`（复核通过时更新） |
| QA 负责人 / 日期 | `<姓名 / YYYY-MM-DD>` |
| 构建 / 环境 | `<commit / build / env>`（执行时填） |
| 外部校验备注 | `<外部 CI/提交后钩子名称，可空；不接 API>` |

## 覆盖矩阵（验收项/规则 → TC）

| 来源类型 | 来源编号/验收项 | 对应用例 IDs | 覆盖状态/缺口说明 |
|:--|:--|:--|:--|
| 共识验收 | ACC-m1-01 | TC-m1-001, TC-m1-002 | 已覆盖 |
| 规则 | CON-R-m1-003 | TC-m1-003 | 已覆盖 |
| 契约场景 | TS-04 | TC-m1-004 | 已覆盖 |
| 补充 QA 风险 | 权限越权 | TC-m1-020 | 已覆盖 |
| — | <未覆盖项> | — | 缺口：原因 + 风险接受人 |

> 要求：每个验收项/关键规则至少一个 TC；缺口必须显式列明并由 QA/PM 确认。验收标准编号统一引用共识 §8 `ACC-<需求标识>-<序号>`（如 `ACC-m1-01`）。

## 用例清单

| TC ID | 关联（验收/规则/契约场景） | 类型 | 前置条件 | 步骤/请求 | 预期结果 | 执行方式 | 结果 | 证据 | 缺陷/备注 |
|:--|:--|:--|:--|:--|:--|:--|:--|:--|:--|
| TC-m1-001 | ACC-m1-01 / CON-R-m1-001 / TS-01 | 正常 | 用户已登录 | POST /orders ... | 201 + 订单状态待支付 | 自动 | PASS | logs/... | |
| TC-m1-002 | CON-R-m1-002 / TS-02 | 异常 | 库存不足 | POST /orders ... | 409 + 错误码 OUT_OF_STOCK | 自动 | FAIL | logs/... | BUG-123 |
| TC-m1-003 | CON-R-m1-003 | 边界/权限 | 非本人订单 | GET /orders/{id} | 403 | 手工 | BLOCKED | 截图... | 待环境 |

## 执行记录 / 缺陷闭环

- 执行环境/构建：`<commit/build/env>`
- PASS/FAIL/BLOCKED 统计：`...`
- 失败缺陷：`BUG-xxx`（关联 TC / 严重度）；修复后重跑失败 TC + 回归；同一缺陷 2 次未过 → 升级人工
- 回归：受契约/规则变更影响的 TC 重新执行
- QA 准出：无 open blocker/major 缺陷；blocker TC 全部 PASS（或责任人显式接受并记录理由）；覆盖缺口已确认
- 残余风险：

## QA 结论

- [ ] 通过（上线验收通过、可关闭 ticket）
- [ ] 退回（缺口/缺陷清单）
- QA 签字/日期：
