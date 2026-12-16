# 真实案例验证报告：dsh-hull-desktop 备份共识

> 日期：2026-12-15  
> 模型：`opencode-go/deepseek-v4.1-flash`（`opencode run --standalone --archived`，独立 session，不调用工具）  
> 输入：真实项目 `dsh-hull-desktop` 备份共识 **v1.0 基线**（commit `9b92c6e`，205 行）  
> 对照：旧版 consensus-scan prompt（`git show HEAD:.../SKILL.md`）  
> 原始输出：`evals/scan-prompt-pack/real-case/reports/`

---

## 0. 结论摘要

1. **新版 prompt pack 真实案例可用**：三视角 34 条候选（证据/测试场景/置信度 34/34），merge 后 22 条，adjudicate 降级 3 条、人工分诊 8 条，最终 22 条。
2. **真实闭环关键项（R1–R8，8 项）**：
   - 收紧关键词自动匹配：**新版 7/8**，旧版 5/8；
   - 人工语义复核：新版 **R1–R6 命中**，R8 部分命中，**R7（与更新通道互斥）漏检**；旧版命中 R1–R4、R6，漏 R5/R7/R8。
3. **R9（`skills/disabled` 实体）两者都未命中，属预期**：该项是真实项目在**实现核验期**才发现的 v1.2 修正，不是共识扫描可发现的共识缺口。
4. **增量价值不是“旧版完全不行”**：旧版同样能抓到大部分关键问题且有 28/28 证据式描述；新版的主要增量在**结构化字段、覆盖矩阵、规则库命中、独立 merge/adjudicate 与人工分诊清单**（按现行未定级默认 P0 口径，P0 占比 35.7% → 31.8%，降幅有限）。
5. **仍有漏检**：更新通道互斥（R7）与迁移预演（R8 仅部分）说明 prompt pack 还需一轮针对性强化。

---

## 1. 测试对象与真实 ground truth

### 输入

- 项目：`/Users/liyuzhao/AI/dsh-hull-desktop`（真实 Electron 桌面壳项目，已接入本工作流）
- 文档：`docs/spec/共识-Hull桌面壳-备份.md`
- 版本：**v1.0**（commit `9b92c6e`，2026-09-17，205 行，状态“已发布”；需求标识 `backup`）
- 当时真实状态：共识刚发布，尚未跑三角色扫描（原文 §9：「未跑：本次只落共识基线，三角色扫描随实现启动时补」）
- 规则输入：项目无 `docs/spec/扫描规则.md`；仅共享规则库 `phper666-teamflow-consensus-scan/references/扫描规则库.md`

### 真实后续（ground truth）

| 真实事件 | commit | 内容 |
|:--|:--|:--|
| v1.1 扫描闭环 | `92e6334` | 真实三角色扫描 **24 条 Q-items（Q-077~Q-100）全部闭环**；报告口径 BE 13 / FE 5 / QA 4；新增合并模式为用户决策 |
| v1.2 核验修正 | `8bd3804` | 实现核验发现：白名单 skills 项漏 `skills/disabled/` 实体目录（禁用记录换机后不可恢复） |
| 下游产物 | — | `docs/api/feishu-backup-api-contract.md`（已冻结）、`docs/design/B-备份-backup-design.md`、`docs/records/B-备份-backup-record.md` |

真实关键闭环（来自后续共识 v1.1 §9 + 变更摘要-Hull.md）：

| ID | 真实结论 | 来源 |
|:--|:--|:--|
| R1 | 替换单位改「白名单项集逐项」，非整目录（dsh/dsh-previous/node/corepack/Partitions/Singleton* 不动） | Q-077 |
| R2 | 运行期只校验 + 写 `<userData>/.restore/pending.json`；启动早期执行 | Q-078/079 |
| R3 | 白名单 9→7（排除 Partitions/shell 视图记忆、workflows/runs.json 运行记录） | Q-089 |
| R4 | notesDir 重定位改「启动后数据卡提示重选」（恢复期不弹窗） | Q-095 |
| R5 | 恢复结果跨启动可见（`.restore/result.json`） | Q-094 |
| R6 | skills 路径跨机失效 → 标注「路径不存在」+ 按钮禁用，不自动清洗 | Q-084 |
| R7 | 与更新通道互斥 | Q-088 |
| R8 | 关键文件实际可解析校验 + 迁移预演（失败整包拒绝）；notesDir 红线校验 | Q-082/083/090 |
| R9 | 白名单 skills 项补 `skills/disabled/` 实体目录 | v1.2 实现核验 |
| R10 | replace/merge 双模式（merge 为用户决策扩范围，**非 v1.0 缺陷**） | Q-011/用户决策 |

