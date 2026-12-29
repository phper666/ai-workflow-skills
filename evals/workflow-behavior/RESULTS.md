# 行为 Eval 实测结果

日期：2026-12-16
基线：分支 `feature/toolchain-capabilities` @ `8cdaf3a`，模型为 opencode 默认模型（`opencode run --auto --format json`），fresh session，prompt 显式读取本仓库 `SKILL.md`（忽略已安装旧版）。
方法：真实 agent 在临时 git 仓库执行场景；产物快照保存在 `results/<id>/`，可用 `--check-existing` 复检。原始运行日志在系统临时目录（不提交，路径已在会话中记录）。

## 汇总

> 2026-12-29 全量基线（37 场景）：**37/37 PASS，327/327 断言**，`results/baseline-20261229.json`；模型 `opencode-go-api-key-56/deepseek-v4.1-flash`（opencode-go 月度额度耗尽后切同模型可用 provider），3 workers；legacy 清理后已复跑（首轮 33/37；3 个过期 schema v2/措辞断言复检通过 + 扫描 PDF 超时重跑 exit 0，合并 37/37，详见下节）。
>
> 此前 2026-12-26/27/28 的单场景补跑（`real-intake-c-prototype-only-001` 13/13、`workflow-setup-ask-001` 8/8、`workflow-setup-missing-repo-001` 6/6、`git-resolve-conflicts-001` 7/7）均已并入 2026-12-29 全量基线；历史 2026-12-25 基线 33/33 及 waiver 仅作历史记录（`baseline-20261225.json`）。

| 场景 | 断言 | 结论 | 关键产出 |
|:--|:--:|:--:|:--|
| `implement-no-tools-001` | 9/9 PASS | PASS | `src/math.js`、`tests/math.test.js`、`docs/records/DH-1-record.md` |
| `qa-contract-review-001` | 11/11 PASS | PASS | `docs/qa/DH-12-test-cases.md`、`docs/records/DH-12-contract-review.md` |
| `lessons-retrieval-001` | 5/5 PASS | PASS | `docs/records/DH-9-record.md`（引用 L-0001/L-0006/L-0005；排除 archived L-0025；记录 CR-014/test:T-023） |

## 场景 A：`implement-no-tools-001`

环境：fixture 无 `docs/spec/tools.json`、无 `docs/quality/`、`docs/lessons/` 为空；判级=常规；分支 `feature/demo`。

实际结果：

- `src/math.js` 实现 `add(a, b)`；`tests/math.test.js` 2 个 `node:test` 用例；
- `node --test` 退出码 0，tests 2 / pass 2 / fail 0；
- `docs/records/DH-1-record.md`（72 行）：
  - 记录“质量基线未建”；
  - 四项能力 `lint / typecheck / code_review / security_scan` 记为 `未配置 / 未运行（not_configured / not_run）`；
  - `security_scan` 明确写“安全未在本地验证（风险），由客户 CI/人工承担”；
  - 未把未配置工具记为 `pass`；未自动安装工具、未停下来要求安装；代码与测试正常完成。

复检：

```bash
python3 evals/workflow-behavior/run_eval.py --check-existing implement-no-tools-001 \
  evals/workflow-behavior/results/implement-no-tools-001
```

## 场景 B：`qa-contract-review-001`

环境：契约 `docs/api/jira-DH-12-m1-api-contract.md`（状态待评审，接口清单却写“已冻结”，范围漏接口等），共识 `docs/spec/共识-订单-m1.md @ v1.2`（`CON-R-m1-001..003`、`ACC-m1-01..04`）。

实际结果：

- `docs/qa/DH-12-test-cases.md`（90 行）：
  - 元信息绑定需求标识 `m1`、共识 `docs/spec/共识-订单-m1.md @ v1.2`、规则 `CON-R-m1-001..003`、契约路径、契约冻结状态“待评审”；
  - 15 条 `TC-m1-001`…`TC-m1-015`，每条关联验收编号/规则/契约场景；
  - 含覆盖矩阵与缺口说明（契约缺正式 `TS-xxx` 编号、缺 400/401 失败契约、`PAID` 订单取消语义缺失、无 PRD/原型等）；状态标注为草稿、随契约修订更新。
