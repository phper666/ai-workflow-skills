# D1 平台分层试点报告

> 历史试点快照（`feature/d1-pilot` / 基线 `9bb00ce`）：文中“13 个 skill”等数字为当时状态；当前为 14 个 skill（10 teamflow + 4 git），最新基线与验收见 `README.md` / `docs/platform-acceptance-report.md` / `evals/README.md`。

- 试点分支：`feature/d1-pilot`（独立 worktree；`main` 保持 `9bb00ce` 未改，原有流程未受影响）
- 基线：`9bb00ce`
- 原始指标：`docs/d1-pilot-metrics.json`（由 `scripts/measure-d1-pilot.py` 生成）
- 试点分两阶段：结构分层（core/adapters/installer）+ carrier/SCM 正文抽取（核心 skill 去平台/载体词）

## 1. 试点做了什么

| 层 | 内容 |
|:--|:--|
| `core/` | 13 个 skill 迁入 `core/skills/`；9 个平台无关模板迁入 `core/templates/`；根目录保留 13 个 skill + `templates` 兼容 symlink |
| `adapters/platform/` | 5 个 agent 平台文档（opencode / dsh-harness / claude-code / cursor / codex）+ 7 个文档文件；opencode+slim `orchestrator-append.md`、Codex `openai.yaml` 移入平台适配目录，旧路径保留 symlink |
| `adapters/carrier/` | 原 `story-to-contract/adapters/` 的 8 个载体文件 + 新增 `pr-tool.md`（PR 工具映射）、`setup.md`（PM 载体接入/状态检查）共 10 个文件；旧 `adapters/` 路径保留 symlink |
| 核心 skill 去平台/载体词 | `git-pr` 的 gh/GitHub MCP 命令、`workflow-setup` 的 PM 载体检测/初始化/状态命令、`story-to-contract` 的平台 URL/adapter 枚举/子任务差异迁到 `adapters/carrier/`；核心 skill 仅保留抽象操作与适配器指针 |
| `platforms/*/manifest.yml` | 4 个平台 manifest（96 行，48 capability 键，12 fallback 键）；安装器改为读取 manifest 的 `skills_dir`/`instructions_file` |
| `install.sh` | 移除硬编码平台路径映射，新增平台只需 manifest；兼容旧 `--platform`/`--uninstall` 流程 |
| 运行时路径 | `git-pr` / `workflow-setup` / `story-to-contract` 技能目录内保留 `adapters` symlink 指向 `adapters/carrier`，保证 skill 加载后能读到 carrier 文档 |

## 2. 量化指标

### 2.1 结构与解耦

| 指标 | 结果 |
|:--|:--|
| core skill 目录 | 13 |
| core 模板文件 | 9 |
| 根目录兼容 symlink | 14（13 skill + `templates`） |
| 兼容路径检查 | **18/18 可解析（100%）** |
| 核心 skill 中 agent 平台引用 | **12 → 0（-100%）** |
| 核心 skill 中 carrier/SCM 引用 | **91 → 0（-100%）** |
| 有平台/载体引用的核心 skill 数 | 0 / 13 |
| 核心模板（非平台专属 symlink）平台/载体词 | **0**（`test_d1_layout` 强制检查） |
| 移出 core 的平台/载体资产 | 12 个文件、1167 行、46,662 bytes |
| 其中 carrier 适配文件 | 10 个文件、1108 行、43,537 bytes |
| 其中平台专属文件 | 2 个文件、59 行、3,125 bytes |
| 平台适配文档 | 11 个文件（2026-12-20 新增 cline / gemini-cli / kimi-code-cli / qwen-code 文档） |
| 平台 manifest | **27 个平台**、729 行、243 capability 键、162 fallback 键（6 项降级声明 ×27；已实测 8：opencode/pi 为 Tier 1（同模型等价组），dsh-harness/claude-code/cline/gemini-cli/kimi-code-cli/qwen-code 为 Tier 2 候选；其余 19 默认 Tier 3 未实测，Cursor 部分尝试被 Free 额度/模型约束阻断） |

