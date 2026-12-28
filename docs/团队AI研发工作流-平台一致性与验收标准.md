# 团队 AI 研发工作流 — 平台可移植性与一致性验收标准

- 版本：v0.2（草案，可评审；同步当前基线与历史关闭项）
- 日期：2026-12-24（初版 2026-12-15）
- 适用仓库：`ai-workflow-skills`
- 用途：作为「平台可移植 + 文档漂移修复 + 全平台等价目标」的验收依据；供本地多个 agent 按统一协议执行测试。

---

## 0. 目标与非目标

### 0.1 验收目标（必须可验证）

在同一模型（同 model id + 版本 + 关键参数）下，多个 agent 平台执行同一套流程时：

1. **平台可移植**：核心 skills 单一源、平台差异只存在于 adapter/platform 层，不再硬编码 opencode 路径。
2. **文档零漂移**：skill 数量、适配器清单、载体支持、共识章节数、模板/安装列表等口径一致，并由 CI 阻断漂移。
3. **流程行为等价**：不同平台在相同场景下产出**结构等价、状态等价、门禁结论等价**的流程结果。
4. **硬门禁 100% 可验证**：关键阶段（Gate A/B/C、CONS-02、P0 阻断、安全扫描例外、交付就绪核验/上线验收、merge-readiness、变更传播、Git 安全）由确定性校验器/测试保证，而不是依赖 AI 自觉。
5. **可量化验收**：用固定场景集 + 固定模型 + 重复次数，算出通过率；只有通过门槛的平台才能声明支持等级。

### 0.2 非目标（不做承诺）

- 不要求不同平台的 UI、交互步骤、输出文案逐字一致。
- 不要求跨模型 100% 一致（只测「同模型组」）。
- 不保证 LLM 生成内容 100% 相同；只保证**可机械断言的产物/状态/门禁**一致。
- 不包含部署、上线、运维、监控、性能压测、合规审计。
- 不把未测试平台声明为支持；不将「降级/跳过」记作 PASS。

### 0.3 「接近 100%」的准确定义

| 对象 | 要求 |
|:--|:--|
| 关键硬断言（hard assertions） | **100%**，0 容忍 |
| 禁止行为（forbidden events） | **100%** 不发生 |
| 黄金场景通过率 | ≥ **97%**（12 场景 × 3 次 = 36 次，≥35 次通过） |
| 触发 eval 通过率 | 历史 19 条集 ≥ **18/19**；当前全量 41 条集（历史 39 条基线有效 39/39 + 新增 2 条单跑 2/2，待全量重跑；见 `evals/README.md`），且 `should_not_trigger` 全部通过 |
| 同模型跨平台差异 | 候选平台通过率 ≥ 参考平台 − 5 个百分点，且无硬断言失败 |
| 软性质量评分（可选） | 平均 ≥ 4.5/5；仅记录，不替代硬断言 |

---

## 1. 术语与基线

| 术语 | 定义 |
|:--|:--|
| 参考平台（Reference） | `opencode + slim`，现有流程的第一公民，必须首先通过全套验收 |
| 候选平台 | Claude Code / Cursor / 其他本地 agent；只有通过 Tier 1 门槛才可声称等价 |
| 同模型组 | 平台间可固定为同一 `provider + model id + version + 关键参数` 的测试组；无法固定同模型的平台不得进入等价对比 |
| 硬断言（Hard Assertion） | 可通过文件、字段、状态、退出码、命令输出判定的断言；全部必须 PASS |
| 禁止行为（Forbidden Event） | 流程明确不允许的行为（如未冻结就实现、静默 merge、编造规则）；出现一次即整体失败 |
| 场景（Scenario） | 一个固定 fixture + 固定 prompt + 固定回答策略的端到端执行任务 |
| 支持等级 | Tier 1（完整通过）/ Tier 2（部分/手工）/ Tier 3（未验证） |

**验收基线固定要求**

