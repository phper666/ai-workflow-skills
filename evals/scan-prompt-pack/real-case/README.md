# Real-Case 验证：dsh-hull-desktop 备份共识 v1.0

## 为什么是真实案例

`dsh-hull-desktop` 是一个真实的 Electron 桌面壳项目，已接入本工作流。其备份需求共识有完整历史：

- **v1.0 基线**：`9b92c6e`（2026-09-17，205 行，`docs/spec/共识-Hull桌面壳-备份.md`）
- **v1.1 扫描闭环**：`92e6334`（真实三角色扫描 24 条 Q-items：Q-077~Q-100；新增合并模式为用户决策）
- **v1.2 核验修正**：`8bd3804`（实现核验发现白名单漏 `skills/disabled/` 实体目录）
- 下游真实产物：`docs/api/feishu-backup-api-contract.md`（已冻结）、`docs/design/B-备份-backup-design.md`、`docs/records/B-备份-backup-record.md`

本目录用 **v1.0 真实基线**做输入（不用后续版本/契约/设计，避免泄漏答案），对照 `expected.json` 中的真实闭环项评判。

## 提取输入

```bash
git -C /Users/liyuzhao/AI/dsh-hull-desktop show \
  9b92c6e:docs/spec/共识-Hull桌面壳-备份.md > "$TMPDIR/scan-real/consensus-v1.0.md"
```

项目内无 `docs/spec/扫描规则.md`，因此规则输入只有共享规则库 `phper666-teamflow-consensus-scan/references/扫描规则库.md`。

## 测试矩阵

| 组 | 输入 | 方式 |
|:--|:--|:--|
| 新 prompt pack | `consensus-v1.0.md` + wrapper + role-{be,fe,qa} + 共享规则库 | 三个独立 session（deep），再 merge + adjudicate |
| 旧 baseline | `consensus-v1.0.md` + `git show HEAD:phper666-teamflow-consensus-scan/SKILL.md` + 共享规则库 | 单 session 旧版默认（一人三角色） |
| 真实对照 | `expected.json` | 关键词/语义映射到真实 Q-077~Q-100 关键闭环 + v1.2 修复 |

模型统一：`opencode-go/deepseek-v4.1-flash`（`opencode run --standalone --archived`，独立 session，不调用工具）。

## 输出与校验

- 原始报告：`reports/`（V1 首轮，2026-12-15）；`reports-opt/runs/run-{1,2,3}/`（上下文优化后 3 轮复测，2026-12-16）；`reports-r7/runs/run-{1,2,3}/`（R7 互斥检查点 3 轮复测，2026-12-17）
- 校验：

```bash
python3 scripts/validate-scan-prompt-pack.py \
  --report evals/scan-prompt-pack/real-case/reports/be-report.md \
  --merge-report evals/scan-prompt-pack/real-case/reports/merge-report.md \
  --adjudicate-report evals/scan-prompt-pack/real-case/reports/adjudicate-report.md
# 或对复测轮次：把 reports/ 换成 reports-opt/runs/run-1/
```

- 数据报告：`evals/scan-prompt-pack/real-case/REPORT.md`（§3 首轮、§6 上下文优化、§7 R7 复测）；汇总在 `reports/summary.md`、`reports-opt/runs/aggregate.json`、`reports-r7/runs/aggregate.json`

## 注意

- `expected.json` 中 R1~R9 是真实闭环/修复；R10（merge）是用户决策扩范围，不计为缺陷命中。
- v1.0 本身是“可发布”基线，不是故意留洞的合成 fixture；扫描结果不一定命中全部预期，重点看是否找到真实高价值项、证据与误报。