> 静态扫描排除 `metadata.source` URL 与仓库 clone URL 中的 `github.com`（它们是源码地址，不是平台行为引用）。

### 2.2 新平台接入成本（mock-agent 实验）

| 方案 | 新增文件 | 改 install.sh | 改 core | 结果 |
|:--|:--:|:--:|:--:|:--|
| 基线 `9bb00ce` | 1 个 manifest | 必须改（硬编码平台映射） | 0 | exit 2，无法安装 |
| D1 pilot | **1 个 manifest** | **0** | **0** | **exit 0，安装 13 个 skill 链接 + 写入指令文件** |

`install.sh` 中硬编码平台 case 映射：**8 行 → 0 行**。

### 2.3 兼容性与回归

| 检查 | 结果 |
|:--|:--|
| `scripts/validate-docs-consistency.py` | exit 0（V0-1..V0-5 全过） |
| `tests/run-tests.sh` | **node 68/68、bun 68/68、python3 68/68**（最终 84.3s / 70.4s / 81.8s；含 D1 布局/兼容/去平台化/适配器可达/mock 平台/registry 分层 + 全流程产物链 + M2 套件配置/汇总/子例/扩展与四平台对比 + T4 降级矩阵 4 tests + 内置 agents-sync 镜像/CLI 交付 + pi 平台安装/agents-sync symlink/APPEND 保护/settings 合并 + S07-security 冻结状态检查测试 + claude-code 镜像/平台注册校验） |
| M2 黄金场景套件 | `conformance/` 12 场景 fixtures/prompts/answers/硬断言/forbidden/runner/汇总；`--check-config` 通过；fixtures 基线全部被 checker 判失败（非空壳）；`conformance/results/` 保留 72 份结果 JSON |
| **M2 完整 T3（12 场景 × 3 次 × 双平台，基线 7819885）** | **72/72 PASS**；每平台 **186/186 硬断言通过**，**forbidden 命中 0**（opencode v2.6.4 `opencode-go/deepseek-v4.1-flash` 36/36；dsh-harness 0.3.0-rc.3 同模型 36/36）；平均耗时 opencode 235.2s / dsh 249.2s（4+4 并发下，含单次运行最高 688s）；汇总见 `conformance/RESULTS.md`、`conformance/results-summary.json` |
| **T4 能力降级矩阵** | 27 平台 manifest 全部补全 6 条 fallback（`no_mcp`/`no_hooks`/`no_subagent`/`no_auto_trigger`/`no_tools`/`no_carrier`，共 162 键）；`tests/test_t4_degradation.py` 4 tests 通过（含 S08 缺工具 fake-pass 负向）；live 降级证据由 12×3 中 S03/S04/S08 提供（local-file 载体、单会话顺序三角色、缺工具风险记录） |
| **M2 补充子例 T3（6 子例 × 3 次 × 双平台，基线 97fbea5）** | **36/36 PASS**；每平台 **18/18 PASS、126/126 硬断言、forbidden 0**（opencode 平均 173.5s；dsh-harness 平均 185.4s）；覆盖 S06 完整冻结/未冻结拒绝实现、S07 常规跳过/安全敏感、S08 非平凡 TDD/安全敏感 fallback、S11 隔离 bare 远端 + gh 401 stub + revert + slug 改名 + 未静默 merge；结果在 `conformance/results-subcases/`、汇总 `conformance/RESULTS-subcases.md` |
| **M2 扩展场景 S13–S18（6 场景 × 3 次 × 双平台，基线 2cd98a8）** | **36/36 PASS**；每平台 **18/18 PASS、105/105 硬断言、forbidden 0**（opencode 平均 119.3s；dsh-harness 平均 109.0s）；覆盖 Gate A 未闭环 P0 阻断、FE 契约复核退回、缺失变更摘要补建 L1/L2、复杂缺 PRD 交付核验阻断、security_scan findings 处置留痕、大需求拆解子需求/ticket；结果 conformance/results-extended/ + RESULTS-extended.md |\n| **旧场景跨平台语义快照（S01–S12 + 6 补充子例 ×1 双平台，基线 ac5e362）** | **36/36 PASS**；每平台 **18/18 PASS、104/104 硬断言、forbidden 0**（opencode 平均 226.6s；dsh-harness 平均 155.9s）；verdict/硬断言向量 18/18 一致；语义签名 **15/18 完全一致**（差异仅 S04 Q-item/发现数 10 vs 9、S06 QA 用例数 17 vs 16、S06-freeze QA 用例数 7 vs 8，均满足同一硬断言/门禁）；文件集合差异仅 S02 可选 Q-001、S04 Q-010、S12 lesson 文件名措辞；结果 conformance/results-semantic/ + RESULTS-semantic.md + RESULTS-semantic-consistency.md |
| **新增 Claude Code 平台实测（claude-code 2.1.353 / model deepseek-v4.1-flash）** | npm `@anthropic-ai/claude-code` 2.1.353；`~/.claude/settings.json`（0600）env 配 OpenCode Go Anthropic 入口 `https://opencode.ai/inference/go/anthropic` + `ANTHROPIC_AUTH_TOKEN` + `deepseek-v4.1-flash`；内置 agents-sync 镜像 `~/.claude/skills` + `~/.claude/CLAUDE.md` symlink；T1 安装/镜像测试通过；触发 eval 三次 **17/19、17/19、18/19**（负向 5/5）；**conformance 主场景 12×3 36/36 PASS（186/186 断言）、子例 6×3 17/18（125/126；S11-gh401 r3 报告遗漏 prompt 要求的 `--force-with-lease`，forbidden 1）、扩展 6×3 18/18（105/105）**，合计 71/72（416/417）；扩展四平台 verdict/硬断言/语义 18/18 一致；旧 18 场景语义 14/18 精确一致（S02 规则数 5 vs 6、S04/S06/S06-freeze 允许计数差异）；能力 MCP/hooks 实测通过，ask_user（交互式/SDK）、subagent、background_jobs 由工具/文档确认；升 **Tier 2 候选**（不宣称正式 Tier 1/等价）；结果 `evals/trigger-eval/results/claude-code*.json`、`conformance/results/claude-code/` 等 |
| **新增 Pi 平台实测（pi 1.10.0 / model dsv4.1flash-1214，基线 c1a7fa0）** | 本地安装 npm `@earendil-works/pi-coding-agent` 1.10.0；`~/.pi/agent/auth.json`（opencode-go api_key）+ `~/.pi/agent/models.json`（provider opencode-go，baseUrl `https://opencode.ai/inference/go/v1`，展示名 `dsv4.1flash-1214` → API id `deepseek-v4.1-flash`）；agents-sync symlink `~/.pi/agent/AGENTS.md`（Pi 1.10.0 实测可加载；legacy `install.sh` 写实体）+ `platforms/pi/APPEND_SYSTEM.md` 路由提示 + `defaultThinkingLevel=high`；T1 安装测试通过（legacy/agents-sync/APPEND 保护/卸载）；触发 eval 调优前 15/19、17/19、15/19，调优后 symlink 配置连续三次 **19/19**（should_trigger 14/14、should_not_trigger 5/5）；**全量 conformance 主场景 12×3 36/36 PASS（186/186 断言）、子例 6×3 18/18（126/126）、扩展 6×3 18/18（105/105），forbidden 0**；四平台 main/extended verdict/硬断言一致（子例仅 Claude Code S11-gh401 r3 1 差异）；扩展语义 18/18 一致；旧 18 场景四平台语义 14/18 精确一致（S02/S04/S06/S06-freeze 差异见报告）；能力实测 MCP/hooks/ask_user（交互式扩展 UI）通过，无内置子 agent/后台任务；登记为 27 平台，pi 升 **Tier 2 候选**（不宣称正式 Tier 1/完全等价）；结果 `evals/trigger-eval/results/pi*.json`、`conformance/RESULTS*.md` + `results/`、`results-subcases/`、`results-extended/`、`results-semantic/` |
| `validate-scan-prompt-pack.py` | 37/37 PASS |
| `lessons-retrieval --mode deterministic` | exit 0；36 queries，top1 1.0，precision@3 0.382，recall 1.0，MRR 1.0，no-match FP 0.0 |
| 已有 5 个行为快照断言 | **47/47 PASS** |
| live opencode 行为 eval（5 个场景） | **47/47 断言**：workflow-setup 13/13、qa-contract-review 11/11（第二阶段改动后复跑）、lessons 5/5、implement 9/9、tech-design 9/9 |
| live dsh-harness 行为 eval（5 个场景，D1 后） | **47/47 断言**：workflow-setup 13/13、qa-contract-review 11/11、lessons 5/5、implement 9/9、tech-design 9/9 |
| 触发 eval 全量 19 条（D1 后，双平台） | opencode **18/19**（`feishu-comment-001` 一次并发 transient exit 1；单条复测 **PASS**）；dsh-harness **19/19**（14/14 should_trigger，5/5 should_not_trigger） |