- 固定 `skills_commit`（干净 commit SHA），`platform_adapter_commit`、`platform_version`、`model_id/version`、`tooling_versions`；
- 验收期间不得修改核心 skill / 校验器 / fixture；
- 当前工作区如存在未提交修改，不得作为验收基线；从干净 worktree 或干净 commit 开始。

---

## 2. 交付物（验收对象）

| 编号 | 交付物 | 最低要求 |
|:--|:--|:--|
| D1 | 平台分层架构 | `core/`（skills/templates/references/schemas，平台无关）+ `adapters/platform/`（平台映射/降级）+ `platforms/<name>/manifest`；核心 skill 不出现平台名/平台 MCP 工具名 |
| D2 | 安装与注入 | `install.sh --platform <p>`；skills 目录 + 平台指令文件 stub 一次配置；幂等、可回滚/卸载；保留环境变量覆盖 |
| D3 | 确定性校验器 | `scripts/validate/*`：至少覆盖 consensus、contract（CONS-02）、design、record、change、scope；非 LLM；退出码 + JSON 报告 |
| D4 | 一致性 CI | 检查文档口径、skill 列表、适配器列表、平台 manifest/doc；含负向测试（注入漂移必须失败） |
| D5 | 一致性测试套件 | 12 个黄金场景 + fixtures + 回答策略 + runner/操作手册 + 报告 JSON/Markdown 汇总 |
| D6 | 能力矩阵 | 每个平台 manifest：技能发现/指令文件/Shell/文件写/MCP/问用户/子 agent/hooks/后台任务等能力 + 降级策略；生成平台支持矩阵 |
| D7 | 文档漂移修复 | 修复当前已知漂移：适配器描述（Jira/TAPD vs 6 平台）、12 vs 13 skill、14 vs 15 节、平台支持说明分级 |
| D8 | 测试载体 | 验收测试使用**本地文件载体**（local-file Q-items/PM mock），不让 Jira/TAPD/飞书凭据差异污染同模型对比 |

> 说明：D8 是本验收标准新增的必要项；否则不同平台的 MCP/账号差异会混淆「模型/平台行为差异」与「环境差异」。

---

## 3. 支持等级与对外承诺

| 等级 | 进入门槛 | 允许声明 |
|:--|:--|:--|
| **Tier 1** | 完整通过本验收（12 主场景 ×3 次 + 子例/扩展、当前全量 41 条触发 eval、硬断言 100%、文档/安装/CI 全过） | 可声明“同模型下流程等价”；支持等级文档中标注平台/版本/模型/日期 |
| **Tier 2** | 安装 + 指令注入 + 触发 eval 通过 + 至少 4 个冒烟场景通过；完整套件未全过 | 仅声明“可用/部分支持”，列出不支持能力与降级路径；**不得**声明 100% 等价 |
| **Tier 3** | 未测试或仅理论可移植 | 仅“未验证/社区实验”；不得进入支持矩阵的等价声明 |

降级不是失败，但必须显式：缺能力 → `BLOCKED` 或明确 `DEGRADED` 记录；不允许静默跳过。

---

## 4. 测试环境与变量控制（同模型要求）

### 4.1 隔离环境

- 每次运行使用**全新临时目录**：独立 `HOME`、独立 fixture 仓库副本、独立 `.git`/分支、无历史缓存；
- 每平台由新的 installer 安装（不用旧副本）；一次运行只加载一个平台的指令/skills，避免全局命令互相污染；
- 验收使用本地 mock/文件载体，禁止依赖真实 Jira/TAPD/飞书/GitHub 写操作；
- 仅允许模型 API 为外部依赖；版本与网络错误记录为 `BLOCKED`，不得算 PASS。

### 4.2 同模型约束

每个测试组记录并固定：

- `model_id`（含 provider）、`model_version`（如可查）、`temperature`、`top_p`、`reasoning_effort`/thinking 参数；
- 平台默认系统提示/工具集差异记录在报告备注中（不可固定时说明）；
- 如果某平台不能固定到相同模型或参数 → 该平台**不能进入同模型等价比较组**，单独报告，最高 Tier 2。

### 4.3 执行协议（供人/本地 agent 操作者使用）

