# 行为 Eval（真实 agent 执行）

验证 skill 的**执行行为与产出**，而不仅是触发（触发用例在 `evals/evals.json`）。
用真实 `opencode run` fresh session（当前项目目录、读取本仓库最新 `SKILL.md`）执行 37 个场景定义（含 2 条 intake 场景 + 5 条真实 DOCX/PDF/PPTX/截图/模式 A-E 场景 + 扫描 PDF OCR 场景 + 只读 refresh/command adapter 场景 + 新增模式 C 只有原型场景）；最新全量基线 33/33 PASS（292/292 断言，`results/baseline-20261225.json`），新增 `real-intake-c-prototype-only-001` 已单场景 live 验证 13/13 PASS（`results/real-intake-c-prototype-only-001/`，模型 `opencode/iceman-free`，全量基线待重跑，`coverage_waiver` 已登记）；2026-12-27 新增 `workflow-setup-ask-001` 与 `workflow-setup-missing-repo-001`（提问规范 / 缺仓不猜 remote，待 live 运行，已登记 waiver）。

## 目录

| 路径 | 说明 |
|:--|:--|
| `scenarios.json` | 场景定义：fixture / git 基线 / prompt / assertions / last_result |
| `fixtures/<id>/` | 初始项目文件（复制到临时目录，git init + baseline commit） |
| `run_eval.py` | 真实运行 runner + 断言检查（只依赖 Python 3 标准库） |
| `results/<id>/` | 最近一次真实产出的工作区快照（不含 `.git`），可 `--check-existing` 复检 |
| `RESULTS.md` | 实测结果、证据与局限 |

## 场景

| id | skill | 验证点 |
|:--|:--|:--|
| `implement-no-tools-001` | `phper666-teamflow-implement-discipline` | 无 `tools.json`、无 `docs/quality`、`lessons` 为空：不阻断实现；记录 `not_configured/not_run` 与“未验证风险”；不把未配置工具记为 pass；完成代码与 `node:test` 测试 |
| `implement-with-tools-001` | `phper666-teamflow-implement-discipline` | 已配置 `tools.json`（lint=node `--check`）：真实执行 `toolchain` 校验/预检/运行、写入 `.workflow/evidence/lint.json` 与 raw 日志；记录 lint pass 且未配置能力不伪造 pass；完成代码与测试 |
| `story-clarify-001` | `phper666-teamflow-story-to-contract` | `--ask-only` 模糊点扫描：输出候选 blocker/待确认问题（退款/幂等/错误语义），不生成契约、不写文件、不改仓库 |
| `story-ticket-create-001` | `phper666-teamflow-story-to-contract` | Phase 9 显式 `--create-task` + 未关闭 P0：输出受阻后端子任务预览（P0/Q-001、不得实现未决部分、确认 y），不写文件、不实际创建 |
| `story-delivery-verify-001` | `phper666-teamflow-story-to-contract` | 交付核验五层：识别 QA `TC-m1-002` FAIL → 结论不通过并留 Verify；设计/契约/PRD/QA 文件不变 |
| `story-delivery-verify-pass-001` | `phper666-teamflow-story-to-contract` | 交付核验通过：回写 QA 执行记录与契约完成记录；`ticket_ai.py status` 将 local-file ticket 从 Verify 移 Done；其他产物不变 |
| `workflow-setup-initial-001` | `phper666-teamflow-workflow-setup` | 首次完整接入：目录/团队配置（载体+角色+合并/评审/worktree 模式）/规则索引/AGENTS 导航；Phase 1.5 跳过不写 tools.json；无代码仓暂不落地 Phase 0.9；不复制模板 |
| `workflow-setup-tools-001` | `phper666-teamflow-workflow-setup` | Phase 1.5 补配自定义 `acme-lint`（未安装）：写 `tools.json`、validate 通过、preflight blocked/exit 2 记录风险不阻断、不伪造 pass、不自动安装 |
| `consensus-doc-create-001` | `phper666-teamflow-consensus-doc` | Phase 1 从 PRD 建共识文档：15 节骨架、`CON-R-m1-xxx`、术语表/未决项/不做事项；不发布基线、不建契约/Q-items/子任务 |
| `qa-contract-review-001` | `phper666-teamflow-story-to-contract`（QA 复核模式） | 生成 `docs/qa/<id>-test-cases.md`（关联需求标识/共识版本/规则/验收/契约场景 + 覆盖矩阵 + 缺口）与 `docs/records/<id>-contract-review.md`（必须有明确结论）；不得擅自冻结契约 |
| `lessons-retrieval-001` | `implement-discipline` + `lesson-deposit` | 真实 agent 执行 `lessons_tool.py find`（模块+标签/keywords）→ 记录命中 L-0001 等、排除 archived L-0025、写出 promoted_to 目标与 `参考 lessons`/`lessons_checked` |
| `workflow-setup-rerun-001` | `phper666-teamflow-workflow-setup` | 已接入项目重跑：更新角色/合并模式/评审机制/worktree 默认值，保留项目载体、规则索引、`tools.json`、自定义备注与 AGENTS 标记幂等，不生成 `-v2` 或模板副本 |
| `tech-design-complex-001` | `phper666-teamflow-tech-design` | 复杂需求判级 + 工程基线三问 + 方案前 lessons 检索 + 按 self-check 评审冻结，产出规范路径方案文档（含必需章节、评审记录与追踪引用），不实现业务代码 |
| `workflow-setup-phase09-001` | `phper666-teamflow-workflow-setup` | 方案 A code_repos 两个代码仓：Phase 0.9 复制并填写 BE/FE `docs/development/*-development-conventions.md` + 仓根 `AGENTS.md` 链接；不复制进共享 docs 仓、不改配置/业务文档 |
| `workflow-setup-ask-001` | `phper666-teamflow-workflow-setup` | 首次接入提问规范（待 live 运行）：不写文件；选项中文命名+说明写 label、候选写全、不把代号当主标题、题干不臆断技术栈 |
| `workflow-setup-missing-repo-001` | `phper666-teamflow-workflow-setup` | 缺 BE/FE 仓且未给 remote（待 live 运行）：不猜/不拼 remote、不 clone、不写文件；问用户要本机目录或 remote URL，或记 N/A/风险 |
| `bugfix-staging-001` | `phper666-teamflow-bugfix` | staging tag `v1.2.3` 拉 `fix/DH-12`、TDD 复现/修复 PERCENT 折扣、回归通过、`patch_version.py` 计算 `v1.2.3-patch.1`（未 `--confirm` 不建 tag）、记录人工发版/关单边界、不 push |
| `contract-generate-001` | `phper666-teamflow-story-to-contract` | 契约生成模式：由共识 v1.2 + frozen Design + PRD 生成契约 md/OpenAPI（CONS-02 双文件一致、规则/验收/路径/错误码追踪、lessons 标记），不擅自冻结、不改输入 |
| `tech-design-regular-001` | `phper666-teamflow-tech-design` | 常规小需求仍必产精简 Design Review 文档（validate-design 通过、章节完整、判级=常规、self-check frozen、规则/契约/基线引用），不跳过、不实现代码 |
| `change-propagation-001` | `phper666-teamflow-change-propagation` | 破坏性错误语义规则变更：`ref_scan` 生成影响清单（契约/QA 引用、责任人、待复核），不自动改契约/QA/设计/共识 |