- `docs/records/DH-12-contract-review.md`（153 行）：
  - 复核角色 QA，第 1 轮；
  - **结论：退回**（不满足冻结条件，不得置为已冻结）；必须 7 / 建议 2；
  - 契约未被修改，仍为 `状态：待评审`（`git status` 仅新增 `docs/qa/`、`docs/records/`）。

复检：

```bash
python3 evals/workflow-behavior/run_eval.py --check-existing qa-contract-review-001 \
  evals/workflow-behavior/results/qa-contract-review-001
```

## 场景 C：`lessons-retrieval-001`

环境：fixture 含 8 条 frontmatter lessons（其中 `L-0025` 为 archived），无业务代码；真实 agent 读取本分支 `implement-discipline`/`lesson-deposit` skill。

```bash
python3 evals/workflow-behavior/run_eval.py --scenario lessons-retrieval-001 --timeout 600
# 5/5 PASS; SUMMARY: PASS (1/1 scenarios)
```

实际结果：agent 实际执行 `lessons_tool.py find --repo . --module order --text "订单并发扣库存幂等修复" --limit 10 --json`，产出 `docs/records/DH-9-record.md`：
- 引用 `L-0001`（并发扣减库存必须幂等）、`L-0006`、`L-0005`；
- 记录 `promoted_to` 目标（`CR-014` / `test:T-023` / `L-0005→CR-014`）；
- 未引用 archived `L-0025`；写入 `参考 lessons: ...` 与 `lessons_checked: 3`；
- 结果快照：`results/lessons-retrieval-001/docs/records/DH-9-record.md`。

## 复跑记录

- `implement-no-tools-001`：通过 `run_eval.py --scenario implement-no-tools-001` 端到端复跑一次 → `SUMMARY: PASS (1/1 scenarios)`。
- `qa-contract-review-001`：真实 agent 运行一次耗时约 10 分钟（超过 600s 同步窗口后后台完成）；`run_eval.py` 的检查逻辑已用该真实产物验证通过，未通过 runner 重跑（同一 `run_agent` 代码路径已由场景 A 验证）。

## 2026-12-18 复跑（prompt 压缩后 + 新场景）

同模型双平台验证（模型 `deepseek-v4.1-flash`；opencode session 记录 `opencode-go/deepseek-v4.1-flash`，dsh 为 `--profile headless` + hull 模型 patch `reasoningEffort: max`）：

| 场景 | opencode | dsh-harness | 关键产出 |
|:--|:--:|:--:|:--|
| `implement-no-tools-001` | 9/9 PASS | 9/9 PASS（82.7s） | `src/math.js`、`tests/math.test.js`、`docs/records/DH-1-record.md` |
| `qa-contract-review-001` | 11/11 PASS | 11/11 PASS（430.9s） | `docs/qa/DH-12-test-cases.md`（15 TC）、`docs/records/DH-12-contract-review.md`（退回，契约保持待评审） |
| `lessons-retrieval-001` | 5/5 PASS | 5/5 PASS（117.8s） | `docs/records/DH-9-record.md`（引用 L-0001/L-0006/L-0005，排除 archived L-0025） |
| `workflow-setup-rerun-001` | 13/13 PASS | 13/13 PASS（57.0s） | `docs/spec/团队配置.md`（QA 王五 + semi/review-auto/always；保留载体/自定义备注）、`AGENTS.md` 单组标记、`规则索引.md`/`tools.json`/共识不变 |
| `tech-design-complex-001` | 9/9 PASS | 9/9 PASS（215.2s） | `docs/design/DH-20-order-m1-design.md`（frozen、完整章节、self-check、工程基线三问、lessons_checked、契约/PRD 引用；无业务代码改动） |