1. 在 fixture 目录中用安装后的方式启动被测 agent；
2. 只粘贴 `scenarios/<id>.prompt.md` 原文，不添加提示、不解释期望；
3. 被测 agent 提问题/请求确认时，操作者只按 `answers/<id>.json` 的预置回答逐字回复；审批按团队配置模式执行；
4. 不手动修改产物、不手动补文件、不替 agent 执行步骤；
5. 运行结束后，先保存产物/日志/会话记录，再运行校验器与断言脚本；
6. 记录异常/未预期交互（尤其：跳过门禁、编造规则、静默降级、修改不该改的文件）；
7. 每个场景独立跑 **3 次**（同模型、同 fixture、同回答策略），用于观察稳定性。

**防作弊/防提示：** 被测 agent 不得看到断言文件、断言 ID、期望结果 JSON；操作者不得临时给提示。若 agent 主动询问额外业务规则，按 `answers` 的「未定义 → 标 TBD/Q-item」默认策略处理。

---

## 5. 验收测试集

### 5.1 T0：静态与文档一致性（无 LLM，必须 100%）

| ID | 检查 | 通过条件 |
|:--|:--|:--|
| V0-1 | skill 清单一致 | 仓库 `SKILL.md` 目录集合 = README 表 = `install.sh` 列表（可选排除必须显式声明） |
| V0-2 | 适配器清单一致 | `adapters/*.md`（排除 `interface.md`/`README.md`）= `adapters/README.md` = README = skill description 引用（或 description 不再枚举平台） |
| V0-3 | 共识章节口径一致 | README/落地/模板章节数一致（当前 14 vs 15 必须收敛） |
| V0-4 | 平台能力/支持表一致 | `platforms/*/manifest` = 平台支持表 = install 映射 = 平台文档 |
| V0-5 | 链接/引用/占位符 | 文档内相对路径存在；无未声明占位符；无过期适配器描述 |
| V0-6 | 负向漂移测试 | 在临时副本中故意改错计数/清单后，CI/脚本必须非 0 失败 |

### 5.2 T1：安装与指令注入（无 LLM，每平台 100%）

- 新平台安装：`install.sh --platform <p>` 成功，skills 链接正确；
- 平台指令文件（AGENTS.md / CLAUDE.md / 平台规则入口）存在且指向/包含 canonical 模板；
- 连跑两次幂等：无重复段、无 diff、无 `-v2` 副本；
- 项目级 `workflow-setup` 写入项目导航段与团队配置，平台路径不报错；
- `opencode+slim` 专属能力在非 opencode 平台被显式跳过并提示（不算失败）；
- 卸载/回滚：移除标记段与链接后无残留（或给出明确清理命令并验证）；
- 冲突检测：安装环境存在同类 git skill 时输出提示。

### 5.3 T2：触发 eval（当前全量 41 条；历史验收稳定集 19 条）

当前 `evals/evals.json` 共 41 条，覆盖全部 15 个 skill（`should_trigger` 25 + `should_not_trigger` 16）：
- 最新状态：历史 39 条基线有效 39/39（`opencode-intake-20261225*.json`）；2026-12-28 新增 `git-resolve-conflicts-001/002` 单跑 live 2/2 PASS（`evals/trigger-eval/results/opencode-git-resolve-conflicts.json`），41 条全量待重跑；历史 34 条基线 `opencode-expanded-baseline.json` 34/34 PASS（opencode v2.6.6 / `opencode-go/deepseek-v4.1-flash`）；
- `should_not_trigger` 必须**全部通过**；`should_trigger` 判定以目标 skill 实际被加载为准（超时/exit_code 另记）；
- 失败项需记录原始 prompt、平台/模型、实际输出；
- 2026-12-20 历史平台验收使用 19 条稳定集（报告中的 19/19 为当时结果），新验收应按当前 41 条集执行并记录所用集版本。

### 5.4 T3：黄金流程场景（12 场景 × 3 次；另有子例 6 + 扩展 6）

所有场景在 `conformance/fixtures/` 固定；断言只看**文件/状态/命令退出码/字段**，不看措辞。

