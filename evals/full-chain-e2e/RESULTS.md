# 真实需求完整流程 E2E 实测结果

> 与 `evals/workflow-behavior/`（单 skill 隔离场景）互补：本目录在**同一个真实 GitHub 仓库**上按阶段跑完整研发流程，逐阶段保留真实产物与 git 历史，最后用确定性门禁链复检。
> 运行方式：`python3 evals/full-chain-e2e/run_e2e.py --repo <clone> --stage <name>`；离线门禁复检：`--check --slug <slug> --module <module>`；确定性回归：`PYTHONPATH= python3 -m unittest tests.test_full_chain_e2e -v`。

## 模型与执行环境（重要偏差说明）

- 仓库历史基线模型为 `opencode-go/deepseek-v4.1-flash`；本次实测时该账号 OpenCode Go 周/月额度已耗尽（HTTP 429 `GoUsageLimitError`），因此真实 agent 阶段改用本机可用的免费模型 **`opencode/iceman-free`**（`opencode run --auto --format json --model opencode/iceman-free`）。
- 这属于**模型变更下的完整流程实测**，结果不能直接等同于原基线模型表现；但恰好检验了流程在较弱/不同模型下的 Gate 约束与自纠能力。
- GitHub 账号 `phper666`（`gh` 已认证），两个真实私有测试仓库均由该账号创建并托管。

## 主链路 A：真实 Markdown PRD（订单取消服务）

- 仓库：`https://github.com/phper666/aiwf-e2e-order-cancel-20261226`（private）
- 真实 PRD：`docs/prd/2026-12-26-m1-prd.md`（v1.0，非 UI 后端 HTTP API，含 7 条规则、6 条 AC、1 个未决项 U-1）

| 阶段 | 真实动作 / 产物 | 门禁与结论 |
|:--|:--|:--|
| 0 接入 + Intake（模式 A） | `workflow-setup` 布局 C；`docs/spec/inputs/m1.json` + PRD sha256 + 输入索引 | `validate-intake` / `intake-index` ok |
| 1 建共识 + 发布 | `docs/spec/共识-order-m1.md` v1.0（15 节、CON-R-m1-001~006、ACC-m1-01~06、U-001） | `validate-consensus` ok |
| 2 扫描 + Q-item | `Q-001`（缺失 X-User-Id 语义）PM 回答 401 + BE 复核 closed；回写共识 v1.1（+CON-R-m1-007 / ACC-m1-07） | `qitem_local.py check` ok；PRD 原件未改 |
| 3 Gate A + 拆解 | S1 + PM ticket `T-default-001` | WF-1~5 ok（WF-6 缺下游属预期） |
| 4 Design Review | `docs/design/M1-S1-order-m1-design.md`（复杂+安全敏感、完整版、frozen、self-check、工程基线三问、lessons_checked=0） | `validate-design` ok |
| 5 契约 + QA | `docs/api/local-T-default-001-m1-api-contract.md` + OpenAPI 3.0.3；`docs/qa/T-default-001-m1-test-cases.md`（TC-m1-001~014）；QA 复核 PASS 后冻结契约 | `validate-contract` 2 次 ok；WF-6 转 ok |
| 6 实现（TDD） | `src/order_service/`（HTTP handler/server/内存仓储/库存回补）；`tests/test_order_cancel_api.py`；`docs/records/M1-S1-m1-record.md` | TDD red→green；`unittest` 16 OK；`validate-record`/`workflow-check` ok |
| 7 交付就绪核验 | 记录追加 `### 交付就绪核验（合并前）`；ticket Todo→Verify（未 Done） | `merge-readiness` ok；`pr-slug-gate` ok |
| 8 PR 合并（manual） | PR #1 `feature/m1 -> main`；agent 按 manual 模式不自行 merge；人工合并 squash `dfe158f`；CI 2 checks SUCCESS；清理本地/远程分支 | `gh pr view 1` MERGED |
| 9 QA 执行 + 上线验收 | 14/14 TC PASS（另 1 条附加用例 PASS）；QA 矩阵回写、契约完成记录、上线验收记录；ticket Verify→Done | `validate-contract`/`validate-record` ok |
| 10 变更传播 + 沉淀 | `影响清单-CON-R-m1-007.md`（8 引用全已确认）；2 条 lessons（L-0001/L-0002）+ INDEX | `lessons_tool.py lint/index/refs` ok；`workflow-check` ok |

