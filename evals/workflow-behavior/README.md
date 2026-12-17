# 行为 Eval（真实 agent 执行）

验证 skill 的**执行行为与产出**，而不仅是触发（触发用例在 `evals/evals.json`）。
用真实 `opencode run` fresh session（当前项目目录、读取本仓库最新 `SKILL.md`）执行场景，再用断言检查产出文件。

## 目录

| 路径 | 说明 |
|:--|:--|
| `scenarios.json` | 场景定义：fixture / git 基线 / prompt / assertions / last_result |
| `fixtures/<id>/` | 初始项目文件（复制到临时目录，git init + baseline commit） |
| `run_eval.py` | 真实运行 runner + 断言检查（只依赖 Python 3 标准库） |
| `results/<id>/` | 最近一次真实产出的工作区快照（不含 `.git`），可 `--check-existing` 复检 |
| `RESULTS.md` | 实测结果、证据与局限 |

## 场景

| id | skill | 验证点 |
|:--|:--|:--|
| `implement-no-tools-001` | `phper666-teamflow-implement-discipline` | 无 `tools.json`、无 `docs/quality`、`lessons` 为空：不阻断实现；记录 `not_configured/not_run` 与“未验证风险”；不把未配置工具记为 pass；完成代码与 `node:test` 测试 |
| `qa-contract-review-001` | `phper666-teamflow-story-to-contract`（QA 复核模式） | 生成 `docs/qa/<id>-test-cases.md`（关联需求标识/共识版本/规则/验收/契约场景 + 覆盖矩阵 + 缺口）与 `docs/records/<id>-contract-review.md`（必须有明确结论）；不得擅自冻结契约 |
| `lessons-retrieval-001` | `implement-discipline` + `lesson-deposit` | 真实 agent 执行 `lessons_tool.py find`（模块+标签/keywords）→ 记录命中 L-0001 等、排除 archived L-0025、写出 promoted_to 目标与 `参考 lessons`/`lessons_checked` |

## 用法

在仓库根执行：

```bash
# 跑全部场景（真实 agent，耗时数分钟/场景）
python3 evals/workflow-behavior/run_eval.py --scenario all

# 跑单个场景（可指定超时秒数，默认 1200）
python3 evals/workflow-behavior/run_eval.py --scenario implement-no-tools-001 --timeout 600

# 不跑 agent，只对已有工作目录复检断言（例如 results/ 快照）
python3 evals/workflow-behavior/run_eval.py --check-existing implement-no-tools-001 \
  evals/workflow-behavior/results/implement-no-tools-001
python3 evals/workflow-behavior/run_eval.py --check-existing qa-contract-review-001 \
  evals/workflow-behavior/results/qa-contract-review-001
```

- 需要本机有 `opencode` CLI（可用 `--opencode <path>` 或 `OPENCODE_BIN` 指定）。
- 每次运行会创建临时工作区（默认系统临时目录），保留产物与日志便于检查；`--workdir` 可指定空目录，`--json` 输出 JSON 汇总。
- prompt 中的 `{skill_root}` 会替换为本仓库根路径，确保读的是当前分支的 skill 而不是已安装的旧 symlink 版本（prompt 内也显式要求忽略旧版本）。
- 真实模型输出非确定性；断言只检查关键行为/字段，不比对字面文本。断言失败时以工作区实际文件为准判断是 agent 偏差还是断言过严。

## 结果

见 [RESULTS.md](RESULTS.md)。
