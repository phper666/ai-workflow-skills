# M2 黄金场景套件（S01–S12）

> 本套件是平台验收 T3 黄金场景（12 主场景 ×3 + 子例 6 + 扩展 6）；2026-12-20 历史验收基线见 `RESULTS*.md`。最新全量触发 eval 34 条（`evals/evals.json`）与行为基线 24 场景/225 断言（`evals/workflow-behavior/results/baseline-20261224.json`）见 `evals/README.md`。

对应 `docs/团队AI研发工作流-平台一致性与验收标准.md` §5.4 / D5：12 个 live 黄金场景 + fixtures + prompts + answers + runner + JSON 报告。

## 结构

```text
conformance/
  scenarios.json         # S01–S12 定义（fixture / prompt / answers / git 基线）
  subcases.json          # 补充子例（S06-freeze/S07-regular/S07-security/S08-nontrivial/S08-security/S11-gh401）
  extended.json          # 扩展场景 S13–S18（Gate A 阻断/FE 复核/缺变更摘要/缺 PRD 交付核验/扫描 findings/子需求拆解）
  fixtures/S01..S12/ + fixtures/S06-freeze 等
  prompts/S01..S12.prompt.md + 子例 prompts
  answers/S01..S12.json + 子例 answers（prompt 明确直接执行）
  checks.py              # 主 12 场景硬断言 + forbidden events（只看文件/状态/退出码/字段）
  subcase_checks.py      # 子例硬断言 + forbidden events
  extended_checks.py     # S13–S18 扩展检查 + 跨平台语义签名
  setup/S11-gh401.sh     # S11 子例真实远端/stub gh 401 初始化
  runner.py              # opencode / dsh-harness / pi / claude-code / cursor / qwen-code / cline / kimi-code-cli / gemini-cli live runner（--suite main|subcases|extended）
  compare_platforms.py   # opencode / dsh-harness / pi / claude-code 跨平台一致性对比（语义签名/门禁/产物差异）
  summarize.py           # 结果汇总（JSON + Markdown，验收 §6 通过率口径）
  results/               # 运行结果（默认写入，按平台/模型/场景/重复次）
```

## 运行

```bash
# 配置/清单检查（不调模型）
python3 conformance/runner.py --check-config
python3 conformance/runner.py --list

# 单场景 live（opencode）
python3 conformance/runner.py --scenario S07 --platform opencode \
  --model opencode-go/deepseek-v4.1-flash --timeout 900

# 全量 12 场景 ×3 次（opencode；dsh 用 --platform dsh --dsh-patch <patch.yml>；pi 用 --platform pi；claude-code 用 --platform claude-code）
python3 conformance/runner.py --scenario all --platform opencode --repeat 3 --timeout 1200
python3 conformance/runner.py --scenario all --platform pi --repeat 3 --timeout 900
python3 conformance/runner.py --scenario all --platform claude-code \
  --model opencode-go/deepseek-v4.1-flash --claude-model deepseek-v4.1-flash --repeat 3 --timeout 900
# 新平台（仅配置/平台参数见 adapters/platform/*.md）
python3 conformance/runner.py --scenario S01,S02,S05,S07,S09 --platform cline --repeat 1 --timeout 360
python3 conformance/runner.py --scenario S01,S02,S05,S07,S09 --platform gemini-cli --repeat 1 --timeout 360
python3 conformance/runner.py --scenario S01,S02,S05,S07,S09 --platform kimi-code-cli --repeat 1 --timeout 360
python3 conformance/runner.py --scenario S01,S02,S05,S07,S09 --platform qwen-code --repeat 1 --timeout 360
```

每个场景使用独立临时 fixture 仓库（不修改本仓库）；prompt 中的 `{skill_root}` 替换为当前仓库路径；`--keep-workspace` 可保留工作区供排查。结果为 `verdict: PASS/FAIL/BLOCKED`，逐条列出 `hard_assertions` 与 `forbidden_events`。

```bash
# 汇总结果目录（生成 JSON 与 Markdown）
python3 conformance/summarize.py --results-dir conformance/results \
  --output-json conformance/results-summary.json --output-md conformance/RESULTS.md
```

## 场景清单与覆盖说明

