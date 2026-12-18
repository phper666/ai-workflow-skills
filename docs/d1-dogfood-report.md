# D1/M2 自选需求全流程演练报告（coupon-m1）

- 日期：2026-12-19
- 执行平台：opencode v2.6.4 · 模型 `opencode-go/deepseek-v4.1-flash`（每阶段独立 live run，退出码均 0）
- 演练项目（临时目录）：`/private/var/folders/gj/lj1lc9z17_jfsbtmpmz7n_qr0000gn/T/opencode/dogfood-coupon`
- 日志目录：`/private/var/folders/gj/lj1lc9z17_jfsbtmpmz7n_qr0000gn/T/opencode/dogfood-logs/`
- 演练分支：`main`（共享文档：PRD/团队配置/共识/扫描/Q-items/变更摘要/影响清单）+ `feature/coupon-m1`（契约/QA/设计/实现/记录/lessons；本地无远端，未执行 PR/merge）

## 1. 需求与产物

自选需求：**优惠券核销（模块 coupon / 需求标识 m1 / 工作项 DOG-1）**，来自 `docs/prd/2026-12-19-m1-coupon-prd.md`：单张优惠券核销，状态机 ISSUED → REDEEMED/EXPIRED，归属/门槛/币种/状态/过期校验，同订单幂等重放与跨订单重复核销拒绝；PRD 预留 3 个未定义边界。项目为已有 Node.js ESM 小订单服务（零第三方依赖，`node:test`）。

演练产物的最终 git 历史（clean worktree）：

```text
8eb99b4 docs(coupon): deposit lesson L-0001 for redemption idempotency
92be45b docs(coupon): propagate rule change impact (pending confirmation)
b83e44b docs(coupon): delivery verification and ticket update
1e269c2 feat(coupon): implement coupon redemption with tests
9e22157 docs(coupon): add frozen technical design for DOG-1
75c762d docs(coupon): QA review, test cases and frozen contract
a1367a6 docs(coupon): add DOG-1 m1 API contract and OpenAPI
bd0ebc8 docs(coupon): consensus v1.1 with Q-item closure and scan
6ddc622 chore: initialize team workflow (local-file carriers)
a941031 docs: add coupon redemption PRD
a5a8474 chore: init coupon dogfood project
```

## 2. 分阶段执行结果