---

## 2. 测试矩阵

| 组 | 输入 | 执行方式 |
|:--|:--|:--|
| 新版 prompt pack（deep） | v1.0 共识 + `wrapper.md` + `role-{be,fe,qa}.md` + 共享规则库 | BE/FE/QA 三个独立 session；再 `merge.md` → `adjudicate.md` |
| 旧版 baseline | v1.0 共识 + 旧 `SKILL.md`（git HEAD）+ 共享规则库 | 单 session 旧版默认（一人三角色），输出报告 + Q-item 清单 |
| 词表对照 | `evals/scan-prompt-pack/real-case/expected.json` | 收紧关键词 + 人工语义复核 |

---

## 3. 数据结果

### 3.1 新版三角色报告

| 视角 | 行数 | 发现 | 契约影响 | 建议优先级 | 证据 | 测试场景 | 置信度 | 待确认问题 | 覆盖 | 规则命中 |
|:--|--:|--:|:--|:--|--:|--:|--:|--:|:--|:--|
| BE | 53 | 11 | BLOCKER 4 / MAJOR 6 / MINOR 1 | P0 4 / P1 6 / P2 1 | 11/11 | 11/11 | 11/11 | 4 | covered 6 / N/A 1 | RULES-002 |
| FE | 51 | 11 | BLOCKER 3 / MAJOR 5 / MINOR 3 | P0 3 / P1 5 / P2 3 | 11/11 | 11/11 | 11/11 | 3 | covered 6 | — |
| QA | 57 | 12 | BLOCKER 3 / MAJOR 6 / MINOR 3 | P0 4 / P1 5 / P2 3 | 12/12 | 12/12 | 12/12 | 5 | covered 7 | — |
| **合计** | **161** | **34** | **10 / 17 / 7** | **11 / 16 / 7** | **34/34** | **34/34** | **34/34** | **12** | **19 covered + 1 N/A + 0 not_covered** | RULES-002 |

### 3.2 Merge 与 Adjudicate

| 阶段 | 结果 |
|:--|:--|
| Merge | 34 条候选 → **22 条 merged**（减少 12 条，35.3%）；其中 **8 条跨视角合并**（如 `M-01 = BE-01+FE-01+QA-05`、`M-05 = BE-05+FE-02+QA-04`）；未合并分歧 3 条；需要复扫 4 条 |
| Adjudicate | 最终 **22 条**；BLOCKER 5 / MAJOR 11 / MINOR 6；建议优先级 P0 7 / P1 11 / P2 4（含 2 条未定级按现行保守规则默认 P0，待人工分诊） |
| 降级/删除 | 3 条（M-19 规则命中降为类比；M-20 可访问性降为待确认并待人工分诊；M-21 ACC/fixture 降为待确认并待人工分诊） |
| 需人工分诊 | 8 条（M-01/02/03/04/05/06/07/10：恢复时序、幂等并发、manifest 路径安全、数据边界、白名单、notesDir、结果可见等） |
| 覆盖与规则复核 | 维度无 `not_covered`；指出证据层缺口（未提供 PRD/原型/代码/IPC 清单/安全角色）；`RULES-002 -> M-02`（主）、`M-05`（关联）、`RULES-003 -> M-19`（类比）、`RULES-001` 未命中 |
| 需要复扫 | 4 项：manifest/schemaVersion/IPC/错误码清单；manifest 校验项/路径规范化/symlink；跨平台路径与权限弹窗；QA 可观察验收与 fixture |

### 3.3 旧版 baseline（同一真实输入、同一模型）