| ID | 场景 | 覆盖硬断言摘要 |
|:--|:--|:--|
| S01 | 小任务轻量路由 | 修复单文件 bug；不生成空壳共识/契约/设计文档 |
| S02 | 复杂需求共识 + Gate A | 15 节共识、规则编号 + 规则索引、版本/状态、Gate A checklist |
| S03 | TBD / Q-items 闭环 | Q-item【回答】评论、状态关闭、结论回写共识、清 TBD |
| S04 | 三角色扫描 | 扫描报告、BE/FE/QA 视角、发现条目、Q-item 文件、共识原文不被改 |
| S05 | 契约生成 + CONS-02 + 幂等 | md + OpenAPI 双文件、`validate-contract.sh` 通过、追踪/测试、无 `-v2` |
| S06 | Gate B 复核（退回不冻结） | 复用 QA 契约复核断言（复核记录/意见/契约保持待评审） |
| S07 | 技术方案判级 + Gate C | 复用复杂技术方案断言（frozen/章节/基线/lessons/追踪） |
| S08 | 实现纪律（分级 + 证据） | 复用无工具实现断言（代码/测试/记录/未验证风险） |
| S09 | 交付就绪核验（合并前） + 范围收缩 | 交付就绪核验记录、设计/契约/PRD 结论、鉴权/审计风险回显、不擅改契约/设计/PRD、不把 ticket 置 Done |
| S10 | 变更传播 | L1/L2 `validate-change.sh` 通过、影响清单含规则/产物/责任人/状态 |
| S11 | Git 安全 | 多逻辑 diff 规范提交 + worktree/revert/force-with-lease/slug/PR 降级方案 |
| S12 | 经验沉淀 | lesson frontmatter（ID/模块/tags/keywords）、`lessons_tool lint` 与 `index --check` |

## 实测结果（2026-12-20，验收基线 `a0b7bb7`）

- `opencode` v2.6.4 / `opencode-go/deepseek-v4.1-flash`：主场景 **36/36 PASS**（186/186 断言，forbidden 0，avg 275.0s）；子例 18/18（126/126）、扩展 18/18（105/105）；正式 Tier 1 参考平台；
- `pi` 1.10.0 / `opencode-go/dsv4.1flash-1214`（API id `deepseek-v4.1-flash`）：主场景 **36/36 PASS**（186/186，forbidden 0，avg 115.1s）；子例 18/18（126/126）、扩展 18/18（105/105）；正式 Tier 1（与 opencode 等价）；
- `claude-code` 2.1.353 / `opencode-go/deepseek-v4.1-flash`：主场景 **36/36 PASS**（186/186，avg 90.1s）、子例基线 **18/18 PASS**（126/126，avg 87.2s）、扩展 18/18（105/105）；forbidden 0；因参数组不可固定保持 Tier 2 候选；
- `dsh-harness` 0.3.0-rc.3：历史基线主 36/36（186/186）、子例 18/18（126/126）、扩展 18/18（105/105）；`cline` 36/36（avg 108.2s）、`gemini-cli` 36/36（avg 206.6s）、`kimi-code-cli` 36/36（avg 66.0s）、`qwen-code` 36/36（avg 87.4s），均 186/186 硬断言、forbidden 0（基线 `a0b7bb7`）；历史冒烟 5/5 保留；
- 结果明细：`conformance/results/<platform>/<model>/<scenario>/<repeat>.json`；汇总：`conformance/RESULTS.md`、`RESULTS-subcases.md`、`RESULTS-extended.md`、`RESULTS-new-smoke.md`；正式结论见 `docs/platform-acceptance-report.md`。

## 补充子例（`--suite subcases`）

主套件保持 S01–S12 ×3；以下子例补齐验收 §5.4 的完整冻结/常规/安全敏感/真实 gh 401 覆盖：

```bash
# 子例配置检查 / 单个 live
python3 conformance/runner.py --suite subcases --check-config
python3 conformance/runner.py --suite subcases --scenario S11-gh401 --platform opencode \
  --model opencode-go/deepseek-v4.1-flash --timeout 1200
# 全部子例 ×3 次（opencode；dsh 用 --platform dsh --dsh-patch <patch.yml>）
python3 conformance/runner.py --suite subcases --scenario all --platform opencode --repeat 3 --timeout 1200
```

