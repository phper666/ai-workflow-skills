# Lessons Retrieval Eval 结果（2026-12-17）

## 环境

- Fixture：27 条 lessons（6 模块，含 `code-pitfall` / `archived` / `promoted_to` / `anchors`）
- 查询：4 轮 × 8 = **32 条**（30 条有金标 + 2 条无命中）
- 模型：`opencode-go/deepseek-v4.1-flash`（真实 `opencode run --standalone --archived --format json`）
- 运行：4 轮 × 3 次 = **12 次真实调用**，`--jobs 4`；JSON 合法率 **12/12 = 1.000**，parse error = 0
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

\* Precision@3 分母为返回的 top3 条数；大多数 query 只有 1 条直接金标（上限 0.33），所以 P@3 低是金标粒度导致的；Top-1 与 Recall@3 更能反映召回阶段表现。

## 2. 真实 LLM 精排（12 次真实调用）

| 轮次 | runs | Precision | Recall | F1 | 空 query 准确率 |
|:--|--:|--:|--:|--:|--:|
| business-paraphrase | 3 | 1.000 | 1.000 | 1.000 | — |
| code-symptom | 3 | 1.000 | 0.938 | 0.958 | — |
| cross-ambiguous-no-match | 3 | 0.972 | 1.000 | 0.982 | 1.000 |
| hard-mixed-english | 3 | 0.937 | 1.000 | 0.961 | — |
| **overall** | **12** | **0.977** | **0.985** | **0.975** | **1.000** |

### 误差明细（全部来自严格金标边界）

- `code-symptom / c7`（3/3 次）：query「支付接口返回金额 float 精度丢失」期望 `[L-0009(支付), L-0003(订单)]`，模型只选了 `L-0009`——跨模块类金标被保守忽略，recall=0.5/run。
- `cross-ambiguous / x1`（1/3 次）：query「Webhook 乱序旧事件覆盖新状态」多选了 `L-0007`（支付回调验签/幂等）——相关但非直接，precision 扣分。
- `hard / h2`（3/3 次）：query「覆盖安装升级失败后如何回滚恢复」期望 `[L-0015, L-0012]`，模型额外选了 `L-0013`（overlay 同盘 rename）——同文件相关经验，strict gold 记为 FP。
- `hard / h1`（1/3 次）：query「EBUSY win rename」额外选了 `L-0013`——同上，同属 `src/main/updater.ts` rename 主题。

> 结论：确定性召回把金标放进 top-8/10 的召回率 100%；LLM 精排总体 precision 0.977 / recall 0.985（12 次真实调用），主要误差是“相关但未列入 strict gold 的邻近 lesson”和“跨模块次要金标”。非确定性主要体现在边界 query（h1/x1 各 1/3 次多选）。

## 3. 局限

- 合成 fixture（27 lessons / 32 queries），不是真实项目知识库；不代表真实项目上的准确率；
- strict gold 未定义 `acceptable` 邻近日标，导致相关邻条被算 FP；
- 单模型、单 prompt；LLM 只做候选精排，不是完整 agent 工具调用表现；
- 检索质量依赖受控 tags/keywords/aliases 与 frontmatter 质量；新词/未登记同义词仍需靠 miss 回填；
- 未测长文档/大量 lessons（>100）时的召回衰减；建议后续用真实项目 lessons 扩充、加人工盲评与置信区间。