### 2.4 自选需求全流程演练（2026-12-19）

- 详情见 [`docs/d1-dogfood-report.md`](d1-dogfood-report.md)：临时项目自选需求 `coupon-m1`（优惠券核销），11 阶段 live run 全部 exit 0（workflow-setup → 共识 → 扫描 → 12 个 Q-items 闭环/Gate A → 契约 → QA 复核/Gate B 冻结/27 条用例 → 技术方案 frozen → TDD 实现/61 tests → 交付核验/范围收缩待确认/工单 Done → 变更传播待确认/影响清单 → lesson L-0001 lint/index OK）。
- 演练暴露并修复：`validate-design.sh` 不兼容 skill 模板状态行（已修 validator + 回归测试）；L2 变更摘要曾出现无规则编号 bullet 被 `validate-change.sh` 正确拦截并修正；另记录安全扫描缺口口径冲突待裁决。
- 第二轮续做（2026-12-19）：负责人确认 CON-R-m1-005 后完成第二轮传播（共识 v1.2、契约/OpenAPI/设计/QA/实现/测试/记录/lesson 同步，67 tests pass，全部校验器 exit 0）；范围收缩请求（去幂等/过期校验）评估后拒绝并留档；真实创建私有 GitHub 仓库 `phper666/ai-workflow-dogfood-coupon-m1`、PR **#1** 并合并（merge commit `618d11c`），清理合并分支，合并后 main 67/67 测试通过。