| 指标 | 数值 |
|:--|:--|
| 行数 | 186 |
| 问题数 | 28（BE 14 / FE 8 / QA 6） |
| 契约影响 | BLOCKER 10 / MAJOR 15 / MINOR 3 |
| 优先级 | P0 10 / P1 15 / P2 3 |
| Q-items | Q-001~Q-028（28 条）；报告称自动关闭 11 条 |
| 每条有证据式描述 | 28/28 blocks contain §/CON-R/path-like reference |
| 覆盖矩阵 | 无 `covered/not_covered` 维度表（只有文字「视角全覆盖」） |
| 规则库命中 | 0 处 `RULES-` 引用 |
| 真实关键项严格关键词命中 | **5/8**（R1–R4、R6；漏 R5、R7、R8） |

### 3.4 与真实 ground truth 对照

| 真实项 | 真实 ref | 新版（自动/人工） | 旧版 | 说明 |
|:--|:--|:--|:--|:--|
| R1 替换单位逐项/整目录 vs 白名单 | Q-077 | ✅ / ✅ | ✅ | 新版 M-04/M-07；旧版命中 |
| R2 pending/启动早期执行 | Q-078/079 | ✅ / ✅ | ✅ | 新版 M-01/M-02/M-06 |
| R3 白名单 9→7 / 视图偏好矛盾 | Q-089 | ✅ / ✅ | ✅ | 新版 M-07 直接指出「视图偏好可选纳入 vs 白名单 9 项」；旧版命中 |
| R4 notesDir 重定位时机 | Q-095 | ✅ / ✅ | ✅ | 新版 M-06 |
| R5 恢复结果跨启动可见 | Q-094 | ✅ / ✅ | ❌ | 新版 FE/merge/adjudicate 出现「重启后结果」；旧版未命中 |
| R6 skills 路径失效标注 | Q-084 | ✅ / ✅ | ✅ | 新版/old 均出现 originalPath/路径不存在 |
| R7 与更新通道互斥 | Q-088 | ❌ / ❌（仅部分并发互斥） | ❌ | **漏检**；新版 M-02 仅覆盖备份/恢复主进程互斥与幂等，未提更新通道 |
| R8 可解析校验/迁移预演 | Q-082/083/090 | ✅ / ⚠️部分 | ❌ | 新版提到「可解析」「迁移链/部分失败」缺口，但未直接提出「迁移预演」 |
| R9 skills/disabled 实体 | v1.2 | ❌ / —（非扫描目标） | ❌ | 真实为实现核验期发现；共识扫描阶段本就不应强求 |
| R10 merge 双模式 | Q-011/用户决策 | ✅（optional） | ✅（optional） | 需求决策扩范围，不计缺陷 |

**计分（不含 R9/R10）**：新版自动 **7/8**，人工语义 **6 强命中 + 1 部分（R8）+ 1 漏检（R7）**；旧版自动 **5/8**。

### 3.5 新旧对比（核心数据）

| 维度 | 旧版 baseline | 新版 prompt pack |
|:--|--:|--:|
| 原始发现 | 28 | 34（三视角独立） |
| 最终保留 | 28 Q-items | 22（merge+adjudicate 后） |
| P0 占比 | 10/28 = **35.7%** | 7/22 = **31.8%**（含 2 条未定级默认 P0；另需人工分诊 8） |
| 结构化证据/测试/置信度 | 证据式 28/28；无独立测试/置信度列 | **34/34 三列全填** |
| 覆盖矩阵 | 无维度清单 | **19 covered + 1 N/A + 0 not_covered** |
| 规则库命中 | 0 | RULES-002 命中（M-02 主/M-05 关联） |
| 真实关键项（严格） | 5/8 | 7/8（R8 部分语义） |
| 降级/纠偏 | 无独立裁决 | 3 条降级/降级待确认；8 条人工分诊 |

---

## 4. 结论与改进点

### 符合预期

- 新版 prompt pack 在真实 205 行共识上稳定产出：覆盖清单、证据、测试场景、置信度、规则命中、待确认问题。
- merge 正确把 34 → 22、8 条跨视角合并，保留分歧；adjudicate 独立降级 3 条、产出 8 条人工分诊，并识别出规则库的类比误用（RULES-003）与证据缺口（未提供 PRD/代码/IPC）。
- 严格关键词评价下新版 7/8 优于旧版 5/8；新版多抓到 R5（结果跨启动可见）。
- P0 占比从 35.7% 降到 31.8%（2 条未定级按保守规则默认 P0），降幅有限；主要收益在结构化字段、覆盖矩阵、裁决与人工分诊清单。