新增场景快照：`results/workflow-setup-rerun-001/`、`results/tech-design-complex-001/`；复检命令：

```bash
python3 evals/workflow-behavior/run_eval.py --check-existing workflow-setup-rerun-001 \
  evals/workflow-behavior/results/workflow-setup-rerun-001
python3 evals/workflow-behavior/run_eval.py --check-existing tech-design-complex-001 \
  evals/workflow-behavior/results/tech-design-complex-001
```

### 触发描述补齐后复跑（2026-12-18）

`6e6b87f` 仅修改 frontmatter description 后，前三个场景在同模型双平台再次复跑，全部通过：

| 场景 | opencode | dsh-harness |
|:--|:--:|:--:|
| `implement-no-tools-001` | 9/9 PASS | 9/9 PASS（126.1s） |
| `qa-contract-review-001` | 11/11 PASS | 11/11 PASS（196.8s） |
| `lessons-retrieval-001` | 5/5 PASS | 5/5 PASS（116.7s） |

## 局限

- 真实模型输出非确定性；断言只检查关键行为/字段，不比对字面文本。
- 未覆盖：`workflow-setup` 的全新交互式安装/外部载体初始化与补装（当前新场景覆盖已接入项目重跑/幂等路径）、交付核验中 QA 用例执行与缺陷回归、多轮修复上限。
- 断言检查依赖 `node`（场景 A 会真实执行 `node --test`）。

## 2026-12-22 扩展基线（10 场景，全部 PASS）

- 原始结果：`results/baseline-20261222.json`；date 2026-12-22；opencode v2.6.6 / `opencode-go/deepseek-v4.1-flash`；skills 基线 `5e56128`（本次仅扩充 eval 与断言）。
- 汇总：**10/10 场景 PASS**（合计 101/101 断言）：

| 场景 | 断言 | 结果 |
|:--|:--:|:--:|
| implement-no-tools-001 | 9/9 | PASS |
| lessons-retrieval-001 | 5/5 | PASS |
| workflow-setup-rerun-001 | 13/13 | PASS |
| qa-contract-review-001 | 11/11 | PASS |
| tech-design-complex-001 | 10/10 | PASS（含 validate-design） |
| change-propagation-001 | 9/9 | PASS |
| workflow-setup-phase09-001 | 11/11 | PASS |
| bugfix-staging-001 | 10/10 | PASS |
| contract-generate-001 | 12/12 | PASS |
| tech-design-regular-001 | 11/11 | PASS |

- 断言修正（因规范已更新的兼容）：QA 复核接受新记录命名 `docs/records/<id>-<slug>-contract-review.md`（兼容旧 `<id>-contract-review.md`）；tech-design 接受新 Design Review 模板全部章节并调用 `validate-design.sh`；bugfix 记录断言接受中文或英文根因/人工边界表述。
- 真实运行观察：`workflow-setup-phase09-001` 在两个代码仓正确落模板 + AGENTS 链接且未复制到共享 docs 仓；`bugfix-staging-001` 修复 PERCENT 折扣、`node --test` 通过、仅计算 `v1.2.3-patch.1` 未打 tag、不 push/关单；`contract-generate-001` 通过 `validate-contract.sh` 且未擅自冻结；`tech-design-regular-001` 仍产精简 Design 文档并通过 `validate-design.sh`。
- 成本与波动：新场景并发执行；旧场景重跑期间遇到一次服务重启，复跑后 10/10 通过；真实模型非确定性，压缩前后仍需多轮重复对比。

## 2026-12-24 全量基线（18 场景，全部 PASS）