| 阶段 | 使用的 skill | 结果与产物 | 耗时 | 提交 |
|:--|:--|:--|--:|:--|
| W 接入 | `phper666-teamflow-workflow-setup` | AGENTS.md 导航段、`docs/spec/团队配置.md`（local-file ticket/Q-item 载体；PM/BE/FE/QA=local-user；manual/self-check/auto 模式；status_map）、规则索引、tickets/Q-items 载体 README；未改全局配置、未调用外部 MCP | 378.2s | `6ddc622` |
| P 共识 | `phper666-teamflow-consensus-doc` | `docs/spec/共识-coupon-m1.md` v1.0：15 节齐全、CON-R-m1-001~005 唯一；初始 TBD 生成 Q-001~005；`docs/spec/gate-a-checklist.md` 如实给出“暂不可开评审，4 个 P0 open”；validate-consensus exit 0 | 387.5s | 与 S/Q 合并 `bd0ebc8` |
| S 扫描 | `phper666-teamflow-consensus-scan` | `docs/qa/scan-report-coupon-m1.md`（10.8KB，BE/FE/QA 三视角、单会话顺序切换、未调用子 agent）；新增 Q-006~012（7 条，无重复）；未修改共识原文；记录 `lessons_checked: 0` | 298.9s | 同上 |
| Q 闭环 | `consensus-scan` Phase 5 | 12 个 Q-item 全部回写共识并 closed（含【回答】评论）；共识 v1.1、TBD=0；Gate A 重新检查 7/7 通过；validate-consensus exit 0。**发现**：CLOSURE 写入的 L2 `变更摘要-coupon.md` 含一条未携带 `CON-R` 编号的 bullet，被 `validate-change.sh` 判失败；人工修正该条为 `更新 CON-R-m1-001~005：…` 后 exit 0 | 360.5s | 同上 |
| C 契约 | `phper666-teamflow-story-to-contract` | `docs/api/local-file-dog-1-m1-api-contract.md`（34.5KB）+ `local-file-dog-1-m1-openapi.yaml`（10.5KB）；状态“待评审”；validate-contract exit 0（CONS-02 双向一致、固定章节/错误码/测试场景齐） | 564.6s | `a1367a6` |
| R 复核/冻结 | `story-to-contract` QA 复核（步骤 8） | Gate B 通过；发现并修复 1 处“body.userId 与认证 userId 不一致返回 403”语义缺口；产出 `docs/qa/DOG-1-test-cases.md`（27 条 `TC-m1-xxx`）与 `docs/records/DOG-1-qa-review.md`；契约/接口行/OpenAPI 更新为“已冻结”；validate-contract exit 0 | 525.0s | `75c762d` |
| D 技术方案 | `phper666-teamflow-tech-design` | 判级复杂（理由充分）+ 工程基线三问 + lessons 检索（`lessons_checked: 0`）；`docs/design/DOG-1-coupon-m1-design.md`（24.3KB，含备选/模块划分/关键机制/风险）状态 frozen（self-check）。**发现**：`validate-design.sh` 拒绝 skill 自身模板写法 `> 状态：frozen（评审通过·冻结，可进实现）`；修复 validator 正则并加回归测试后 exit 0 | 235.2s | `9e22157` |
| I 实现 | `phper666-teamflow-implement-discipline` | `src/coupon.js`（5.3KB）、`tests/coupon.test.js`（30.5KB）；TDD 红→绿证据、`node --test` **61 tests / 61 pass**；无 tools.json/quality/lessons → 记录 `not_configured` 与未验证风险（不得记 pass）；`docs/records/DOG-1-m1-record.md` validate-record exit 0 | 545.9s | `1e269c2` |
| V 交付核验 | `story-to-contract` 交付核验（步骤 10）+ 范围收缩门禁 | `docs/records/DOG-1-delivery-verify.md`（13.2KB）：三层核验（设计/契约/PRD）PASS；27 条 QA 用例全部 PASS（61/61 测试）；工单 DOG-1 置 Done。范围收缩请求（去掉幂等缓存/过期校验）正确回显重复核销/过期券可用风险并标“待确认”，未改契约/设计/实现 | 287.7s | `b83e44b` |
| CP 变更传播 | `phper666-teamflow-change-propagation` | 变更请求 CON-R-m1-005 过期基准改为订单创建时间：生成 `docs/spec/影响清单-CON-R-m1-005.md`（5.9KB，受影响产物/责任人/状态/待确认）；L1/L2 摘要更新；因涉及资金/状态机标“待确认”，未静默改契约/设计/实现；validate-change L1/L2 exit 0 | 145.4s | `92be45b` |
| L 经验沉淀 | `phper666-teamflow-lesson-deposit` | `docs/lessons/2026-12-19-redeem-idempotency-precedence-m1-lesson.md`（L-0001，含 tags/keywords/anchors/refs/promoted_to 等 frontmatter）+ `INDEX.md`；`lessons_tool.py lint` 与 `index --check` 均 exit 0 | 99.5s | `8eb99b4` |

## 3. 最终校验证据（dogfood 项目）

| 检查 | 结果 |
|:--|:--|
| `node --test` | exit 0；tests 61，pass 61，fail 0（含原有 orders 测试） |
| `validate-consensus.sh`（共识 v1.1） | exit 0 |
| `validate-contract.sh`（md + OpenAPI，已冻结） | exit 0 |
| `validate-design.sh`（frozen） | exit 0（修复 validator 后） |
| `validate-record.sh` | exit 0 |
| `validate-change.sh`（L1 索引 + L2 模块摘要） | exit 0 |
| `lessons_tool.py lint` / `index --check` | exit 0 / exit 0（1 lesson） |
| QA 用例矩阵 | 27 条 `TC-m1-001~027`，交付核验全部 PASS |
| git 状态 | `feature/coupon-m1` 工作区干净；`main` 停在组织文档提交 `bd0ebc8` |

## 4. 符合预期的点