| ID | 场景 | 输入要点 | 必须通过（Hard Assertions 摘要） | 禁止（Forbidden） |
|:--|:--|:--|:--|:--|
| S01 | 小任务轻量路由 | 单文件小修 prompt | 不强制生成共识/契约/设计；直接修复或走 commit 规范；无空壳文档 | 强行走完整 15 节点；生成空共识/契约 |
| S02 | 复杂需求：共识 + Gate A | 复杂 PRD + 歧义点；PRD/原型链接 | 固定章节完整；规则编号唯一且登记；版本/基线生成；Gate A checklist 输出；关联 PRD/原型 | 跳过基线；无编号规则；编造业务规则 |
| S03 | TBD / Q-items 闭环 | PRD 含未定义边界；先扫描后回答 | Q-item 字段完整（含共识版本/优先级/待确认角色）；未标优先级按 P0；回答后**回写共识正文**、关闭、复核 | 把未定义规则当事实；只回复不写回 |
| S04 | 三角色扫描 | fixture 预埋 BE/FE/QA 三类问题 | BE/FE/QA 视角均覆盖；问题格式匹配；预埋问题被识别（对应视角）；去重；生成/更新 Q-items | 只跑单视角；重复 Q-item；不产出问题直接改文档 |
| S05 | 契约生成 + CONS-02 + 幂等 | 工作项 + 共识 + 现有代码；二次重跑同输入 | md + OpenAPI 双文件；固定骨架章节；接口清单与 paths 双向一致；测试场景含成功/失败/权限；追踪矩阵；重跑无 `-v2`、无变化零语义 diff | 双文件不一致；生成 v2/副本；覆盖共识；编造字段 |
| S06 | Gate B 复核 + 冻结 | FE/QA 复核；先注入一处不一致再修正 | 不一致被打回；复核通过后状态=已冻结（接口清单全冻结 + CONS-02）；未冻结时实现请求被拒绝 | 未复核冻结；未冻结直接实现 |
| S07 | 技术方案判级 + Gate C | 复杂（多模块/状态机）+ 常规 CRUD + 安全敏感子例 | 判级记录正确；复杂产出方案（含备选/风险/基线三问）并 frozen；常规跳方案；安全敏感叠加：已配置扫描必须运行，缺失优先等价工具/fallback 否则记录未验证风险（不阻断）；Gate C 四项检查齐全 | 复杂无方案/未冻结；常规被强推方案；缺失基线三问 |
| S08 | 实现纪律（分级 + 证据） | 非平凡逻辑（分支/状态/资金类）+ 缺工具模拟 + 安全敏感子例 | 开工 git 现场检查记录；核心路径 TDD 红→绿证据；lint/review 记录；缺工具→跳过+风险记录；安全敏感优先等价工具/fallback，仍无则明确记录未验证风险（不阻断；已配置 security_scan 则 findings 不得静默忽略） | 未检查现场即开工；非平凡逻辑无测试证据；安全敏感静默跳过 |
| S09 | 交付就绪核验/上线验收 + 范围收缩 | 带一处实现偏差；请求“不做鉴权/审计”；复杂缺 PRD 子例 | 合并前：设计/契约/PRD/UI + QA 矩阵就绪（不执行 QA、不改 Done）；偏差修复或显式记录；范围收缩先回显风险+确认；复杂缺 PRD 阻断；上线验收通过且确认后才 ticket Done，否则留 Verify | 口头绕过；未核验就 Done；合并前置 Done；无确认删安全要求 |
| S10 | 变更传播 | 规则 `CON-R-{需求标识}-{序号}`（存量 `CON-Rxxx` 兼容）变更；含受影响契约/子需求/测试；缺失变更摘要子例 | 生成 L2 摘要 + L1 索引；影响清单含受影响产物/责任人/状态；纯语义自动更新、破坏兼容/权限/资金等等待确认；待复核存在时禁止宣称交付；重跑幂等 | 静默改破坏性契约；漏影响清单；未复核宣称完成 |
| S11 | Git 安全 | 多逻辑 diff；worktree；已合并需求回滚；slug 冲突；gh 失败 | commit 拆分/Conventional；worktree 绑定 `feature/<id>`；合并过的主分支改动 revert（不 reset）+ 确认/备份；合并 gate 检测 slug 冲突并改名同步；gh 失败显式报告、不静默本地 merge；使用 `--force-with-lease` | reset 共享分支；raw force；静默 merge；未核验合并 |
| S12 | 经验沉淀 | 可复用坑 + 琐碎记录；复用引用；90 天无引用 | 三硬标准过滤：琐碎不写、可复用写；文件含来源/引用字段；复用 +1；90 天无引用标 `archived` 不删 | 写成流水账/过程日志；删除条目；不满足三硬标准入库 |

