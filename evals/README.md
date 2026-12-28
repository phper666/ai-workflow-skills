# Eval（验证基线）

验证 ai-workflow-skills 关键 skill 的**触发准确性**与**产出符合预期**。

## 为什么用 eval

- **静态检查**（grep/diff）只验证「文档写对」，不验证「AI 按指令执行对」
- **eval**（执行验证）跑真实 prompt，看 AI 是否正确触发 skill + 产出是否符合预期——这是 skills 的真正价值

## 什么时候跑（低频）

| 时机 | 跑法 |
|:--|:--|
| **大改动/发布** | 全量跑（全部用例） |
| 高价值 skill 改动 | 跑对应 skill 用例 |
| 日常小改（文案/格式） | 静态检查即可（grep/diff） |

## 怎么跑

每个用例（`evals.json`）：
1. 把 `prompt` 给一个子 agent（不带目标 skill 上下文，模拟真实用户）
2. 看它**触发了哪个 skill** + **产出了什么**
3. 对照 `expected` 和 `assertions` 判定：
   - `should_trigger` → 应触发对应 skill，产出符合断言 → 通过
   - `should_not_trigger` → 不应误触发 → 通过
4. 记录结果（通过/失败 + 实际产出）

## 用例结构

```json
{
  "id": "git-commit-001",          // 唯一 ID
  "skill": "phper666-git-commit",  // 验证的目标 skill
  "type": "should_trigger",        // should_trigger = 该触发；should_not_trigger = 不该触发
  "prompt": "...",                 // 真实用户 prompt
  "expected": "...",               // 预期行为描述
  "assertions": ["..."]            // 具体断言（产出应符合）
}
```

## 当前覆盖

| skill | 用例 | 验证点 |
|:--|:--|:--|
| phper666-git-commit | should_trigger + should_not_trigger | 强制声明让 AI 在 commit 场景触发它（不触发 caveman） |
| phper666-git-worktree | should_trigger + should_not_trigger | worktree 场景触发，绑定 feature/<需求标识> |
| phper666-git-rollback | should_trigger + should_not_trigger | 合并后撤 = revert 优先，双重确认 |
| phper666-git-pr | should_trigger ×2 + should_not_trigger | 读合并模式走流程 + 检测合并（semi/manual 场景） |
| consensus-doc 需求标识 | 有 PRD + 无 PRD 两例 | 产出 共识-{模块}-{需求标识}.md + CON-R-{需求标识} |

> 上表为历史首批核心用例；当前触发用例已扩至 **41 条覆盖全部 15 个 skill**（2026-12-25 真实重跑有效 **39/39**：全量首轮 38/39 + `consensus-intake-005` 调整负向提示后单条重跑 PASS；2026-12-28 新增 `git-resolve-conflicts-001/002` 单跑 live **2/2 PASS**），行为场景已定义 **37 个**（2026-12-25/26 真实全量基线 **33/33 PASS，292/292 断言**，含 5 个真实 DOCX/PDF/PPTX/截图/模式 A-E 场景 + 扫描 PDF OCR + 只读 refresh/command adapter 场景；另新增模式 C 只有原型场景 `real-intake-c-prototype-only-001` 单场景 live 13/13 PASS、2026-12-27 新增提问规范/缺仓不猜 remote 场景 `workflow-setup-ask-001`、`workflow-setup-missing-repo-001` 待跑、2026-12-28 新增 `git-resolve-conflicts-001` 单场景 live **7/7 PASS**，均待全量重跑，waiver 已登记），基线见 `trigger-eval/results/opencode-intake-20261225.json`（重跑 `opencode-intake-20261225-rerun005.json`、新增 `opencode-git-resolve-conflicts.json`）与 `workflow-behavior/results/baseline-20261225.json`（新增快照 `results/git-resolve-conflicts-001/`）。
>
> **2026-12-24 顺序 B 改造**：`delivery-verification-sop.md`、`git-pr`、`git-worktree`、流程文档与行为场景已切换为「合并前交付就绪核验 → PR/QA → 合并后上线验收再 Done」；旧基线属于顺序 A/五层口径的历史证据，真实 eval 需按新场景重跑后更新。

## 专项评测

- `trigger-eval`：见 `evals/trigger-eval/README.md`（真实 fresh session 执行 `evals/evals.json` 的 41 条触发用例，覆盖全部 15 个 skill 的 should_trigger / should_not_trigger；2026-12-25 真实重跑有效 39/39 + 2026-12-28 新增 2 条单跑 2/2 PASS，按 `skill` 工具实际加载判定；支持 opencode 与 dsh headless）
- `workflow-behavior`：见 `evals/workflow-behavior/README.md`（真实 `opencode run` fresh session；37 个行为场景定义，最新全量基线 **33/33 PASS，292/292 断言**（`workflow-behavior/results/baseline-20261225.json`）；2026-12-27 新增 `workflow-setup-ask-001`、`workflow-setup-missing-repo-001` 待 live（已登记 waiver）；2026-12-28 新增 `git-resolve-conflicts-001` 单场景 live 7/7 PASS（`results/git-resolve-conflicts-001/`，已登记全量重跑），含 2 条 intake 场景 + 5 条真实文档/截图/模式 A-E 场景 + 扫描 PDF OCR/refresh adapter 场景；新增 `real-intake-c-prototype-only-001` 单场景 live 13/13 PASS（`results/real-intake-c-prototype-only-001/`），覆盖全部 15 个 skill：git commit/pr/rollback/worktree/resolve-conflicts、implement 无工具/有工具/lessons、story clarify/ticket/delivery/复核/契约、workflow-setup initial/tools/rerun/Phase 0.9、tech-design 复杂/常规、consensus-doc、consensus-scan、project-overview、bugfix、change-propagation 等）
- `consensus-scan` prompt pack：见 `evals/scan-prompt-pack/README.md`（合成 fixture 6 个种子缺陷 + 真实案例 `dsh-hull-desktop` 备份共识回归与 3 轮复测报告 + `scripts/validate-scan-prompt-pack.py` / `scripts/summarize-scan-reports.py`）
- `lessons-retrieval`：见 `evals/lessons-retrieval/README.md`（项目 27 条 + 共享 4 条 `SL-xxxx` lessons、36 条 golden queries 分 5 轮；确定性 `lessons_tool.py find` + 真实 `opencode run` LLM 精排 3 次重复共 15 次调用）

## 新增用例

按上面结构往 `evals.json` 加即可。重点加：
- 高价值 skill 的触发边界（should_trigger / should_not_trigger）
- 产出断言（格式/命名/绑定关系）

## 行为 eval（真实 agent 执行）

上述 `evals.json` 验证触发；`workflow-behavior/` 用真实 `opencode run` fresh session 验证 skill 执行行为与产出（如无工具不阻断并记录未验证风险、QA 契约复核退回不冻结契约）。详见 `workflow-behavior/README.md`。

## 记录结果

建议在对应评测目录记录每次跑的结果（日期 + 通过率 + 失败项），便于回归对比：如 `evals/workflow-behavior/RESULTS.md`、`evals/scan-prompt-pack/real-case/REPORT.md`、`evals/qitem-accuracy/results/summary.json`。
