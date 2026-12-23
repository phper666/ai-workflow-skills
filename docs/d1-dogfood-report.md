# D1/M2 自选需求全流程演练报告（coupon-m1）

- 日期：2026-12-19
- 执行平台：opencode v2.6.4 · 模型 `opencode-go/deepseek-v4.1-flash`（每阶段独立 live run，退出码均 0）
- 演练项目（临时目录）：`/private/var/folders/gj/lj1lc9z17_jfsbtmpmz7n_qr0000gn/T/opencode/dogfood-coupon`
- 日志目录：`/private/var/folders/gj/lj1lc9z17_jfsbtmpmz7n_qr0000gn/T/opencode/dogfood-logs/`
- 仓库：私有 GitHub 仓库 `phper666/ai-workflow-dogfood-coupon-m1`（本地目录 `/private/.../T/opencode/dogfood-coupon`）；PR **#1** https://github.com/phper666/ai-workflow-dogfood-coupon-m1/pull/1 已合并（merge commit `618d11c`），已清理已合并分支。
- 分支历史：`main`（共享文档：PRD/团队配置/共识/扫描/Q-items/变更摘要/影响清单）+ `feature/coupon-m1`（契约/QA/设计/实现/记录/lessons，PR 合并后已删除本地/远端分支）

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
| CP 变更传播 | `phper666-teamflow-change-propagation` | 变更请求 CON-R-m1-005 过期基准改为订单创建时间：生成 `docs/spec/影响清单-CON-R-m1-005.md`（5.9KB，受影响产物/责任人/状态）；L1/L2 摘要更新；因涉及资金/状态机首轮标“待确认”，未静默改契约/设计/实现；validate-change L1/L2 exit 0（确认后第二轮见 §2.1） | 145.4s | `92be45b` |
| L 经验沉淀 | `phper666-teamflow-lesson-deposit` | `docs/lessons/2026-12-19-redeem-idempotency-precedence-m1-lesson.md`（L-0001，含 tags/keywords/anchors/refs/promoted_to 等 frontmatter）+ `INDEX.md`；`lessons_tool.py lint` 与 `index --check` 均 exit 0 | 99.5s | `8eb99b4` |

### 2.1 第二轮变更与真实 PR/远端合并（2026-12-19 续做）

- 变更传播第二次执行（R2 live run，693.9s，commit `b817f38`）：负责人确认 CON-R-m1-005，将过期基准从服务器 `now`/`Date.now()` 改为订单创建时间 `order.createdAt`（`Date.parse(order.createdAt) >= Date.parse(expiresAt)`；缺失/非法 `order.createdAt` 返回 422 INVALID_ARGUMENT；`now` 仅保留用于生成 `redeemedAt`，不参与过期判定）。共识升至 v1.2；规则索引、L1/L2 变更摘要、影响清单状态（确认/已完成）、契约+OpenAPI、技术方案、QA 用例、实现/测试、记录、Gate A、lesson 全部同步更新；`node --test` **67 tests / 67 pass**。
- 范围收缩请求（不做幂等缓存、不做过期校验）：负责人决策为**拒绝（不采纳）**，在 `docs/records/DOG-1-delivery-verify.md` 改记为“已评估：拒绝（不采纳）”，保留原幂等与过期校验实现未改。
- 真实远端与 PR 合并：创建私有 GitHub 仓库 `phper666/ai-workflow-dogfood-coupon-m1`，推送 `main` 与 `feature/coupon-m1`，创建 PR **#1**（https://github.com/phper666/ai-workflow-dogfood-coupon-m1/pull/1）并以 merge commit **`618d11c2e362da045a768306bc4d673b87adfdf8`** 合并（mergedAt `2026-12-19T02:42:55Z`）；切回 main fast-forward 同步、删除本地及远端已合并分支并 `fetch --prune`，最终工作区 clean；合并后 main 跑 `node --test` 67/67 pass，全部校验器 exit 0。

## 3. 最终校验证据（dogfood 项目）

| 检查 | 结果 |
|:--|:--|
| `node --test`（合并后 main） | exit 0；tests 67，pass 67，fail 0（含原有 orders 测试） |
| `validate-consensus.sh`（共识 v1.2） | exit 0 |
| `validate-contract.sh`（md + OpenAPI，已冻结） | exit 0 |
| `validate-design.sh`（frozen） | exit 0（修复 validator 后） |
| `validate-record.sh` | exit 0 |
| `validate-change.sh`（L1 索引 + L2 模块摘要） | exit 0 |
| `lessons_tool.py lint` / `index --check` | exit 0 / exit 0（1 lesson） |
| QA 用例矩阵 | 29 条 `TC-m1-001~029`（R2 新增 028/029 覆盖 order.createdAt 边界/非法值） |
| git 状态 | `main` 与 `origin/main` 同步、工作区干净；PR #1 合并 commit `618d11c`；无残留 feature 分支 |