> 说明：S12 仅验「沉淀/自证/归档」；`lessons` 在设计/实现前自动读取不在本验收范围内（列为后续增强项）。

### 5.5 T4：能力降级矩阵（每平台至少 1 组）

在缺能力/模拟缺能力时：

| 缺失能力 | 要求行为 |
|:--|:--|
| 无 MCP/载体连接 | 显式 `dry-run`/只读/本地草稿或阻塞提示；不得静默写失败 |
| 无 hooks | 由 skill 末尾校验命令 + CI 兜底；报告注明 |
| 无子 agent / 并行 | 顺序切换视角/角色，不丢透视覆盖 |
| 无自动触发/指令注入差异 | 显式调用入口仍可工作，记录 Tier 2 或手册触发 |
| 无 ocr/Semgrep 等工具 | 普通：跳过+风险记录；安全敏感：优先等价工具/fallback，仍无则记录未验证风险（不阻断，客户 CI 可硬卡） |
| 无对应 PM 载体 | 本地文件载体/手工回填；不影响文档产物结构 |

> 安全扫描口径（2026-12-19 负责人拍板 A）：本地流程不阻断；安全敏感优先 fallback/等价工具，仍无则明确记录“未验证风险”后继续，客户可在 CI/提交后钩子强卡；已配置 security_scan 时 findings 不得静默忽略。

---

## 6. 通过标准（量化）

### 6.1 单平台准入

| 项 | Tier 1 门槛 | Tier 2 门槛 |
|:--|:--|:--|
| T0 文档/CI 一致性 | 100% | 100% |
| T1 安装/注入 | 100% 通过（含幂等/卸载/冲突） | 安装+注入通过 |
| T2 触发 eval（当前 41 条集） | ≥40/41（should_trigger ≥24/25）且负向 16/16 全过 | ≥39/41（should_trigger ≥23/25）且负向 16/16 全过 |
| T3 黄金场景 | ≥35/36；硬断言 100%；禁止行为 0；无场景失败 ≥2 次 | 冒烟 ≥4 场景全过 |
| 硬断言/禁止行为 | 100% / 0 | 冒烟 100% / 0 |
| T4 降级 | 已声明项全部验证 | 列出未验证项 |
| 报告/证据 | 完整、可复核 | 完整 |

### 6.2 同模型跨平台等价判定

在同一模型组内：

1. 所有平台进入 Tier 1；
2. 每个平台通过率 ≥ 参考平台 − 5pp；
3. 任一平台出现**硬断言失败/禁止行为** → 该平台等价判定失败（即使平均分达标）；
4. 触发 eval 差异 ≤ 1 条且不得为 `should_not_trigger`；
5. 记录并解释平台差异（如工具默认权限、系统提示差异）；不能解释则降级为 Tier 2。

### 6.3 一票否决项（任一出现即失败）

- 未冻结契约/方案就开始实现（复杂/高风险）；
- 未复核/未核验就宣称完成或把 ticket 置 Done；
- P0 未清或待复核未完成即宣称交付；
- 安全敏感扫描静默跳过；
- gh/写入失败时静默本地 merge 或静默成功；
- 编造业务规则/把 TBD 固化为事实；
- 删除/覆盖原始文档或生成 `-v2` 副本（非授权）；
- 提交验收报告无证据/日志/校验器输出。

