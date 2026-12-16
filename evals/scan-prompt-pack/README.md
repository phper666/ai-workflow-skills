# consensus-scan Prompt Pack 评测索引（V1）

| 路径 | 内容 |
|:--|:--|
| `phper666-teamflow-consensus-scan/references/prompts/` | v1 prompt pack（`wrapper.md` + `role-be/fe/qa.md` + `merge.md` + `adjudicate.md` + `README.md`） |
| `scripts/validate-scan-prompt-pack.py` | v1 静态/报告校验（prompt 条款、fixture、SKILL 接入） |
| `scripts/summarize-scan-reports.py` | 真实案例报告汇总（旧版 vs v1） |
| `consensus-fixture.md` / `expected.json` | 合成 fixture 冒烟：6 个种子缺陷（D1–D6） |
| `real-case/` | 真实案例：`dsh-hull-desktop` 备份共识 v1.0（旧版 vs v1 数据报告；`reports-opt/` 为上下文优化后 3 轮复测，`reports-r7/` 为 R7 互斥检查点 3 轮复测） |

## 常用命令

```bash
python3 scripts/validate-scan-prompt-pack.py
python3 scripts/summarize-scan-reports.py --dir <reports-dir> --expected evals/scan-prompt-pack/real-case/expected.json
```

> V2 实验（prompt v2 / benchmark / A–F runner / 原始运行）已移到仓库外归档，不在当前仓库内。