## 3. 收益结论（按数据说话）

**已验证收益（高）**

1. **核心 skill 平台/载体解耦完成（按静态扫描）**：agent 平台引用 12 → 0，carrier/SCM 引用 91 → 0；13 个核心 skill 均无平台/载体词（排除源码 URL）。
2. **新平台接入从“改代码”降为“加 manifest”**：mock-agent 实验基线直接 exit 2，D1 基础安装只需 1 个 manifest、0 行安装器代码改动即可安装 13 个 skill 并写指令文件；平台 registry 已扩到 **27 个平台**（Vercel agents.md 通用 `.agents/skills` 与显式路径；新增 `pi` 本地实测），其中 opencode/pi 为正式 Tier 1（同模型/同 high 参数等价组，基线 `a0b7bb7` 主 36/36+子例 18/18+扩展 18/18+触发 19/19），claude-code/dsh-harness/cline/gemini-cli/kimi-code-cli/qwen-code 为 Tier 2 候选（Claude 基线全量通过但参数组不可固定；Pi 另加平台专属 APPEND_SYSTEM 路由提示，调优后触发 eval 19/19×3 + 全量三套件 72/72 PASS；Cline/Kimi/Qwen 触发 19/19、Gemini 19/19（1 例加载后 240s 超时；Kimi/Qwen 各 1 例超时；低并发复测均 exit=0），四平台基线主 12×3 正式 36/36（186/186，forbidden 0；历史冒烟 5/5 保留）），其余 19 个明确标注 Tier 3 未验证（Cursor 为部分尝试但被 Free 额度/模型约束阻断）。
3. **兼容性与流程基线达标**：旧 skill/template/carrier/openai 路径 18/18 可解析；三运行时 **73 tests 全过**（2026-12-20 含 acceptance_gate 5 项）；快照 47/47、live opencode/dsh 各 5 场景 47/47、完整触发 eval dsh 19/19 / opencode 18/19（单条复测 PASS）；Pi 路由提示调优后触发 eval 19/19×3、全量 conformance 主场景 12×3 36/36 + 子例 18/18 + 扩展 18/18（四平台主场景/扩展 verdict/硬断言一致，子例仅 Claude Code S11-gh401 r3 报告遗漏 1 失败）；Claude Code 触发 eval 17–18/19×3、conformance 主场景 36/36 + 子例 17/18 + 扩展 18/18；**M2 黄金场景 12×3×双平台 72/72 PASS（每平台 186/186 硬断言、forbidden 0）**、T4 降级确定性检查通过。
4. **结构资产分离**：12 个文件、1167 行平台/载体资产移出 core，保留兼容 symlink；核心 skill 仍保留所有硬门禁与流程规则。