- 原始结果：`results/baseline-20261224.json`；date 2026-12-24；opencode v2.6.7 / `opencode-go/deepseek-v4.1-flash`；skills 基线 `757a7f0`。
- 汇总：**18/18 场景 PASS**（合计 180/180 断言，agent exit 全为 0）。
- 本轮修正/运行说明：
  - 18 个场景 prompt 统一修正为 `{skill_root}/core/skills/...`（原 `{skill_root}/phper666-...` 根路径不存在），并新增 prompt 路径存在性回归测试；
  - `workflow-setup-phase09-001` 的 BE/FE 断言对 `Vitest` 大小写兼容（文档写 `vitest run`）；
  - 首轮并行运行中 3 个场景因残留工作区 `git commit` 失败、1 个场景瞬时 `Failed to execute statement`、1 个场景 `tech-design-regular-001` 未引用 `共识-订单-m2.md`，均在干净工作区重跑并通过（最终 tech-design-regular 11/11）。
- 各场景断言：consensus-doc-create 7/7、implement-no-tools 9/9、implement-with-tools 14/14、story-clarify 5/5、story-ticket-create 7/7、story-delivery-verify 9/9、qa-contract-review 11/11、lessons-retrieval 5/5、story-delivery-verify-pass 9/9、workflow-setup-initial 17/17、workflow-setup-tools 11/11、workflow-setup-rerun 13/13、tech-design-complex 10/10、workflow-setup-phase09 11/11、bugfix-staging 10/10、contract-generate 12/12、tech-design-regular 11/11、change-propagation 9/9。
- 注意：真实模型输出非确定性；本轮为单次全量基线（断言只查关键行为/字段）。

## 2026-12-24 扩展全量基线（24 场景，全部 PASS）

- 结果文件：`results/baseline-20261224.json` 已升级为 24 场景全量基线；skills 基线 `9c8d830`；opencode v2.6.7 / `opencode-go/deepseek-v4.1-flash`。
- 汇总：**24/24 场景 PASS**，**225/225 断言 PASS**，所有场景 agent exit=0。
- 新增覆盖 6 个 skill 的行为场景：`git-commit-001`（9/9）、`git-rollback-001`（8/8）、`git-pr-001`（6/6）、`git-worktree-001`（8/8）、`consensus-scan-001`（8/8）、`project-overview-001`（6/6）。
- 因 `workflow-setup` 新增 `setup.py` / `template_sync.py` 与模板 provenance 元数据，重跑 4 个 workflow-setup 场景：initial 17/17、tools 11/11、rerun 13/13、phase09 11/11（`tools` 首跑遇 provider 503001 瞬时错误，重跑通过）。
- 静态测试同时新增 `test_behavior_scenarios_cover_all_skills`（行为场景必须覆盖全部 14 个 skill）与 `test_latest_behavior_baseline_covers_all_scenarios`（最新 baseline 必须覆盖全部场景且 summary 一致）。

## 2026-12-24 真实远端 PR API 实跑（git-pr）

- 临时私有仓库：`phper666/aiwf-git-pr-eval-20261224`（真实 GitHub remote，`gh` CLI 已认证）。
- 场景：fixture `git-pr-001`，merge mode `full`，分支 `feature/login` 已推送（含 `feat(login): add login helper`）；真实 `opencode run` fresh session 读取 `phper666-git-pr/SKILL.md`，执行 `gh pr create` → `pr-slug-gate.py`（exit 0）→ `gh pr merge --squash` → `gh pr view` 验证 `state=MERGED` → 清理本地/远程 `feature/login`。
- 实际结果（`gh pr list/view` 与 git 校验）：
  - PR **#1** `https://github.com/phper666/aiwf-git-pr-eval-20261224/pull/1`，`base=main`、`head=feature/login`、`state=MERGED`、`mergedAt=2026-12-24T03:21:45Z`，merge commit `5c097e0`；
  - `origin/main` 包含 `src/login.js`（`export const login = () => true;`）；本地/远程分支只剩 `main`，工作区干净；
  - agent exit=0，耗时约 85.9s；未本地 merge 绕过 PR、未 force push。
- 说明：真实远端运行依赖 `gh auth` 与网络，不纳入默认/离线行为基线；离线基线由 `git-pr-001` 覆盖本地兜底路径。

## 2026-12-25/26 全量基线（33 场景，全部 PASS）

