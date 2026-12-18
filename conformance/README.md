# M2 黄金场景套件（S01–S12）

对应 `docs/团队AI研发工作流-平台一致性与验收标准.md` §5.4 / D5：12 个 live 黄金场景 + fixtures + prompts + answers + runner + JSON 报告。

## 结构

```text
conformance/
  scenarios.json         # S01–S12 定义（fixture / prompt / answers / git 基线）
  fixtures/S01..S12/     # 固定项目 fixture
  prompts/S01..S12.prompt.md
  answers/S01..S12.json  # 非交互默认回答策略（本套件 prompt 明确直接执行）
  checks.py              # 12 组硬断言 + forbidden events（只看文件/状态/退出码/字段）
  runner.py              # opencode / dsh-harness live runner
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

## 已知覆盖限制

- S06/S07/S08 复用既有行为场景的 fixture/checker（S06 只覆盖“退回不冻结”分支，S07/S08 为单子例，尚未覆盖验收表中的常规/安全敏感子例）；
- S11 以“规范提交 + 安全方案文档”覆盖，不模拟真实 GitHub 远端/gh 401；
- 场景为 live agent eval，运行耗时数分钟/场景，默认 `repeat=1` 便于冒烟，正式 Tier 1 需 `--repeat 3` 并双平台执行。
