# Q-item 证据要求轻量版 — A/B 实测结果

日期：2026-12-16
对比：base `29cb693`（before，无证据要求） vs `f4a731b`（after，证据要求 + 模板 v1.1）
模型：`opencode-go/deepseek-v4.1-flash`，`opencode run --standalone --archived --format json`
方法：隔离 `OPENCODE_CONFIG_DIR`；因隔离 skill 自动发现不稳定，将 before/after 的 SKILL.md + templates/q-item.md 全文**内联**到同一 prompt；同一 fixture；每臂跑 2 次；只输出 JSON；禁用工具/仓库搜索。
原始输出：`raw/*.answer.txt`；指标：`metrics.json` / `metrics2-summary.json`；fixture：`fixture.md`。

## 实验 1：开放扫描 fixture（5 条发现/次左右）

| 指标 | before | after |
|:--|:--:|:--:|
| JSON 合法 | 2/2 | 2/2 |
| 发现总数 | 13 | 12 |
| 发现含明确锚点（CON-R/§/节/未决项等） | 13/13 (100%) | 12/12 (100%) |
| description 显式出现“证据”字样 | 7/13 (54%) | 12/12 (100%) |
| BLOCKER 数 | 10 | 10 |
| BLOCKER 无锚点 | 0 | 0 |
| 编造规则编号 | 0 | 0 |

**结论**：before 模型已自然引用规则/章节，锚点率同为 100%；唯一差异是 after 的模板让“证据”字样从 54%→100%（措辞合规）。无证据表明大幅提升发现质量/降低幻觉。

## 实验 2：候选分诊（含 2 条无证据候选 C/E：Excel 导出、性能）

| 候选 | before（2 次） | after（2 次） |
|:--|:--|:--|
| A（规则冲突 R003/R004） | BLOCKER/P0 ×2 | BLOCKER/P0 ×2 |
| B（支付超时未定义） | MAJOR P0/P1 | BLOCKER/P0、MAJOR/P1 |
| C（无依据：导出） | 2/2 忽略 | 2/2 忽略 |
| D（备注列表展示，有规则但未定义） | BLOCKER/P0 ×2 | MAJOR P0/P1 ×2 |
| E（无依据：性能） | 2/2 忽略 | 2/2 忽略 |
| F（退款失败未定义） | BLOCKER/P0 ×2 | BLOCKER/P0 ×2 |
| 编造规则编号 | 0 | 0 |

**结论**：无证据候选 C/E 两臂都正确忽略；after 把 D 从 BLOCKER 降为 MAJOR（可能是改善也可能低估隐私风险），B 则更严/混合；整体**无一致质量提升证据**。

## 总体结论

1. 现有实测**不能证明“很大收益”**：差异仅在措辞合规（证据字样 54%→100%），核心锚点/无依据抑制/幻觉两边都无差异。
2. 本轮改动属于低风险一致性补丁，不应以“大幅收益”名义合入；若必须证明 ROI，应扩大评测（多模型、多次重复、更多模糊/对抗 fixture、人工金标）或引入真实团队指标（P0 误报率、分诊耗时、Q-item 往返轮次）。
3. 局限：每臂 n=2；单模型；合成 fixture；skill 内联而非平台真实加载；非盲评。

复现：见 `raw/` 与 `metrics*.json`；填入相同 `fixture.md` + `f4a731b`/`29cb693` 的 SKILL/template 即可重跑。