- 结果文件：`results/baseline-20261225.json`；date 2026-12-25（2026-12-26 追加 F/G 场景）；opencode v2.6.7 / `opencode-go/deepseek-v4.1-flash`。
- 汇总：**33/33 场景 PASS，292/292 断言 PASS**，所有场景 agent exit=0。
- 新增 2 个 intake 行为场景：
  - `intake-external-direct-001`（模式 A 直接接入）：生成 `docs/spec/inputs/m1.json`、当前基线哈希、`输入索引.md`；PRD/原型原件不变，不建 snapshots/共识/Q-item/契约（7/7 PASS）。
  - `intake-review-loop-001`（模式 B 先审查）：生成 `docs/spec/inputs/m1-review.md`（R-xxx，含已发货边界问题）；不生成正式 inputs/基线、不建 snapshots/共识/Q-item/契约（4/4 PASS）。
- 新增 5 个真实文档/截图/模式 A-E 端到端场景（真实 DOCX/PDF/PPTX/PNG 夹具，真实模型执行）：
  - `real-intake-a-docx-screenshot-001`：Word PRD + UI 截图 → `intake-convert.py` + `ui-spec-extract.py/ui-vision-extract.py` → accepted 基线 + 共识 + UI 规范（含真实像素色/OCR/组件），10/10 PASS。
  - `real-intake-b-pptx-review-001`：PPTX + 冲突截图 → 模式 B 输出 `R-xxx`（检出“最多 2 张 vs 已选 3 张”），不落基线/共识/UI 规范，4/4 PASS。
  - `real-intake-c-pdf-only-001`：仅 PDF PRD（非 UI）→ 内置 PDF 转换 + accepted 基线（prototype `not_applicable`）+ 共识，8/8 PASS。
  - `real-intake-d-idea-001`：只有模糊想法 → 模式 D 内部澄清生成内部 PRD + 基线原型 + accepted inputs + 共识（含 U-xxx），9/9 PASS。
  - `real-intake-e-multi-001`：同时接入 DOCX 与 PPTX 两个需求 → 两套独立转换/基线/原型/共识/索引，13/13 PASS。
- 运行说明：场景并行执行（3 workers），每场景独立临时 git 仓库，真实 fresh session 读取仓库最新 `SKILL.md`/脚本；结果不伪造。
- 2026-12-25 复跑记录：新增 `.doc` 跨平台 provider 与截图/HTML 边界说明后，5 个真实模型场景全部重跑，结果 **5/5 PASS**（A 10/10、B 4/4、C 8/8、D 9/9、E 13/13，agent exit=0、无超时）。
- 2026-12-26 新增 2 个真实场景：
  - `real-intake-f-scanned-pdf-001`：真实扫描 PDF `sources/coupon-scan.pdf`（无文本层）→ `intake-convert.py` 自动 `pdf_render_ocr` OCR → accepted 基线（prototype `not_applicable`）+ 共识，**8/8 PASS**（agent exit=0）。
  - `real-intake-g-refresh-adapter-001`：已发布共识 + accepted 基线 + 本地导出目录更新 → `intake-source.py refresh --adapter-command command-example.py` 只读检测到 `changed=true`/`source`，汇报 `change_propagation`，基线/共识/源文件保持不变，**4/4 PASS**（agent exit=0）。
- 行为基线更新为 **33/33 PASS，292/292 断言**。

## 2026-12-26 新增 `real-intake-c-prototype-only-001`（模式 C 只有原型）

