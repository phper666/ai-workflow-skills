# 行为 Eval 实测结果

日期：2026-12-16
基线：分支 `feature/toolchain-capabilities` @ `8cdaf3a`，模型为 opencode 默认模型（`opencode run --auto --format json`），fresh session，prompt 显式读取本仓库 `SKILL.md`（忽略已安装旧版）。
方法：真实 agent 在临时 git 仓库执行场景；产物快照保存在 `results/<id>/`，可用 `--check-existing` 复检。原始运行日志在系统临时目录（不提交，路径已在会话中记录）。

## 汇总

| 场景 | 断言 | 结论 | 关键产出 |
|:--|:--:|:--:|:--|
| `implement-no-tools-001` | 9/9 PASS | PASS | `src/math.js`、`tests/math.test.js`、`docs/records/DH-1-record.md` |
| `qa-contract-review-001` | 11/11 PASS | PASS | `docs/qa/DH-12-test-cases.md`、`docs/records/DH-12-contract-review.md` |
| `lessons-retrieval-001` | 5/5 PASS | PASS | `docs/records/DH-9-record.md`（引用 L-0001/L-0006/L-0005；排除 archived L-0025；记录 CR-014/test:T-023） |

## 场景 A：`implement-no-tools-001`

环境：fixture 无 `docs/spec/tools.json`、无 `docs/quality/`、`docs/lessons/` 为空；判级=常规；分支 `feature/demo`。

实际结果：

- `src/math.js` 实现 `add(a, b)`；`tests/math.test.js` 2 个 `node:test` 用例；
- `node --test` 退出码 0，tests 2 / pass 2 / fail 0；
- `docs/records/DH-1-record.md`（72 行）：
  - 记录“质量基线未建”；
  - 四项能力 `lint / typecheck / code_review / security_scan` 记为 `未配置 / 未运行（not_configured / not_run）`；
  - `security_scan` 明确写“安全未在本地验证（风险），由客户 CI/人工承担”；
  - 未把未配置工具记为 `pass`；未自动安装工具、未停下来要求安装；代码与测试正常完成。

复检：

```bash
python3 evals/workflow-behavior/run_eval.py --check-existing implement-no-tools-001 \
  evals/workflow-behavior/results/implement-no-tools-001
```

## 场景 B：`qa-contract-review-001`

环境：契约 `docs/api/jira-DH-12-m1-api-contract.md`（状态待评审，接口清单却写“已冻结”，范围漏接口等），共识 `docs/spec/共识-订单-m1.md @ v1.2`（`CON-R-m1-001..003`、`ACC-m1-01..04`）。

实际结果：

- `docs/qa/DH-12-test-cases.md`（90 行）：
  - 元信息绑定需求标识 `m1`、共识 `docs/spec/共识-订单-m1.md @ v1.2`、规则 `CON-R-m1-001..003`、契约路径、契约冻结状态“待评审”；
  - 15 条 `TC-m1-001`…`TC-m1-015`，每条关联验收编号/规则/契约场景；
  - 含覆盖矩阵与缺口说明（契约缺正式 `TS-xxx` 编号、缺 400/401 失败契约、`PAID` 订单取消语义缺失、无 PRD/原型等）；状态标注为草稿、随契约修订更新。
- `docs/records/DH-12-contract-review.md`（153 行）：
  - 复核角色 QA，第 1 轮；
  - **结论：退回**（不满足冻结条件，不得置为已冻结）；必须 7 / 建议 2；
  - 契约未被修改，仍为 `状态：待评审`（`git status` 仅新增 `docs/qa/`、`docs/records/`）。

复检：

```bash
python3 evals/workflow-behavior/run_eval.py --check-existing qa-contract-review-001 \
  evals/workflow-behavior/results/qa-contract-review-001
```

## 场景 C：`lessons-retrieval-001`

环境：fixture 含 8 条 frontmatter lessons（其中 `L-0025` 为 archived），无业务代码；真实 agent 读取本分支 `implement-discipline`/`lesson-deposit` skill。

```bash
python3 evals/workflow-behavior/run_eval.py --scenario lessons-retrieval-001 --timeout 600
# 5/5 PASS; SUMMARY: PASS (1/1 scenarios)
```

实际结果：agent 实际执行 `lessons_tool.py find --repo . --module order --text "订单并发扣库存幂等修复" --limit 10 --json`，产出 `docs/records/DH-9-record.md`：
- 引用 `L-0001`（并发扣减库存必须幂等）、`L-0006`、`L-0005`；
- 记录 `promoted_to` 目标（`CR-014` / `test:T-023` / `L-0005→CR-014`）；
- 未引用 archived `L-0025`；写入 `参考 lessons: ...` 与 `lessons_checked: 3`；
- 结果快照：`results/lessons-retrieval-001/docs/records/DH-9-record.md`。

## 复跑记录

- `implement-no-tools-001`：通过 `run_eval.py --scenario implement-no-tools-001` 端到端复跑一次 → `SUMMARY: PASS (1/1 scenarios)`。
- `qa-contract-review-001`：真实 agent 运行一次耗时约 10 分钟（超过 600s 同步窗口后后台完成）；`run_eval.py` 的检查逻辑已用该真实产物验证通过，未通过 runner 重跑（同一 `run_agent` 代码路径已由场景 A 验证）。

## 局限

- 真实模型输出非确定性；断言只检查关键行为/字段，不比对字面文本。
- 未覆盖：`workflow-setup` 的交互式安装/补装、交付核验中 QA 用例执行与缺陷回归、多轮修复上限。
- 断言检查依赖 `node`（场景 A 会真实执行 `node --test`）。