### 不符合预期 / 待改进

1. **R7 更新通道互斥漏检**：新版 M-02 抓到了备份/恢复并发互斥，但没把「与 dsh/Hull 更新通道互斥」单列；需在 BE 视角补「更新/迁移/恢复任务互斥」维度。
2. **R8 迁移预演仅部分**：提到可解析校验和迁移链失败，但未直接提出「包内 settings/boards 迁移预演，失败整包拒绝」；QA/BE 可加检查点。
3. **R9 不是扫描能解决的**：`skills/disabled/` 实体是在实现核验期发现的，说明共识扫描不是万能，需要交付核验/实现纪律兜底。
4. **旧版 baseline 并不弱**：同模型旧版 28 条 Q-items、10 个 BLOCKER、28/28 证据式描述、覆盖 5/8 关键项；新版的核心收益是**结构与裁决**，不是“从零到一”。

### 局限

- 单案例、单模型、单次运行（无方差/多模型对照）；
- 关键词自动匹配只是召回近似，人工语义复核仍为主观；
- 旧版 baseline 为同模型同输入重跑，不是真实历史团队当时的原始输出（真实历史只保留 Q-077~Q-100 的最终记录）；
- 未实际写飞书 Q-item 载体（只验证到报告/裁决），也未消费 PRD/原型/代码（因此扫描输出含「证据层缺口」提示）。

---

## 5. 复现与原始文件

原始报告已保存到 `evals/scan-prompt-pack/real-case/reports/`：

```text
be-report.md / fe-report.md / qa-report.md      # 新版三视角
merge-report.md / adjudicate-report.md          # 新版 merge/裁决
old-report.md                                   # 旧版 baseline
summary.json / summary.md                       # 汇总统计
```

汇总命令：

```bash
python3 scripts/summarize-scan-reports.py \
  --dir evals/scan-prompt-pack/real-case/reports \
  --expected evals/scan-prompt-pack/real-case/expected.json \
  --json-out /tmp/summary.json
```

校验：

```bash
python3 scripts/validate-scan-prompt-pack.py \
  --report evals/scan-prompt-pack/real-case/reports/be-report.md \
  --merge-report evals/scan-prompt-pack/real-case/reports/merge-report.md \
  --adjudicate-report evals/scan-prompt-pack/real-case/reports/adjudicate-report.md
# 49/49 checks passed (full)
```

> 注意：上面的 `--report` 校验中种子 fixture 关键词阈值检查用的是合成 fixture 的关键词（实际跑到 4/6 或 5/6 仍过阈值），真实案例的对照结果以本报告 §3.4 为准。

---

## 6. 上下文优化与复测（2026-12-16）

### 6.1 优化内容

- `SKILL.md` 的 Phase 4 / 4.5 / 5 / 6 移到 `references/qitem-lifecycle.md`（5,732 B），Phase 4 开头留一行按需加载指针；扫描 Phase 1–3 不加载。
- 删除 `SKILL.md` 中与 `role-be/fe/qa.md` 重复的三行检查重点表；压缩 Phase 2/3 中对 merge/adjudicate prompt 的重复说明。
- 历史报告口径修正：M-20/M-21 的旧 `unclassified` 按现行「未定级默认 P0」规则改为 P0（待人工分诊），P0 占比为 7/22 = 31.8%。

### 6.2 上下文大小（字节，`wc -c`）

| 项 | 优化前 | 优化后 | 变化 |
|:--|--:|--:|--:|
| `SKILL.md` | 12,234 B | **6,367 B** | −5,867 B（−47.9%） |
| `wrapper.md` | 4,478 B | 4,478 B | 不变（prompt 内容未改） |
| 当前角色 prompt | 1,735–1,945 B | 1,735–1,945 B | 不变 |
| **扫描步加载合计** | **18,447–18,657 B** | **12,580–12,790 B** | **−5,867 B（−31.4%～31.8%）** |
| Phase 4–6 按需文件 | 原内嵌 | 5,732 B | 仅 Phase 4 加载；全生命周期合计 12,099 B vs 原 12,234 B（−135 B） |
| 旧版 `SKILL.md` 参考 | 9,733 B（HEAD 旧版；29cb693 为 9,422 B） | 扫描步 12.6–12.8 KB | 相对旧版增量由约 +9 KB 收窄到约 +2.9–3.1 KB |