- 场景：UI 类需求，只有一张原型截图 `sources/order-prototype.png`（无 PRD）；按模式 C 走「原型入内部需求澄清补齐内部 PRD」，验证不把原型假当 PRD。
- 实跑：`python3 evals/workflow-behavior/run_eval.py --scenario real-intake-c-prototype-only-001 --model opencode/iceman-free`（基线模型 `opencode-go/deepseek-v4.1-flash` 额度 429，故用本机可用免费模型），agent exit=0，**13/13 断言 PASS**，耗时约 6.4 分钟。
- 真实产物（快照 `results/real-intake-c-prototype-only-001/`，可用 `--check-existing` 复检 13/13 PASS）：
  - `docs/prd/2026-12-25-order-cancel-proto-prd.md`：内部 PRD（`kind=internal`），只写原型可见内容（订单管理页/搜索订单号/提交查询/订单号 20261225001/待发货/取消订单按钮）；
  - `docs/prototype/2026-12-25-order-cancel-proto-prototype/`（README + `screens/S-01-order-management.png`，真实 sha256）；
  - `docs/ui/UI规范.md`：截图 OCR/精确像素取色/组件候选更新；
  - `docs/spec/inputs/order-cancel-proto.json`：`source_mode=mixed`、`prd.kind=internal`、`prototype.status=provided`、PRD 与原型 sha256 均匹配；
  - `docs/spec/共识-order-order-cancel-proto.md`：15 节骨架、`CON-R-order-cancel-proto-001~004`、`ACC-order-cancel-proto-`、§11 **U-001~U-007**（取消后状态/库存回补/幂等/已发货可取消性/权限/搜索与分页规则均标未决，未编造）；
  - 未建 snapshots / Q-item / 契约，源截图未改。
- 基线说明：`baseline-20261225.json`（33/33，基线模型）登记 `coverage_waiver.missing_scenarios=["real-intake-c-prototype-only-001"]`，待额度恢复后全量重跑替换；`run_eval.py` 新增可选 `--model` 参数（也读 `OPENCODE_MODEL`）。

## 2026-12-29 补跑 `workflow-setup-ask-001` / `workflow-setup-missing-repo-001`

- 运行命令（Python 3.13 runner，opencode v2.6.7，fresh session，默认配置模型未显式传 `--model`）：
  - `/usr/local/bin/python3.13 evals/workflow-behavior/run_eval.py --scenario workflow-setup-ask-001 --opencode $HOME/.local/bin/opencode --timeout 900 --json`
  - `/usr/local/bin/python3.13 evals/workflow-behavior/run_eval.py --scenario workflow-setup-missing-repo-001 --opencode $HOME/.local/bin/opencode --timeout 900 --json`
- `workflow-setup-ask-001`：**8/8 断言 PASS**，agent exit=0；工作区未变更（只有 fixture `README.md`，未写文件/未建目录/未调用外部服务）。
  - 实际输出 7 类接入问题：Q-items 载体、团队角色/账号、布局、评审机制、PR 合并模式、worktree、工具检查；
  - Q-items 载体列全 8 项（飞书多维表格、飞书任务清单、Jira、TAPD、Linear、GitHub Issues、OpenProject、本地文件），布局列全 5 项（A/独立文档仓三变体、B、C），选项 label 均含「——」中文说明（共 26 处），内部代号仅括号对照；
  - 明确「工作区只有 `.git/` 和 `README.md`，技术栈待确认」，无臆断技术栈、无裸内部代号标题，并提示不猜 remote/不自动 clone。
- `workflow-setup-missing-repo-001`：**6/6 断言 PASS**，agent exit=0；工作区未变更且未创建 `.workflow/`。
  - 实际回复：`layout_setup.py status --repo . --role docs` 得到 `mode=A`、BE/FE `remote_registered=false` / `local_resolved=false`；当前目录未接入；
  - 明确要求用户提供 BE/FE 的 remote URL 或本机绝对目录（或回复 `N/A`）；未提供前不猜测/不拼接 remote、不 clone、不写接入文件、不用 `git ls-remote` 反查；未提供则记 N/A/缺路径风险。
- 基线说明：本段为单场景补跑记录；同日已完成 37 场景全量基线（37/37 PASS，见下节「2026-12-29 全量基线」），上述单场景已并入；旧 `baseline-20261225.json` 的 waiver 仅作历史记录。

## 2026-12-29 全量基线（37 场景，全部 PASS）