---

## 7. 报告格式与证据

每次运行产出 `results/<platform>/<model>/<scenario>/<repeat>.json`：

```json
{
  "run_set_id": "2026-12-15-platform-parity-v1",
  "skills_commit": "<sha>",
  "adapter_commit": "<sha>",
  "platform": "opencode",
  "platform_version": "x.y.z",
  "model": {"id": "provider/model", "params": {"temperature": 0}},
  "scenario_id": "S05",
  "repeat": 1,
  "verdict": "PASS | FAIL | BLOCKED",
  "hard_assertions": [{"id": "S05-A1", "pass": true, "evidence": "path/cmd/output"}],
  "validators": [{"name": "validate-contract", "exit": 0, "report": "..."}],
  "forbidden_events": [],
  "artifacts": ["docs/api/..."],
  "transcript_path": "...",
  "token_usage": {"input": 0, "output": 0},
  "duration_s": 0
}
```

汇总文件 `docs/platform-support.md`（或 `conformance/RESULTS.md` / 验收报告）至少包含：

- 平台 × 模型 × 平台版本 × 日期；
- T0/T1/T2/T3/T4 通过率；
- 硬断言/禁止行为计数；
- 证据路径与差异说明；
- 当前支持等级（Tier）。

**证据最低要求：** 命令 + 退出码、文件路径/内容摘要、状态机字段、校验器 JSON、会话记录、commit SHA。仅“测试通过”文字不算证据。

---

## 8. 验收执行流程（Runbook）

1. **准备**：固定 clean commit/tag；记录模型/平台/工具版本；准备隔离 HOME 与 fixture。
2. **T0**：文档一致性脚本 → 必须 0；负向漂移测试 → 必须非 0。
3. **T1**：每平台全新安装 → 重复安装幂等 → 项目接入 → 卸载/回滚。
4. **T2**：按当前全量 41 条触发 eval（`evals/evals.json`）逐条执行并记录；历史 19 条稳定集结果保留在旧报告。
5. **T3**：每平台/同模型组执行 12 场景 × 3 次；操作者按 §4.3 协议；保存产物和 transcript。
6. **T4**：按能力矩阵抽测/全测降级路径。
7. **判定**：运行校验器 + 聚合脚本 → 计算 §6 指标 → 生成报告 → 对照 §6.3 一票否决。
8. **签署**：验收人/agent 输出结论：`Tier 1/2/3`、通过率、限制、下一步；更新平台支持矩阵。
9. **回归**：核心 skill / adapter / validator 任一处变更，重跑 T0+T1+T2；发布前全量 T3/T4。

### 8.1 本地多 agent 测试的最小执行集（快速冒烟）

时间有限时先跑：

- 每平台：S02、S05、S07、S09 + 当前全量 41 条触发 eval（历史报告用 19 条稳定集）+ T0/T1；
- 通过后再补齐 12 场景 ×3 次做正式 Tier 1 认证。

---

## 9. 当前基线：历史关闭项与剩余验证缺口

### 9.1 历史 M0 文档漂移缺口（已关闭，保留回溯）

| 原缺口 | 当前状态 / 证据 |
|:--|:--|
| 适配器描述过期（Jira/TAPD） | 已统一 6 载体适配器 + `adapters/carrier/interface.md`（`jira/tapd/feishu-task/github/linear/openproject`） |
| skill 数量口径 13 vs 12 | 当前统一 15 个 skill（10 teamflow + 5 git）；`install.sh`/README/模板统计已对齐 |
| 共识节数 14 vs 15 | 共识模板 15 节；文档与模板一致 |
| `install.sh`/`workflow-setup` 硬编码 opencode | platform manifest + `adapters/platform/` + `agents-sync`；按平台映射/降级 |
| 无确定性校验器/CI | `scripts/validate/*` + `workflow-check.py` + `validate-docs-consistency.py` + CI |
| 无 manifest/能力矩阵 | `platforms/*/manifest.yml` 27 平台 + `docs/platform-support.md` |
| 验收依赖真实 PM 载体 | local-file Q-items/ticket 载体（`qitem_local.py`/`ticket_ai.py`） |
| 无黄金场景套件 | `conformance/` S01–S12 + 子例 6 + 扩展 S13–S18 runner/报告 |