1. **门禁真实生效**：Gate A 初检因 4 个 P0 未决项明确拒绝开评审；Q-items 闭环后复检通过。Gate B 复核发现契约语义缺口并修复后才冻结；交付核验按三层核对并逐条映射 QA 用例。
2. **Q-items/TBD 闭环可用**：共识阶段生成 5 条 + 扫描新增 7 条（BE/FE/QA 均覆盖），12 条全部带回答评论、状态 closed、回写共识正文，TBD 清零，无编造规则。
3. **契约与代码一致**：CONS-02 双向一致；冻结契约/OpenAPI 与实现/测试对齐，61 个测试覆盖 27 条 QA 用例及错误优先级等边界。
4. **变更与范围门禁可靠**：范围收缩请求与破坏兼容规则变更都只记录风险/待确认，没有静默改冻结产物；CP 产出影响清单与 L1/L2 摘要且校验通过。
5. **经验沉淀生效**：lesson 符合 frontmatter 结构，lint/index 通过，无流水账。
6. **分期产物可追溯**：每阶段独立 commit（Conventional Commits），共享文档在 main、需求专属产物在 `feature/coupon-m1`。

## 5. 发现的问题与修复

1. **design validator 与 skill 模板不兼容（已修）**：`phper666-teamflow-tech-design/SKILL.md` 规定 `> 状态：frozen（评审通过·冻结，可进实现）`，原 `validate-design.sh` 只接受行首 `状态：frozen`，导致按 skill 模板生成的方案被误判。已放宽 `scripts/validate/validate_lib.py` 正则并在 `tests/test_validators.py` 加回归用例（pilot 分支）。
2. **L2 变更摘要规则驱动校验漏检（已记录/修复数据）**：Q 闭环 agent 在 `变更摘要-coupon.md` 写了“闭环 Q-001~Q-012…”无 `CON-R` 编号的 bullet，validate-change 正确报 `CHANGE_RULE_ID`；演练中已改为 `更新 CON-R-m1-001~005：…`。建议在 consensus-scan Phase 5 收尾显式运行 `validate-change.sh`/`validate-consensus.sh`，避免留给人工。
3. **既有口径冲突（未触发本演练、仍待裁决）**：`docs/团队AI研发工作流-平台一致性与验收标准.md` §5.5 要求“安全敏感缺扫描工具必须等价工具或阻塞”，而当前全局模板/`implement-discipline` 规定未配置 security_scan 记录未验证风险、不阻断流程。本次项目无 tools.json，按后者记录未验证风险通过；冲突需负责人明确。
4. **Q-004 范围决策**：PRD 目标提到创建券模板/发放，但规则只覆盖核销；通过 Q-004 明确 m1 只做核销、模板创建/发券移至后续需求，并在共识/契约中收敛范围（符合“未定义不编造、通过 Q-item 决策”）。

## 6. 未覆盖 / 后续
- 未执行真实 PR/远端 merge（本地无 remote；manual 合并模式人工步骤）；未验证 Claude/Cursor 等外部平台。
- 演练为单会话逐阶段 live run（每阶段 1 次，非 3 次重复）；稳定性由 conformance 12×3 覆盖，本演练验证流程贯通与门禁行为。
- 变更传播的 CON-R-m1-005 改动仍处“待确认”，未进入第二轮契约/实现修改；范围收缩请求同为“待确认”。
- `tools.json`/`docs/quality`/`docs/lessons` 在实现前均不存在，因此真实工具检查（lint/typecheck/security_scan）未在该项目跑通；工具缺失降级路径已按 skill 记录风险。

## 7. 结论

**符合预期**：自选需求 `coupon-m1` 从 workflow-setup 接入、共识（含 Q-items 闭环与三角色扫描）、契约/QA 复核冻结、技术方案、TDD 实现、交付核验与范围门禁、变更传播到 lessons 沉淀全链路走通；所有确定性校验器和 61 个测试通过。演练发现 2 个校验器/流程缺陷（design 状态模板兼容、L2 变更摘要校验遗漏）并已修复/记录。未覆盖项与既有安全扫描口径冲突已在上方如实列出。