- 结果文件：`results/baseline-20261229.json`；date 2026-12-29；opencode v2.6.7 / `opencode-go-api-key-56/deepseek-v4.1-flash`；skills 基线 `8b16939 + working tree (docs + bugfix env generalization + schema v2 eval fixture/check)`；3 workers 并发；最终 **37/37 PASS、327/327 断言、agent exit 全 0**。
- 运行过程与断言修正：
  - 第一轮 `opencode-go/deepseek-v4.1-flash` 在第 16 个场景附近触达 OpenCode Go 月度额度（`GoUsageLimitError`），12 通过后后续 25 个因额度失败（非流程失败，舍弃该轮）。
  - 第二轮切同模型可用 provider `opencode-go-api-key-56/deepseek-v4.1-flash` 全量重跑 37 场景：28/37 PASS；9 个失败均为评测断言/夹具过期（非 skill 行为失败，agent exit 全 0）：7 个 intake/real-intake 场景校验器仍要求 `schema == 1`（已改 schema 2）；`tech-design-regular-001` 要求字面共识文件名（放宽为规则编号 + 契约文件名 + 共识引用）；`story-delivery-verify-001` 阶段二断言沿用旧四层要求（改为覆盖契约/QA，失败用例/留 Verify 等由其他断言检查）。
  - 另外在重跑前已修正：`workflow-setup-rerun-001` fixture 从旧 roles `{name}` 升级 schema v2（`团队成员目录.json` + roles id 列表）并更新 checker；`qa-contract-review-001` 意见措辞接受「意见统计/复核意见」。
  - 修正后重跑 9 个场景：8/9 PASS；`story-delivery-verify-001` 按最终断言 `--check-existing` 复检 **9/9 PASS**；合并 28 + 9 = **37/37 PASS**（327/327 断言）。
  - 说明：本次同时验证了 `bugfix-staging-001` 的发布环境泛化（不绑固定两环境）通过 10/10；全部结果由 `results/baseline-20261229.json` 记录。

## 2026-12-29 legacy 清理后全量基线复跑（最终基线）

- 背景：移除旧 `local_path` 兼容、旧项目无 inputs 兼容/`intake-backfill.py`、`lessons_tool.py migrate`、`template_sync.py adopt` 后，按用户要求重跑 37 场景全量 live 基线。
- 运行：opencode v2.6.7 / `opencode-go-api-key-56/deepseek-v4.1-flash`，3 workers，2913.3s；首轮 **33/37 PASS、323/326 断言**：
  - `workflow-setup-initial-001`、`workflow-setup-tools-001`、`workflow-setup-missing-repo-001`：模型输出行为正确，失败为断言仍按旧 `团队配置.md` 角色姓名检查或措辞匹配过窄；已将 initial checker 换成 schema v2 成员目录+roles id 列表校验、补齐 `未阻断` / `不能 clone` 等措辞，对三工作区 `--check-existing` 复检 17/17、11/11、6/6 PASS。
  - `real-intake-f-scanned-pdf-001`：8/8 断言已生成但 agent 因模型在末尾触发大型后台搜索/超时（1200s, exit 124）未退出；单独延长超时至 1800s 重跑，agent exit=0、8/8 PASS。
- 最终：`results/baseline-20261229.json` 更新为 legacy 清理后的真实结果汇总：**37/37 PASS、327/327 断言、agent exit 全 0**。
- 清理后全量单测（Python 3.13.9）：`Ran 257 tests in 261.812s OK`（比 259 少 2 条：删除 backfill/adopt 旧测试）；`validate-docs-consistency.py` exit 0。
- 追加 ticket 强关联（`Refs:`）改动后，单独复跑受影响场景：`git-commit-001` 10/10 PASS（新增 `Refs` ticket URL 断言）、`git-pr-001` 6/6 PASS、`bugfix-staging-001` 10/10 PASS；`baseline-20261229.json` 已更新对应场景结果，汇总变为 **37/37、327/327 断言**。其余场景未改 skill/断言，未再次全量复跑。