- 最终 main 提交链：`6ae2ec4` → `20e0b16` → `7892706` → `9f5eb57` → `ae5681d` → `dfe158f`(PR #1) → `b36fc4a` → `54d79c3`。
- 离线门禁复检：`9/9 PASS`（`run_e2e.py --check`）；全流程确定性回归 `tests/test_full_chain_e2e.py` 6/6 PASS。

## 主链路 B：真实 PDF PRD（积分兑换服务）

- 仓库：`https://github.com/phper666/aiwf-e2e-pdf-points-20261226`（private）
- 真实 PDF PRD：`docs/prd/2026-12-26-p1-prd.pdf`（2 页，中文，pdfplumber 提取 1681 字符，sha256 `9e74cccc16244988b8c26a3c0ee7e91dbc828895a3a84ed1ec83fc58339975fb`）

| 阶段 | 真实动作 / 产物 | 门禁与结论 |
|:--|:--|:--|
| 0 接入 + PDF Intake | `intake-convert.py convert` → staging `prd.md`（58 行，converter=pdfplumber）；确认后落 `docs/prd/2026-12-26-p1-prd.md` + `docs/spec/inputs/p1.json`（含 PDF `source_sha256`）；PDF 原件保留 | `validate-intake` ok；`intake-index` ok |
| 1 共识 v1.0 | `docs/spec/共识-points-p1.md`（7 规则/7 AC/U-001 券码有效期） | `validate-consensus` ok |
| 2 扫描 + Q-001 | PM 决策券码有效期 30 天（服务端 UTC）→ 共识 v1.1（+CON-R-p1-008/ACC-p1-08，U-001 closed）；Gate A + S1 + ticket | `qitem_local.py check` ok；WF-1~5 ok |
| 3 Design + 契约 + QA | `feature/p1-s1`；Design frozen；契约/OpenAPI 含 400/401/403/404/409、requestId 幂等、`couponExpiresAt`；QA 13 TC，复核 PASS 后冻结契约 | `validate-design` / `validate-contract` ok；commit `84867b1` |
| 4 实现 + 交付核验 | `src/app.py`、`tests/test_points_api.py`、`docs/records/M1-S1-p1-record.md`；TDD red→green（15 tests OK）；ticket Todo→Verify | `merge-readiness --slug p1` ok、`pr-slug-gate` ok、`workflow-check` ok；`feature/p1-s1@06bf672` |
| 5 PR 合并（manual） | PR #1 `feature/p1-s1 -> main`；agent 未自行 merge；人工 squash `1ca7e5f`；CI 2 checks SUCCESS；分支清理 | `gh pr view 1` MERGED |
| 6 QA 执行 + 上线验收 + 沉淀 | 15 tests OK，TC-p1-001~013 13/13 PASS；QA 矩阵/契约完成记录/上线验收回写；ticket Verify→Done；2 条 lessons + INDEX | `workflow-check` 11/11、`validate-workflow-consistency` WF-1~6 ok；`1b7a6b9` |

- 最终 main 提交链：`7dc6ac9` → `eeaacd8` → `4862e60` → `747455f` → `f47ddaf` → `1ca7e5f`(PR #1) → `1b7a6b9`。
- 离线门禁复检（修复 `merge-readiness.py` 后）：**9/9 PASS**。

## 与预期的符合度与偏差（真实发现）

1. **符合预期**：全部硬门禁（双 frozen、CONS-02、规则索引、变更摘要、intake 哈希、Q-item 双证、merge-readiness、slug gate、manual 模式不自行 merge、ticket Verify→Done 顺序）在真实流程中均生效；破坏前置条件时门禁确实阻断（见 `tests/test_full_chain_e2e.py` 负向用例）。
2. **真实语义张力（设计阶段发现）**：共识 v1.1 权限矩阵「已认证但订单不存在 → 404」与「非本人不泄露订单是否存在」存在可推断性冲突；agent 按已发布共识执行并记为待产品新 Q-item，未擅自改共识。
3. **manual 模式瞬时状态误判**：PR 刚创建时 `mergeStateStatus=UNSTABLE`，agent 一度提示「CI 可能未稳定」；随后 CI 2 checks SUCCESS、状态转 CLEAN。已沉淀为 `L-0002`，建议以 checks 终态为准。
4. **PDF 转换保真度**：文本层 PDF 的 R1~R7 / ACC-1~7 / U-1 完整保真，但 pdfplumber 输出将中文全角标点归一为半角（`:` `,` `;`），并插入 `## 第 N 页` 分页标记；accepted 基线需人工/agent 去除分页伪影。版式（粗体/分页）不保留，不影响语义。
5. **workflow-setup 与 ticket_ai 载体口径不一致（PDF 仓库实测）**：`workflow-setup` 生成的 `docs/spec/团队配置.md` 写 `local-git/local-markdown`，而 `ticket_ai.py apply` 只接受 `local-file` 载体，导致首次调用失败；agent 将载体声明调整为 `local-file/docs/spec` 后成功。建议 setup 与 ticket_ai 统一口径。
6. **弱模型非确定性**：PDF 仓库 P1 生成的 v1.0 规则索引/变更摘要一度混入与 PRD 不符的 SKU/订单模型内容，P2 扫描阶段发现并纠正；说明 Gate A 的跨产物一致性检查有价值，但单阶段产物仍需复核。
7. **工具链环境差异**：本机 WorkBuddy 沙箱注入 `PYTHONPATH=.../sandbox-center-runtime-kit/shim`，其 `shutil.copytree` 代理对符号链接目录（如 `core/skills/phper666-teamflow-story-to-contract/adapters`）报 `OSError: [Errno 5]`，导致 `tests/test_docs_consistency.py` 6 个用例报错；清空 `PYTHONPATH` 或 `python3 -S` 后全量 223 tests OK（6 skipped）。这是宿主沙箱注入问题，非仓库缺陷。
8. **发现并修复的真实门禁缺陷（PDF 链路收尾复检暴露）**：
   - `scripts/merge-readiness.py` 的 `readiness_conclusion()` 用「首次出现『交付就绪核验』后 1200 字符」扫描失败关键词；合并后 QA 回写在下一个 `### 上线验收（合并后）` 小节写入 `FAIL=0，BLOCKED=0`，导致误判为 `fail`，已合并需求在最终态反而无法通过就绪门禁复检。
   - 同脚本 `check_qa()` 只认「已冻结/定稿」标记；QA 执行后状态改为「已执行」即失败。
   - 已修复：按小节边界限定结论解析、忽略 `FAIL=0/BLOCKED=0` 统计、QA 状态接受「已执行」（契约冻结仍由 `check_contract` 单独把关）；同步在 `delivery-verification-sop.md` 明确「写回时保留定稿/契约冻结标记、追加而非覆盖交付就绪核验结论」。新增回归测试 `tests/test_merge_readiness.py::test_post_merge_qa_writeback_keeps_readiness_pass` 与 `test_readiness_verdict_fail_in_own_section_still_blocks`。修复后两个真实仓库离线门禁均 **9/9 PASS**。
9. **发现的文档坏引用与载体口径不一致**：`workflow-setup/SKILL.md` 多处引用不存在的 `adapters/setup.md`，且未明确本地文件载体枚举，导致模型自造 `local-git/local-markdown` 并与 `ticket_ai.py` 不兼容。已统一改为 `phper666-teamflow-consensus-scan/references/载体适配.md`，并显式写明 `platform: local-file` + `idType: local-file`；新增 `tests/test_process_docs.py` 断言。
10. **分支名与文档 slug 不一致的门禁漏检**：`feature/p1-s1` 分支对应文档 slug `p1`，`merge-readiness.py --slug p1-s1` 会漏检，必须用 `--slug p1`；建议分支名严格使用 `feature/<需求标识>`。

## 补齐的测试（针对最新提交缺口）

- `tests/test_full_chain_e2e.py`（6 个用例）：基于真实 E2E 全流程产物快照 `fixtures/order-m1/`（36 文件、248 KB），把 13 道确定性门禁串成完整回归链，并验证 Design 未 frozen / 缺交付就绪结论 / intake 哈希漂移 / 规则索引漂移时门禁确实阻断，以及真实 PDF PRD → staging → accepted 基线 → `validate-intake` 链路。
- `evals/full-chain-e2e/run_e2e.py` + `prompts/*.md`：可复用的真实 agent 分阶段驱动与离线门禁复检工具。
- `tests/test_merge_readiness.py`（+2 个回归用例）、`tests/test_process_docs.py`（+1 个文档契约用例）。
