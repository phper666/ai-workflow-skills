# Lessons Retrieval Eval 结果（2026-12-18，共享库 + 第 3 轮复测）

## 环境

- Fixture：项目 27 条 lessons（6 模块，含 `code-pitfall` / `archived` / `promoted_to` / `anchors`）+ 团队共享 4 条（`SL-0001..SL-0004`）
- 查询：4 轮 × 8 + 共享轮 4 条 = **36 条**（34 条有金标 + 2 条无命中）；`acceptable` 邻近日标；共享轮 `shared-library` 4 条 expected 为 `SL-0001..SL-0004`
- 模型：`opencode-go/deepseek-v4.1-flash`（真实 `opencode run --standalone --archived --format json`）
- 运行：5 轮 × 3 次 = **15 次真实调用**；JSON 合法率 **15/15 = 1.000**，parse error = 0
- 候选：确定性 `find --limit 10` 的 top-8 交给 LLM 精排

复现命令：

```bash
python3 evals/lessons-retrieval/run_eval.py --mode all --runs 3 --jobs 5 --timeout 300
```

## 1. 确定性召回（lessons_tool.py find）

| 轮次 | queries | top1 accuracy | Recall@3 | MRR | Precision@3* | 空 query FP |
|:--|--:|--:|--:|--:|--:|--:|
| business-paraphrase | 8 | 1.000 | 1.000 | 1.000 | 0.375 | — |
| code-symptom | 8 | 1.000 | 1.000 | 1.000 | 0.417 | — |
| cross-ambiguous-no-match | 6 + 2 空 | 1.000 | 1.000 | 1.000 | 0.333 | 0.000 |
| hard-mixed-english | 8 | 1.000 | 1.000 | 1.000 | 0.417 | — |
| shared-library | 4 | 1.000 | 1.000 | 1.000 | 0.333 | — |
| **overall** | **34 + 2 空** | **1.000** | **1.000** | **1.000** | **0.382** | **0.000** |

\* Precision@3 分母为返回的 top3 条数；大多数 query 只有 1 条直接金标（上限 0.33），所以 P@3 低是金标粒度导致的；Top-1 / Recall@3 更能反映召回阶段。

## 2. 真实 LLM 精排（12 次真实调用）

指标定义：
- `precision`（lenient）：命中 `expected ∪ acceptable` / 选中
- `strict_precision`：仅命中 `expected` / 选中
- `recall`：命中 `expected` / 该 query 全部 `expected`

| 轮次 | runs | Precision | Strict Precision | Recall | F1 | 空 query 准确率 |
|:--|--:|--:|--:|--:|--:|--:|
| business-paraphrase | 3 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| code-symptom | 3 | 0.986 | 0.931 | 1.000 | 0.992 | — |
| cross-ambiguous-no-match | 3 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| hard-mixed-english | 3 | 0.979 | 0.930 | 0.979 | 0.972 | — |
| shared-library | 3 | 1.000 | 1.000 | 1.000 | 1.000 | — |
| **overall** | **15** | **0.993** | **0.972** | **0.996** | **0.993** | **1.000** |

### 误差明细（真实出现，本轮 15 次调用）

- `code-symptom / c2 / run2`：「overlay 原子替换跨盘 EXDEV」多选 `L-0012`（acceptable 邻近日标）和 `L-0015`（rollback，非直接）→ lenient precision 0.667 / strict 0.333。
- `hard / h4 / run2`：「payment webhook 重复回调 幂等」多选 `L-0010`（webhook 乱序）→ precision 0.5。
- `hard / h8 / run3`：「money float 精度 金额」漏跨模块金标 `L-0003` → recall 0.5。
- 共享轮 `shared-library`：3 次 × 4 条 = 12/12 全中且无多选（`SL-0001..SL-0004` 全对）。
- 空 query（`x7/x8`）6 次判定全部返回 `[]`，无误报。
- 结果非确定性存在：同一轮不同 run 的误差不同（c2 only run2、h4 only run2、h8 only run3）。

## 3. 局限

- 合成 fixture（27 lessons / 32 queries），不是真实项目知识库；不代表真实项目上的准确率；
- strict/lenient 两套金标判定，`acceptable` 由人工补充，仍有主观性；
- 单模型、单 prompt；LLM 只做候选精排，不是完整 agent 工具调用表现；
- 检索质量依赖受控 tags/keywords/aliases 与 frontmatter 质量；新词/未登记同义词仍需靠 miss 回填；
- 未测长文档/大量 lessons（>100）时的召回衰减；建议后续用真实项目 lessons 扩充、加人工盲评与置信区间；
- `refs --archive` 的 last reference 按引用文件 mtime / 文件名出生日期估算（非 git 提交历史），跨机器同步后 mtime 可能漂移，真实项目建议以 `--as-of` 复核。
