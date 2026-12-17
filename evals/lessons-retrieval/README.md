# Lessons Retrieval Eval（检索准确率）

验证 `phper666-teamflow-lesson-deposit` 的经验检索链路：

1. **确定性召回**：`scripts/lessons_tool.py find`（module + 受控 tags/keywords + 代码锚点，archived 默认排除）
2. **LLM 精排**：真实 `opencode run --standalone --archived --model ...` 对 top-8 候选做相关性筛选（5 轮 query × 3 次重复 = 15 次真实调用；`find` 默认合并项目 `docs/lessons/` + 共享库 `references/shared-lessons/`）

## 目录

| 路径 | 说明 |
|:--|:--|
| `fixtures/project/docs/lessons/` | 27 条项目 fixture lessons（order/payment/updater/auth/ui/platform；含 code-pitfall、archived、promoted_to、anchors）；检索同时挂载共享库 4 条 `SL-0001..SL-0004` |
| `golden_queries.json` | 4 轮 × 8 + 共享轮 4 = 36 条 query（业务口语 / 代码症状 / 跨模块与无命中 / 短 query 中英混排 / 共享库 `SL-xxxx`）；`expected` 为直接金标、`acceptable` 为可接受邻近日标、空 `expected` 表示应无命中 |
| `run_eval.py` | 评测 runner（只依赖 Python 3 标准库 + 本机 `opencode` CLI） |
| `results/` | `deterministic_raw.json` / `deterministic_summary.json` / `llm_raw_runs.json` / `llm_summary.json` |
| `RESULTS.md` | 本次实测结果、失败样例与局限 |
| `REAL-PROJECT-MIGRATION.md` | 真实项目 `dsh-hull-desktop` 44 条旧格式 lessons 的迁移验证（临时副本） |

## 用法

```bash
# 只跑确定性召回（秒级）
python3 evals/lessons-retrieval/run_eval.py --mode deterministic

# 真实 LLM 精排（4 轮 × 3 次；需 opencode CLI / 模型可用）
python3 evals/lessons-retrieval/run_eval.py --mode all --runs 3 --jobs 5 --timeout 300
```

可选参数：`--model opencode-go/deepseek-v4.1-flash`、`--candidates 8`、`--out results`。

## 前置校验

```bash
python3 phper666-teamflow-lesson-deposit/scripts/lessons_tool.py lint \
  --repo evals/lessons-retrieval/fixtures/project
python3 phper666-teamflow-lesson-deposit/scripts/lessons_tool.py index \
  --repo evals/lessons-retrieval/fixtures/project --check
```

## 指标含义

- 确定性：`top1_accuracy`、`precision@3`、`recall@3`、`MRR`、空 query 的 `no_match_fp_rate`；`precision@3 = 命中金标数 / 返回 top3 条数`，单金标 query 上限 0.33，应结合 top1/recall 看。
- LLM 精排：每轮把确定性 top-8 候选给真实模型，要求只从候选中选 0–3 条或空；`precision = 命中(expected∪acceptable) / 选中`，`strict_precision = 命中 expected / 选中`，`recall = 命中 expected / 该 query 全部 expected`，空 query 看 `no_match_accuracy`。
- **局限**：合成 fixture 仅 27 条/32 query、单模型、strict gold（相关但未标金标算 FP）、LLM 只做精排未走完整 agent 工具调用；不能外推为真实项目经验库准确率，需后续用真实项目 lessons 扩充评测集。