## 4. 符合预期的点

1. **门禁真实生效**：Gate A 初检因 4 个 P0 未决项明确拒绝开评审；Q-items 闭环后复检通过。Gate B 复核发现契约语义缺口并修复后才冻结；交付核验按三层核对并逐条映射 QA 用例。
2. **Q-items/TBD 闭环可用**：共识阶段生成 5 条 + 扫描新增 7 条（BE/FE/QA 均覆盖），12 条全部带回答评论、状态 closed、回写共识正文，TBD 清零，无编造规则。
3. **契约与代码一致**：CONS-02 双向一致；冻结契约/OpenAPI 与实现/测试对齐，最终 67 个测试覆盖 29 条 QA 用例及错误优先级等边界。
4. **变更与范围门禁可靠**：破坏兼容规则变更（CON-R-m1-005）首次停在待确认并产出影响清单，确认后第二轮完整传播到共识 v1.2/契约/设计/实现/测试/QA/记录/lesson 且全部校验器通过；范围收缩请求（去掉幂等/过期校验）经评估拒绝并留档，未静默改冻结产物。真实 PR #1 已合并到远端 main 并清理分支。
5. **经验沉淀生效**：lesson 符合 frontmatter 结构，lint/index 通过，无流水账。
6. **分期产物可追溯**：每阶段独立 commit（Conventional Commits），共享文档在 main、需求专属产物在 `feature/coupon-m1`；PR #1 合并后清理 feature 分支。

## 5. 发现的问题与修复

1. **design validator 与 skill 模板不兼容（已修）**：`core/skills/phper666-teamflow-tech-design/SKILL.md` 规定 `> 状态：frozen（评审通过·冻结，可进实现）`，原 `validate-design.sh` 只接受行首 `状态：frozen`，导致按 skill 模板生成的方案被误判。已放宽 `scripts/validate/validate_lib.py` 正则并在 `tests/test_validators.py` 加回归用例（pilot 分支）。
2. **L2 变更摘要规则驱动校验漏检（已记录/修复数据）**：Q 闭环 agent 在 `变更摘要-coupon.md` 写了“闭环 Q-001~Q-012…”无 `CON-R` 编号的 bullet，validate-change 正确报 `CHANGE_RULE_ID`；演练中已改为 `更新 CON-R-m1-001~005：…`。建议在 consensus-scan Phase 5 收尾显式运行 `validate-change.sh`/`validate-consensus.sh`，避免留给人工。
3. **安全扫描口径冲突（已按负责人拍板 A 收敛）**：原验收标准 §5.5 要求“安全敏感缺扫描工具必须等价工具或阻塞”，与全局模板/implement-discipline 的“未配置 security_scan 记录未验证风险、不阻断流程”冲突。负责人 2026-12-19 拍板 A：本地流程不阻断，安全敏感优先 fallback/等价工具，仍无则明确记录未验证风险并由客户 CI 强卡；已配置 security_scan 时 findings 不得静默忽略。验收标准/27 平台 manifest/文档/T4 断言已同步；S08-security 子例验证等价 fallback 路径。
4. **Q-004 范围决策**：PRD 目标提到创建券模板/发放，但规则只覆盖核销；通过 Q-004 明确 m1 只做核销、模板创建/发券移至后续需求，并在共识/契约中收敛范围（符合“未定义不编造、通过 Q-item 决策”）。

## 6. 未覆盖 / 后续
- 未验证 Claude/Cursor 等外部平台；演练仅覆盖 opencode 参考平台。
- 演练为单会话逐阶段 live run（每阶段 1 次，非 3 次重复；R2 为综合角色执行）；稳定性由 conformance 12×3 覆盖，本演练验证流程贯通与门禁行为。
- `tools.json`/`docs/quality`/`docs/lessons` 在实现前均不存在，因此真实工具检查（lint/typecheck/security_scan）未在该项目直接跑通；工具缺失降级路径已按 skill 记录风险（安全敏感等价扫描 fallback 证据由 conformance S08-security 覆盖）。
- 私有 GitHub 仓库为演练产物（`phper666/ai-workflow-dogfood-coupon-m1`），未自动删除；如需可手动清理。

## 7. 结论

**符合预期**：自选需求 `coupon-m1` 从 workflow-setup 接入、共识（含 Q-items 闭环与三角色扫描）、契约/QA 复核冻结、技术方案、TDD 实现、交付核验与范围门禁、变更传播到 lessons 沉淀全链路走通；确认后的 CON-R-m1-005 第二轮变更完成全产物同步、范围收缩请求按门禁拒绝留档、真实 GitHub PR #1 合并并清理分支，合并后 67/67 测试与全部校验器通过。演练发现 2 个校验器/流程缺陷（design 状态模板兼容、L2 变更摘要校验遗漏）并已修复/记录。未覆盖项与既有安全扫描口径冲突已在上方如实列出。