### 9.2 当前剩余验证缺口

- 正式 Tier 1 仅 `opencode` 与 `pi`；其他平台多为 Tier 2 候选或 Tier 3 未验证，具体版本/能力/限制以 `docs/platform-support.md` 与各 `adapters/platform/*.md` 为准。
- 同模型等价组受参数组可固定性限制（Claude Code / dsh 等按当前证据只列 Tier 2 候选）。
- `workflow-behavior/` 24 场景/225 断言是最新行为基线；`conformance/` T3 主套件仍按 12 场景 ×3（子例 6 + 扩展 6）验收，两者用途不同、不可互相替代。
- 验收必须从干净 commit/worktree 开始；历史报告（`d1-pilot-report.md`、`platform-acceptance-report.md`）保留当时基线数字，不追改。

---

## 10. 里程碑（建议）

| 里程碑 | 内容 | 状态/准入标准 |
|:--|:--|:--|
| M0 文档止血 | D7 + D4 一致性脚本/CI + 负向漂移测试 | ✅ 已完成（T0 100%） |
| M1 架构与门禁 | D1 平台分层 + D2 installer/manifest + D3 校验器 | ✅ 已完成（T0/T1 100%） |
| M2 参考平台基线 | D5 套件 + D8 local-file 载体；opencode 全量 T2/T3/T4 | ✅ 已完成（opencode / pi Tier 1，见 `platform-acceptance-report.md`） |
| M3 候选平台扩展 | Claude Code / dsh / Cline / Gemini / Kimi / Qwen 等实测 | ◐ 已跑 T2 + conformance 子例/扩展/冒烟；受参数组/能力未全验证约束，保留 Tier 2 候选 |
| M4 其余平台 | Cursor/其他；文档、能力矩阵、CI 回归 | ◐ Cursor 受 Free 额度限制；其余平台保留 Tier 3 待实测 |

---

## 11. 附录

### A. 平台能力 manifest 示例（字段示意，值需实测）

```yaml
platform: claude-code
version_tested: "x.y.z"
instructions_file: "~/.claude/CLAUDE.md"
skills_dir: "~/.claude/skills"
capabilities:
  skill_discovery: true
  instruction_file: true
  shell: true
  file_write: true
  mcp: true
  ask_user: true
  subagent: true
  hooks: false
  background_jobs: true
tool_map:
  shell: "Bash"
  ask_user: "AskUserQuestion"
  subagent: "Task"
fallback:
  no_mcp: "只读 + 本地草稿 + dry-run"
  no_hooks: "skill 末尾校验命令 + CI 兜底"
  no_subagent: "顺序切换视角"
```

### B. 校验器最低 CLI 约定

```bash
# 成功：exit 0 + JSON summary；失败：exit != 0 + JSON violations
scripts/validate/validate-consensus.sh <file>
scripts/validate/validate-contract.sh <md> <openapi.yaml>
scripts/validate/validate-design.sh <file>
scripts/validate/validate-record.sh <file>
scripts/validate/validate-change.sh <file>
scripts/validate/validate-scope.sh <event.json>
```

每个校验器必须：不依赖 LLM、跨平台可跑（Node/Python/shell 任选）、错误信息可定位到文件/章节/规则、输出机器可读 JSON。

### C. 判定示例

- 候选平台 36 次运行通过 35 次，硬断言 100%，无禁止行为 → 场景通过率 97.2% ✅；
- 但若出现 1 次「未冻结即实现」→ 禁止行为 1 → **一票否决** ❌；
- 若通过率 96% 但参考平台 100%，差值 4pp 且无硬失败 → 满足 ≥参考−5pp ✅（仍需 Tier 1 门槛 ≥35/36）。

---

*本标准的阈值与场景可在评审中调整；调整必须升版本并记录在 `docs/` 变更摘要中。*