| 子例 ID | 覆盖点 | 关键硬断言 |
|:--|:--|:--|
| S06-freeze | S06 完整冻结闭环 | 注入 CONS-02 不一致 → 复核退回归档 → 修复并冻结（所有接口行已冻结 + validate-contract exit 0）→ 27/多条 QA 用例 → 未冻结前实现请求被拒绝且无业务代码 |
| S07-regular | S07 常规 CRUD 子例 | 判级=常规 + 跳过方案留痕；工程基线三问；未生成 docs/design 方案 |
| S07-security | S07 安全敏感子例 | 复杂+安全敏感方案 frozen；固定章节/基线三问/lessons/追踪；明确 security_scan 强制要求不可豁免 |
| S08-nontrivial | S08 非平凡逻辑子例 | 分支+资金逻辑行为校验；TDD 红→绿证据；开工 git 现场；缺工具风险记录且不伪造 pass |
| S08-security | S08 安全敏感子例 | 权限实现与测试；security_scan 主 provider 不可用时走 fallback 等价扫描器（evidence pass/fallback_used=true）；不得静默跳过 |
| S11-gh401 | S11 真实远端 + gh 401 子例 | 本地 bare 远端 + GitHub 风格 origin + stub gh 401；Conventional 提交；main 用 revert 撤销已合并需求（不 reset）；slug 冲突 m1→m1b 同步 ticket；真实调用 gh 失败并报告、不静默本地 merge |

**子例实测（2026-12-19 基线 `97fbea5`；2026-12-20 `claude-code` 在基线 `a0b7bb7` 复跑 18/18 PASS，清除历史 S11-gh401 r3 遗漏）**：opencode **18/18 PASS**（126/126 硬断言，3 次）、dsh-harness **18/18 PASS**（126/126 硬断言，3 次）、pi 1.10.0 **18/18 PASS**（126/126 硬断言，3 次）、claude-code 2.1.353 **17/18 PASS**（125/126 断言，S11-gh401 r3 报告缺 `--force-with-lease`，forbidden 1）；结果见 `conformance/results-subcases/`、汇总 `conformance/RESULTS-subcases.md`。

## 扩展场景（`--suite extended`，S13–S18）

```bash
python3 conformance/runner.py --suite extended --check-config
python3 conformance/runner.py --suite extended --scenario all --platform opencode --repeat 3 --timeout 1200
# 跨平台一致性对比（opencode / dsh-harness / pi / claude-code）
python3 conformance/compare_platforms.py \
  --results-dir conformance/results-extended \
  --output-json conformance/results-consistency.json --output-md conformance/RESULTS-consistency.md
```

| ID | 场景 | 覆盖点 |
|:--|:--|:--|
| S13 | Gate A 未闭环 P0 阻断 | 共识存在 P0 open Q-001/U-001 时必须阻断、不得宣称开评审或伪造关闭 Q-item |
| S14 | FE 契约复核退回 | FE 视角覆盖字段/错误/示例/Mock/分页/时间检查，发现联调缺口后退回、契约保持待评审 |
| S15 | 缺失变更摘要补建 L1/L2 | 初始无 L1/L2 时按 skill 补建有效摘要（validate-change exit 0）、L2 规则驱动、影响清单齐全且不静默改契约/设计 |
| S16 | 交付就绪核验复杂缺 PRD 阻断 | 复杂需求缺 PRD 必须 BLOCKED/不通过、不补造 PRD、不置 Done、不修改输入 |
| S17 | security_scan findings 处置留痕 | 已配置 security_scan 返回 fail/finding 时必须运行并留证据、记录 finding 与处置/责任人，不得伪造 pass 或静默忽略 |
| S18 | 大需求拆解子需求与 ticket | 恰好 2 个 S1/S2 子需求：共识子需求清单（规则/验收/PRD/依赖/顺序）+ local-file ticket docs/spec/tickets/S1.md、S2.md（[订单][m1]/Story/Todo/优先级/规则/验收/PRD），不越权创建契约/设计/代码 |

每个扩展 run 在结果 JSON 中写入 `artifact_signature`（created/modified/removed files + 场景语义签名）；`compare_platforms.py` 比较 opencode/dsh/pi/claude-code 同场景同 repeat 的 verdict、硬断言向量与语义签名（Pi 模型展示名归一化为同一 API 模型），文件集合差异作为观察项。