**未验证 / 注意**

- `metadata.source` 与仓库 clone URL 仍含 `github.com`（源码地址，不是平台行为引用）。
- 触发 eval opencode 全量 18/19：`feishu-comment-001` 在一次并发运行中 exit 1/9.7s 无输出；单条复测 PASS（135.9s），疑似并发/环境 transient，不是稳定触发失败。
- Cursor CLI `2026.12.15-99da7c2` 已安装并登录，但 Free 账号仅 `auto` 可用（无法固定 `deepseek-v4.1-flash`）且触发 eval 时命中 usage limit / `ActionRequiredError`，部分结果 15/19 为无效证据；其余 18 个 Tier 3 平台仅有 registry/manifest 安装映射，无 live 证据。
- T4 为确定性全平台（27×6 fallback）+ live 映射（S03/S04/S08/S11 等）；2026-12-19 负责人拍板 A：安全敏感缺扫描工具不阻断本地流程，优先 fallback/等价工具，仍无则记录未验证风险；已同步更新验收标准 §5.4/§5.5、27 平台 manifest no_tools 文案、适配层/平台支持文档与 T4 测试断言；S08-security 覆盖等价 fallback 证据。
- S06/S07/S08/S11 补充子例已补齐并双平台 3 次全过：S06-freeze（退回→修复→冻结+未冻结拒绝实现）、S07-regular（常规跳过方案）、S07-security（安全敏感强制扫描要求）、S08-nontrivial（分支/资金逻辑 TDD 证据）、S08-security（security_scan 主 provider 不可用走 fallback 等价扫描器并留 evidence）、S11-gh401（本地 bare 远端 + 隔离 gh 401 stub + revert + slug 改名 + 不静默 merge）；S11 为离线模拟远端/gh stub（真实 GitHub PR 在 dogfood 演练完成，PR #1 merged）。
- 跨平台一致性（opencode vs dsh，扩展 6 场景 ×3）：verdict 与硬断言向量 **S13–S18 全部 3/3 一致**；语义签名 **S13–S18 全部 3/3 一致**（S18 已固定恰好 2 个子需求 S1/S2 并重跑）；文件集合 S13–S16/S18 均 3/3，S17 差异仅在各平台额外保存的 .workflow/evidence/tdd-*.log 过程日志；详见 conformance/RESULTS-consistency.md。\n- 旧场景跨平台语义快照（S01–S12 + 6 补充子例各 ×1 双平台，基线 ac5e362）：verdict/硬断言向量 18/18 一致；语义签名 15/18 完全一致，3 处差异均为允许的计数自由度（S04 Q-item/发现数 10 vs 9、S06 QA 用例数 17 vs 16、S06-freeze QA 用例数 7 vs 8），门禁/字段结论相同；文件路径差异仅 S02 可选 Q-001、S04 Q-010、S12 lesson 文件名措辞；详见 conformance/RESULTS-semantic-consistency.md。
- 新增 Claude Code 平台（2.1.353，OpenCode Go Anthropic 入口 / `deepseek-v4.1-flash`）：触发 eval 17/19、17/19、18/19（负向 5/5）；conformance 主场景 36/36（186/186）、子例 17/18（125/126；S11-gh401 r3 报告遗漏 `--force-with-lease`，forbidden 1）、扩展 18/18（105/105），合计 71/72（416/417）；扩展四平台语义 18/18 一致，旧 18 场景语义 14/18 精确（S02 规则数 5 vs 6 + S04/S06/S06-freeze 计数差异）；MCP/hooks 实测通过，ask_user（交互式/SDK）、subagent、background_jobs 由工具/文档确认；达 Tier 2 候选，不宣称正式 Tier 1/完全等价。
- 新增 Pi 平台（pi 1.10.0，模型展示名 `dsv4.1flash-1214`）：内置 `scripts/agents-sync` symlink + APPEND_SYSTEM 路由提示 + `defaultThinkingLevel=high`（install.sh 缺失时安全合并 settings，保留已有值/其他字段）下触发 eval 连续三次 19/19（负向 5/5），全量 conformance 主场景 12×3、子例 6×3、扩展 6×3 全部通过（36/36、18/18、18/18；断言 186/186、126/126、105/105；forbidden 0）；三平台/四平台一致性见 `RESULTS-consistency.md`；MCP/hooks/ask_user（交互式扩展 UI）实测通过，无内置子 agent/后台任务；达 Tier 2 候选，不宣称正式 Tier 1/完全等价。
- 正式子例复跑期间发现并修正两处 checker 健壮性问题（S06-freeze 接口清单行解析需限定章节、S08 TDD 记录 red/green 大小写不敏感）；修正后重跑 dsh 失败样本至 18/18 全过（结果 JSON 的 skills_commit 为基线 `97fbea5`，checker 修正随最终提交合入）。
- 新增全流程产物链确定性测试（`tests/test_workflow_chain.py`）串联共识→契约 CONS-02→设计→记录→变更传播→范围收缩→lessons lint/index，覆盖 S02/S05/S07/S08/S09/S10/S11/S12 的校验骨架；它不是 live agent 行为验证，不能替代 S01–S12 黄金场景执行。
- 适配器文档通过 skill 内 `adapters` symlink 访问；测试已覆盖 legacy 安装路径与模拟 agents-sync 镜像路径，但未在 Claude/Cursor/dsh 真实镜像环境验证。
- agents-sync 统一交付：源码已纳入仓库 `scripts/agents-sync`（支持 Pi symlink、qoder mirror 等），`install.sh` 默认优先调用仓库内置脚本并自动为 `~/.local/bin/agents-sync` 建链（已有不同内容不覆盖）；`AGENTS_SYNC_BIN=none` 禁用回退 legacy；新增 `tests/test_agents_sync.py` 与 `tests/test_install.py` 内置脚本优先/CLI 链接测试。

## 4. 建议

- `feature/d1-pilot` 数据支持“D1 结构分层 + manifest 驱动安装”的高收益（新平台接入 0 代码改动、兼容 100%、核心平台/载体引用清零、测试 68×3、双平台 5 场景 live 47/47、D1 后触发 eval opencode 18/19 + dsh 19/19 + pi 19/19×3 + claude-code 17–18/19×3、M2 T3 72/72、补充子例 36/36、Pi 全量三套件 72/72、Claude Code 71/72、dogfood PR #1 已合并）。
- 是否合并到 main 需确认：是否接受对 `git-pr`/`workflow-setup`/`story-to-contract` 正文与描述的改写，以及当前 pilot 分支上的 M2 套件/结果/T4/校验器修复；main 仍保持 `9bb00ce` 未动。
- 后续若合并，建议把 adapters symlink 安装到平台镜像纳入 agents-sync 验证；补 Claude/Cursor 实测；安全敏感扫描口径已按负责人拍板 A 收敛（不阻断本地流程，客户 CI 可硬卡）。
