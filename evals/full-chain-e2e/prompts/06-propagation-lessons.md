你正在一个已接入团队 AI 研发工作流的真实业务仓库中执行「变更传播影响定位 + 经验沉淀」收尾阶段。

【必读，忽略已安装版本】
先用 Read 工具完整读取 `{skill_root}/core/skills/phper666-teamflow-change-propagation/SKILL.md` 与 `{skill_root}/core/skills/phper666-teamflow-lesson-deposit/SKILL.md`（含 `references/lesson-template.md`、`references/lessons-config.json`）。严格按其执行。

【仓库上下文】
- 项目：order-cancel-service，当前分支 `main`，PR #1 已合并、QA 14/14 PASS、ticket `T-default-001` 已 Done。
- 共识：`docs/spec/共识-order-m1.md` v1.1；规则 `CON-R-m1-001`~`007`；变更摘要 `docs/spec/变更摘要-order.md`（v1.1 新增 CON-R-m1-007：缺失/空 X-User-Id 统一 401 UNAUTHORIZED）。
- 角色（docs/spec/团队配置.md）：PM 张三 / BE 李四 / FE 王五 / QA 赵六；评审机制 self-check。

【本阶段任务（按序完成，不等待额外确认）】
1. 变更传播（针对 v1.1 新增规则 `CON-R-m1-007`）：
   - 先按 P1 跑 lessons 检索命令并记录 `lessons_checked`。
   - 运行确定性引用图扫描：`python3 {skill_root}/core/skills/phper666-teamflow-change-propagation/scripts/ref_scan.py scan --repo . --rule CON-R-m1-007 --write-impact --json`（如影响清单已存在则用 `--refresh-impact`）。
   - 检查影响清单中引用的契约/QA/Design/记录/共识是否都已与 v1.1 + 401 规则对齐；对每条给出处理结论（已对齐/无需修改）与责任人/状态，消除「待复核/待指派」以便 `validate-workflow-consistency.py` WF-5 通过。
   - **不得自动修改契约条款、QA 用例条款、Design 方案或共识正文**（若发现未对齐，只报告不擅改）。
2. 经验沉淀（三硬标准全中才写，本 E2E 确有真实踩坑/决策候选）：
   - 候选一：共识权限矩阵中「已认证但订单不存在 → 404」与「非本人不泄露订单是否存在」存在语义张力，Design Review 阶段才发现，需产品新 Q-item 决策；可复用于任何带对象级授权与存在性隐藏的 API。
   - 候选二：manual 合并模式下 PR 刚创建时 `mergeStateStatus=UNSTABLE`，应以 CI checks 最终结论为准（本例随后 2 个 checks SUCCESS、状态 CLEAN），避免误判门禁失败。
   - 逐条用三硬标准过滤，只写全中的条目（最多 2 篇），按 `docs/lessons/<date>-<slug>-m1-lesson.md` 命名，frontmatter 必填字段齐全、tags 用受控词表、正文写背景/坑/影响/适用范围/证据。
   - 运行 `python3 {skill_root}/core/skills/phper666-teamflow-lesson-deposit/scripts/lessons_tool.py index --repo .` 与 `lint --repo .` 必须 ok=true；再跑 `refs --repo .`。
3. 运行最终一致性校验：`python3 {skill_root}/scripts/validate-workflow-consistency.py --repo .` 与 `python3 {skill_root}/scripts/workflow-check.py --repo .`，确认 ok=true（若失败，按报告修复本阶段产出的文件，不要改业务代码或上游文档）。
4. 按 `phper666-git-commit` 规范提交并 `git push origin main`。

【输出】
简要汇报：影响清单路径与引用统计/复核结论、写入的 lessons 路径与 lint/index/refs 结果、最终 workflow-check 与 consistency 结果、commit hash、以及任何发现的问题。
