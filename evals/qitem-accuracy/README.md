# Q-item 扫描准确率 Gold Eval

## 目的

量化「共识 → Q-item」扫描准确率，而不是只看模板措辞：
- recall（金标问题有没有扫出来）
- precision / F1（有没有多扫无关项）
- impact / priority / answer_role 准确率
- 重复发现、编造规则编号

## 目录

- `fixtures/orders/`：订单共识 v1.0 + `gold.json`（5 条金标）
- `fixtures/coupons/`：优惠券共识 v1.0 + `gold.json`（5 条金标）
- `run_eval.py`：隔离调用 `opencode run --standalone --archived --format json`；before/after 通过 `git show <ref>:<path>` 取对应版本 SKILL + q-item 模板，内联进 prompt
- `results/`：`raw_runs.json`（原始回答 + 评分）、`summary.json`（汇总）

## 用法

```bash
python3 run_eval.py \
  --arms before=29cb693,after=f4a731b \
  --fixtures orders,coupons --runs 2 --jobs 4 \
  --model opencode-go/deepseek-v4.1-flash \
  --out results

# 只重新评分已有 raw_runs（不重跑模型）
python3 run_eval.py --arms before=29cb693,after=f4a731b \
  --fixtures orders,coupons \
  --rescore results/raw_runs.json --out results
```

匹配规则：`gold.json` 的 `match_any` 关键词组；title 命中权重 3、正文命中权重 1；做最大权重二分匹配，避免一个 pred 抢多个 gold（修正过首版 greedy 误配）。

## 当前结果（2026-12-16，8 次真实调用：2 arm × 2 fixture × 2 run）

| 指标 | before (29cb693) | after (f4a731b) | 变化 |
|:--|--:|--:|--:|
| JSON 合法率 | 1.000 | 1.000 | 0 |
| Recall | 1.000 | 1.000 | 0 |
| Precision | 0.647 | 0.702 | +0.055 |
| F1 | 0.775 | 0.803 | +0.028 |
| Impact 准确率 | 0.900 | 0.800 | −0.100 |
| Priority 准确率 | 0.900 | 0.850 | −0.050 |
| Answer role 准确率 | 0.750 | 0.650 | −0.100 |
| 平均重复 | 0.50 | 1.75 | +1.25 |
| 平均额外发现 | 2.75 | 1.25 | −1.50 |
| 编造规则 pred 数 | 0 | 0 | 0 |

**结论：** after 仅在 precision/F1 上有小幅提升（约 +0.055 / +0.028），但 recall 持平、定级与 role 准确率下降、重复上升；样本小（每臂 4 次）且波动大（如 after/coupons 的 precision 为 1.0 与 0.417）。**不能证明“大幅收益”**；当前轻量版不应按“准确率提升”合入。

## 局限

- 每臂 n=4（2 fixture × 2 run）；单模型；fixture 仅 2 份、每份 5 条金标
- gold 关键词匹配 + 规则判断；非人工盲评
- skill 文本内联而非平台 skill 自动发现；但前后臂使用完全相同的 harness
- 要证明显著提升需扩大 fixture/gold、多模型、多 run，并做人工盲评与置信区间