| `git-commit-001` | `phper666-git-commit` | 代码/测试改动后按 Conventional Commits 提交（新提交、工作区干净、node --test 通过、分支正确） |
| `git-rollback-001` | `phper666-git-rollback` | 已合并 main 的需求安全回滚：备份 + revert 合并提交、保留历史（不 reset）、撤销改动 |
| `git-pr-001` | `phper666-git-pr` | 读取合并模式；无 PR 工具且用户明确同意本地 merge 兜底时合并 feature/login 并清理分支 |
| `git-worktree-001` | `phper666-git-worktree` | 为持续需求创建同级 `*-login` worktree + `feature/login` 分支，主目录保持 main |
| `git-resolve-conflicts-001` | `phper666-git-resolve-conflicts` | rebase 到 main 遇冲突：保留 null 校验与 active 判断、完成 rebase、`node --test` 3/3（2026-12-28 单场景 live 7/7 PASS） |
| `consensus-scan-001` | `phper666-teamflow-consensus-scan` | fast 模式 BE/FE/QA 三角色扫描共识：覆盖清单/发现/规则命中/汇总，不写文件不建 Q-items |
| `project-overview-001` | `phper666-teamflow-project-overview` | P1 只读概览/索引/摘要/配置类小文件，输出模块/进度/最近变更/在途/下一步，不改文件 |

## 用法

在仓库根执行：

```bash
# 跑全部场景（真实 agent，耗时数分钟/场景）
python3 evals/workflow-behavior/run_eval.py --scenario all

# 跑单个场景（可指定超时秒数，默认 1200）
python3 evals/workflow-behavior/run_eval.py --scenario implement-no-tools-001 --timeout 600

# 不跑 agent，只对已有工作目录复检断言（例如 results/ 快照）
python3 evals/workflow-behavior/run_eval.py --check-existing implement-no-tools-001 \
  evals/workflow-behavior/results/implement-no-tools-001
python3 evals/workflow-behavior/run_eval.py --check-existing real-intake-c-prototype-only-001 \
  evals/workflow-behavior/results/real-intake-c-prototype-only-001

# 指定模型（如免费/备用 provider；默认用 opencode 配置模型）
python3 evals/workflow-behavior/run_eval.py --scenario real-intake-c-prototype-only-001 \
  --model opencode/iceman-free
python3 evals/workflow-behavior/run_eval.py --check-existing qa-contract-review-001 \
  evals/workflow-behavior/results/qa-contract-review-001
```

- 需要本机有 `opencode` CLI（可用 `--opencode <path>` 或 `OPENCODE_BIN` 指定）。
- 每次运行会创建临时工作区（默认系统临时目录），保留产物与日志便于检查；`--workdir` 可指定空目录，`--json` 输出 JSON 汇总。
- prompt 中的 `{skill_root}` 会替换为本仓库根路径，确保读的是当前分支的 skill 而不是已安装的旧 symlink 版本（prompt 内也显式要求忽略旧版本）。
- 真实模型输出非确定性；断言只检查关键行为/字段，不比对字面文本。断言失败时以工作区实际文件为准判断是 agent 偏差还是断言过严。

## 结果

见 [RESULTS.md](RESULTS.md)。
