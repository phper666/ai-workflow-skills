# Lessons Retrieval Eval 结果（2026-12-17，第 2 轮复测）

## 环境

- Fixture：27 条 lessons（6 模块，含 `code-pitfall` / `archived` / `promoted_to` / `anchors`）
- 查询：4 轮 × 8 = **32 条**（30 条有金标 + 2 条无命中）；新增 `acceptable` 邻近日标（如 updater 同文件相邻经验 `L-0013`）
- 模型：`opencode-go/deepseek-v4.1-flash`（真实 `opencode run --standalone --archived --format json`）
- 运行：4 轮 × 3 次 = **12 次真实调用**；JSON 合法率 **12/12 = 1.000**，parse error = 0
- 候选：确定性 `find --limit 10` 的 top-8 交给 LLM 精排

复现命令：

```bash
python3 evals/lessons-retrieval/run_eval.py --mode all --runs 3 --jobs 4 --timeout 300
```

## 1. 确定性召回（lessons_tool.py find）

| 轮次 | queries | top1 accuracy | Recall@3 | MRR | Precision@3* | 空 query FP |
|:--|--:|--:|--:|--:|--:|--:|
| business-paraphrase | 8 | 1.000 | 1.000 | 1.000 | 0.375 | — |
| code-symptom | 8 | 1.000 | 1.000 | 1.000 | 0.417 | — |
| cross-ambiguous-no-match | 6 + 2 空 | 1.000 | 1.000 | 1.000 | 0.361 | 0.000 |
| hard-mixed-english | 8 | 1.000 | 1.000 | 1.000 | 0.437 | — |
| **overall** | **30 + 2 空** | **1.000** | **1.000** | **1.000** | **0.400** | **0.000** |

\* Precision@3 分母为返回的 top3 条数；大多数 query 只有 1 条直接金标（上限 0.33），所以 P@3 低是金标粒度导致的；Top-1 / Recall@3 更能反映召回阶段。

## 2. 真实 LLM 精排（12 次真实调用）

指标定义：
- `precision`（lenient）：命中 `expected ∪ acceptable` / 选中
- `strict_precision`：仅命中 `expected` / 选中
- `recall`：命中 `expected` / 该 query 全部 `expected`

| 轮次 | runs | Precision | Strict Precision | Recall | F1 | 空 query 准确率 |
|:--|--:|--:|--:|--:|--:|--:|
| business-paraphrase | 3 | 0.979 | 0.979 | 1.000 | 0.986 | — |
| code-symptom | 3 | 1.000 | 1.000 | 0.979 | 0.986 | — |
| cross-ambiguous-no-match | 3 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| hard-mixed-english | 3 | 0.979 | 0.875 | 0.979 | 0.972 | — |
| **overall** | **12** | **0.990** | **0.964** | **0.990** | **0.986** | **1.000** |

### 误差明细（真实出现）

- `business / b1 / run3`：query「订单并发扣库存怎么防止重复扣减」多选 `L-0006`（库存回补幂等）——相关但非直接，precision 0.5。
- `code / c7 / run1`：query「支付接口返回金额 float 精度丢失」漏了跨模块金标 `L-0003`（订单金额整数分）→ recall 0.5。
- `hard / h4 / run1`：query「payment webhook 重复回调 幂等」多选 `L-0010`（webhook 乱序）——相关但非直接，precision 0.5。
- `hard / h8 / run2`：query「money float 精度 金额」漏了跨模块金标 `L-0003` → recall 0.5。
- 邻近日标（`acceptable`）：`c1/c2/h1/h2` 中模型额外选 `L-0013`/`L-0012`（updater 同文件 rename/原子替换经验）按 lenient precision 计为相关，不再算 FP；strict precision 仍计 FP（所以 hard 轮 strict 0.875）。
- 空 query（`x7/x8`）6 次判定全部返回 `[]`，无误报。
- 结果非确定性：同一轮不同 run 的误差不同（b1/h4 只出现 1/3 次）；没有 12 次完全一致的输出。

## 3. 局限

- 合成 fixture（27 lessons / 32 queries），不是真实项目知识库；不代表真实项目上的准确率；
- strict/lenient 两套金标判定，`acceptable` 由人工补充，仍有主观性；
- 单模型、单 prompt；LLM 只做候选精排，不是完整 agent 工具调用表现；
- 检索质量依赖受控 tags/keywords/aliases 与 frontmatter 质量；新词/未登记同义词仍需靠 miss 回填；
- 未测长文档/大量 lessons（>100）时的召回衰减；建议后续用真实项目 lessons 扩充、加人工盲评与置信区间；
- `refs --archive` 的 last reference 按引用文件 mtime / 文件名出生日期估算（非 git 提交历史），跨机器同步后 mtime 可能漂移，真实项目建议以 `--as-of` 复核。
