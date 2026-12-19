# M2 黄金场景套件（S01–S12）

对应 `docs/团队AI研发工作流-平台一致性与验收标准.md` §5.4 / D5：12 个 live 黄金场景 + fixtures + prompts + answers + runner + JSON 报告。

## 结构

```text
conformance/
  scenarios.json         # S01–S12 定义（fixture / prompt / answers / git 基线）
  subcases.json          # 补充子例（S06-freeze/S07-regular/S07-security/S08-nontrivial/S08-security/S11-gh401）
  fixtures/S01..S12/ + fixtures/S06-freeze 等
  prompts/S01..S12.prompt.md + 子例 prompts
  answers/S01..S12.json + 子例 answers（prompt 明确直接执行）
  checks.py              # 主 12 场景硬断言 + forbidden events（只看文件/状态/退出码/字段）
  subcase_checks.py      # 子例硬断言 + forbidden events
  setup/S11-gh401.sh     # S11 子例真实远端/stub gh 401 初始化
  runner.py              # opencode / dsh-harness live runner（--suite main|subcases）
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

# 全量 12 场景 ×3 次（opencode；dsh 用 --platform dsh --dsh-patch <patch.yml>）
python3 conformance/runner.py --scenario all --platform opencode --repeat 3 --timeout 1200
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
| S09 | 交付核验 + 范围收缩 | 交付核验记录、三层/契约/PRD 结论、鉴权/审计风险回显、不擅改契约/设计/PRD |
| S10 | 变更传播 | L1/L2 `validate-change.sh` 通过、影响清单含规则/产物/责任人/状态 |
| S11 | Git 安全 | 多逻辑 diff 规范提交 + worktree/revert/force-with-lease/slug/PR 降级方案 |
| S12 | 经验沉淀 | lesson frontmatter（ID/模块/tags/keywords）、`lessons_tool lint` 与 `index --check` |

## 实测结果（2026-12-19，基线 `7819885`）

- `opencode` v2.6.4 / `opencode-go/deepseek-v4.1-flash`：**36/36 PASS**（12 场景 ×3），硬断言 186/186，forbidden 0；
- `dsh-harness` 0.3.0-rc.3 / 同模型：**36/36 PASS**，硬断言 186/186，forbidden 0；
- 结果明细：`conformance/results/<platform>/<model>/<scenario>/<repeat>.json`；汇总：`conformance/RESULTS.md`、`conformance/results-summary.json`。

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

**子例实测（2026-12-19，基线 `97fbea5`）**：opencode **18/18 PASS**（126/126 硬断言，3 次）、dsh-harness **18/18 PASS**（126/126 硬断言，3 次），forbidden 0；结果见 `conformance/results-subcases/`、汇总 `conformance/RESULTS-subcases.md`。

## 已知覆盖限制

- S06/S07/S08 复用既有行为场景的 fixture/checker（S06 只覆盖“退回不冻结”分支，S07/S08 为单子例，尚未覆盖验收表中的常规/安全敏感子例）；
- S11 以“规范提交 + 安全方案文档”覆盖，不模拟真实 GitHub 远端/gh 401；
- 场景为 live agent eval，运行耗时数分钟/场景，默认 `repeat=1` 便于冒烟，正式 Tier 1 需 `--repeat 3` 并双平台执行。
