# 影响清单（CON-R-m1-007 变更）

> 生成：2026-12-26；工具：`ref_scan.py`；复核：2026-12-26（BE 李四）。状态全部已确认，无待复核项。

| 受影响产物 | 路径/行 | 类型 | 处理方式 | 责任人 | 状态 |
|:--|:--|:--|:--|:--|:--|
| `docs/api/local-T-default-001-m1-api-contract.md` | `docs/api/local-T-default-001-m1-api-contract.md:20, 21, 22, 23, 24, 75, 150, 156, 240, 246, 339, 360` | api | 已对齐：契约追踪/错误码/示例/复核记录已含 CON-R-m1-007 与 401 UNAUTHORIZED（缺失/空 X-User-Id 不查订单），无需修改 | 李四 | 已确认 |
| `docs/design/M1-S1-order-m1-design.md` | `docs/design/M1-S1-order-m1-design.md:36, 88, 109, 161` | design | 已对齐：鉴权顺序（先校验 header→401 不查订单）、流程图/风险项均覆盖 CON-R-m1-007，无需修改 | 李四 | 已确认 |
| `docs/qa/T-default-001-m1-test-cases.md` | `docs/qa/T-default-001-m1-test-cases.md:13, 40, 69, 70, 71, 72` | qa | 已对齐：TC-m1-011~014 覆盖缺失/空串/空白 header×取消/查看 401，结果 PASS，无需修改 | 赵六 | 已确认 |
| `docs/spec/tickets/T-default-001.md` | `docs/spec/tickets/T-default-001.md:37, 44` | ticket | 已对齐：ticket 绑定 CON-R-m1-007/ACC-m1-07，状态 Done，无需修改 | 张三 | 已确认 |
| `docs/spec/共识-order-m1.md` | `docs/spec/共识-order-m1.md:9, 115, 127, 203, 204` | consensus | 已对齐：共识 v1.1 含 CON-R-m1-007/ACC-m1-07 定义与变更记录；本阶段不改正文 | 张三 | 已确认 |
| `docs/spec/变更摘要-order.md` | `docs/spec/变更摘要-order.md:5` | change-summary | 已对齐：v1.1 已记录 CON-R-m1-007 变更摘要，无需修改 | 张三 | 已确认 |
| `docs/spec/变更摘要.md` | `docs/spec/变更摘要.md:5` | change-summary | 已对齐：索引行指向 order v1.1 CON-R-m1-007，无需修改 | 张三 | 已确认 |
| `docs/spec/规则索引.md` | `docs/spec/规则索引.md:13` | rule-index | 已对齐：CON-R-m1-007 已登记指向共识 §2.2/#7，无需修改 | 张三 | 已确认 |

## 复核结论

- 引用扫描：`ref_scan.py scan --repo . --rule CON-R-m1-007 --write-impact --json`，scanned_files=21，references=8 条（8 文件）。
- 对齐检查：契约/QA/Design/共识/规则索引/变更摘要/ticket 均已与 v1.1 + CON-R-m1-007（缺失/空 X-User-Id → 401 UNAUTHORIZED，不查订单不泄露）对齐。
- 未修改：未改动契约条款、QA 用例条款、Design 方案、共识正文。
- 待复核项：无。无待指派项。
- 参考 lessons：`lessons_checked: 0`（module=order，tags=auth,api-contract,validation，无 active 命中）。