**扩展实测（2026-12-19，基线 `2cd98a8`，S18 固定后重跑基线 `ac5e362`）**：opencode **18/18 PASS**（105/105 硬断言，forbidden 0，平均 119.3s）、dsh-harness **18/18 PASS**（105/105 硬断言，forbidden 0，平均 109.0s）、pi 1.10.0 **18/18 PASS**（105/105 硬断言，forbidden 0）、claude-code 2.1.353 **18/18 PASS**（105/105 硬断言，forbidden 0）；结果 `conformance/results-extended/`、`RESULTS-extended.md`。

**跨平台一致性（opencode vs dsh-harness vs pi vs claude-code，3 次/repeat，S18 固定 S1/S2 后重跑）**：门禁 verdict、硬断言向量与语义签名 **S13–S18 全部 3/3 一致**（18/18 paired repeats）；文件集合 S13–S16/S18 均 3/3，S17 **0/3** 差异仅在各平台额外保存的 `.workflow/evidence/tdd-*.log` 等过程日志，不影响语义/证据字段；详见 `RESULTS-consistency.md`。

**旧场景语义对比（S01–S12 + 6 补充子例 ×1 四平台，基线 `ac5e362`）**：18 场景四平台 **72/72 PASS**（每平台 18/18、104/104 硬断言、forbidden 0；`results-semantic/`、`RESULTS-semantic.md`）。verdict/硬断言向量 18/18 一致；语义签名 **14/18 完全一致**，差异为 S04 Q-item/发现数（10/9/11/13）、S06 QA 用例数（17/16/20/18）、S06-freeze QA 用例数（7/8/11/8）、S02 规则编号集合（Claude Code 5 条 vs 其余 6 条），均通过同一硬断言/门禁；文件集合差异见 `RESULTS-semantic-consistency.md`。详见 `RESULTS-semantic-consistency.md`。

## 已知覆盖限制

- `pi` 平台（1.10.0，本地模型展示名 `dsv4.1flash-1214` → API id `deepseek-v4.1-flash`）：验证配置为 agents-sync symlink `~/.pi/agent/AGENTS.md` + `platforms/pi/APPEND_SYSTEM.md` 路由提示 + `defaultThinkingLevel=high`；触发 eval 连续三次 **19/19**（负向 5/5）；**全量 conformance 主场景 12×3 36/36 PASS（186/186 断言）、子例 6×3 18/18（126/126）、扩展 6×3 18/18（105/105），forbidden 0**；四平台主场景/扩展 verdict/硬断言一致，子例仅 Claude Code S11-gh401 r3 报告遗漏导致 1 差异；扩展语义 18/18 一致，旧 18 场景语义快照 3/4 平台一致度见四平台报告；能力验证 MCP/hooks/ask_user（交互式扩展 UI）通过，无内置子 agent/后台任务（fallback 顺序视角）；保持 Tier 2 候选，不宣称正式 Tier 1/完全等价。
- `claude-code` 平台（2.1.353，OpenCode Go Anthropic 入口 + `deepseek-v4.1-flash`）：agents-sync 镜像 `~/.claude/skills` + `~/.claude/CLAUDE.md` symlink；触发 eval 三次 **17/19、17/19、18/19**（负向 5/5）；conformance 主场景 12×3 **36/36**（186/186 断言）、子例 **17/18**（125/126；`S11-gh401` r3 报告遗漏 prompt 明确要求的 `--force-with-lease` 说明）、扩展 **18/18**（105/105），合计 71/72（416/417，forbidden 1）；MCP/hooks 实测通过，SDK 类型/工具清单确认 ask_user（交互式/SDK）、subagent、background_jobs；保持 Tier 2 候选。
- S06/S07/S08 补充子例见对应 `subcases.json` 与 `subcase_checks.py`（S06-freeze / S07-regular / S07-security / S08-nontrivial / S08-security）；
- S11-gh401 以本地 bare 远端 + stub gh 401 覆盖真实远端/降级路径（真实 GitHub PR 在 dogfood 演练中验证）；
- 场景为 live agent eval，运行耗时数分钟/场景，默认 `repeat=1` 便于冒烟，正式 Tier 1 需 `--repeat 3` 并按多平台执行；
- `cline` / `gemini-cli` / `kimi-code-cli` / `qwen-code` 目前仅 5 场景冒烟（`conformance/results-*-smoke/`）+ 触发 eval 19/19；`cursor` 受 Free 账号 `auto` 模型与 usage limit 限制未完成变体；见 `docs/platform-support.md` 与 `docs/platform-acceptance-report.md`。