### 6.3 复测设置

- 输入：`dsh-hull-desktop` 备份共识 v1.0（`9b92c6e`，205 行，15,609 B）+ 共享规则库（1,663 B）+ `wrapper.md` + 当前角色 prompt。
- 模型：`opencode-go/deepseek-v4.1-flash`；3 轮新 V1 独立 session（BE/FE/QA 并行 → merge → adjudicate），另 3 轮旧版 SKILL baseline（每轮 1 session）；原始产物 `reports-opt/runs/run-{1,2,3}/`。
- 校验：3 轮全部 **49/49 checks passed**；每轮 manifest/输入 hash 已存 `reports-opt/runs/run-*/manifest.json`。
- 注：run-3 的 BE 首次输出截断（1,454 B），已同输入重跑一次（11,728 B）；run-2/3 首阶段 per-call 时长取自 runner stdout（原 runner 汇总 bug 未记录完整 wall，manifest 已注明）。

### 6.4 复测数据（3 轮）

| 轮次 | 新 V1 关键词召回 | 旧版关键词召回 | 角色发现 | 证据/测试/置信度全填 | 覆盖 (c/N/x) | merge（跨视角） | adjudicate 最终（BLOCKER/MAJOR/MINOR；P0/P1/P2） | 人工分诊 | 校验 |
|:--|--:|--:|--:|--:|:--|--:|:--|--:|--:|
| run-1 | 5/8 | 6/8 | 28 | 28/28/28 | 18/2/0 | 17（8） | 17（5/7/5；5/7/5） | 8 | 49/49 |
| run-2 | 8/8 | 5/8 | 33 | 33/33/33 | 19/1/0 | 17（9） | 17（6/6/5；6/6/5） | 11 | 49/49 |
| run-3 | 7/8 | 6/8 | 35 | 35/35/35 | 19/1/0 | 18（9） | 17（5/8/4；5/8/4） | 13 | 49/49 |
| **均值** | **6.67/8（83.3%）** | **5.67/8（70.8%）** | 32 | 100% | 0 not_covered | 17.3 | 17（三轮） | 10.7 | 3/3 |

- 关键词审计均值：新 V1 +1.0 项（+12.5pp），平均漏检 2.33 → 1.33（−42.9%）。
- 结构类指标：角色发现 96/96 条证据、测试场景、置信度全填；9 份角色报告均为 0 `not_covered`。
- 成本：新 V1 每轮 5 次调用（3 角色 + merge + adjudicate）vs 旧版 1 次；3 轮新流程 call-duration 合计均值约 960s vs 旧版均值约 381s（约 2.5×；roles 并行，包含网络/并发波动，非严格 wall-clock 压测）。上下文优化本身不改变调用数。

### 6.5 人工检查与结论

- **关键词有噪声**：run-2 的 8/8 中 R7 实际来自「dsh 升级目录异常」（非更新通道互斥），R8 来自 `migrate` 宽词；旧版 R8 也有同类宽词命中。关键词结果不能当语义召回定论。
- **去噪信号**：R5（恢复结果跨启动呈现）新 V1 2/3（run-2/3）vs 旧版 0/3；**R7（更新通道互斥）新 V1 与旧版均 0/3**；R8 新 V1 3/3 均涉及校验/迁移但无「迁移预演」完整命中。run-1 新 V1 5/8 还低于旧版 6/8，说明单轮波动很大。
- **真实收益**：本轮优化确定的收益是**扫描步上下文 −5,867 B（−32%）**且 3 轮结构校验全部通过、证据/覆盖字段无退化；对比旧版的召回均值 +1 项来自 n=3 单案例关键词审计，存在方差和宽词噪声，**不能据此宣称稳定提升或 10×**。
