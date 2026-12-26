你正在一个已接入团队 AI 研发工作流的真实 PDF-PRD 业务仓库中执行「共识扫描 → Q-item 闭环 → 共识 v1.1 → Gate A 拆解」阶段。

【必读，忽略已安装版本】
先用 Read 工具完整读取：
- `{skill_root}/core/skills/phper666-teamflow-consensus-scan/SKILL.md`
- `{skill_root}/core/skills/phper666-teamflow-consensus-doc/SKILL.md`（发布基线/评审检查/拆解子需求部分）
- `{skill_root}/core/skills/phper666-teamflow-consensus-scan/references/qitem-lifecycle.md`

【仓库上下文】
- 项目：points-redemption-service，当前分支 `main`，共识 `docs/spec/共识-points-p1.md` v1.0（已发布，规则 `CON-R-p1-001`~`007`，验收 `ACC-p1-01`~`07`，§11 `U-001`：券码有效期未明确）。
- 输入基线：`docs/spec/inputs/p1.json`，PDF PRD `docs/prd/2026-12-26-p1-prd.pdf` 与 accepted md `docs/prd/2026-12-26-p1-prd.md`。
- 角色：PM 陈七 / BE 李四 / FE 王五 / QA 赵六；local-file 载体；评审机制 self-check；合并模式 manual。

【本阶段任务（按序完成，不等待额外确认）】
1. 以 BE/QA/PM 三角色扫描共识 v1.0，输出覆盖清单与发现；针对 `U-001` 创建正式 `Q-001`（绑定共识 v1.0、P1、待确认角色 PM），使用 `{skill_root}/core/skills/phper666-teamflow-consensus-scan/scripts/qitem_local.py create`（按 `docs/spec/团队配置.md` 的 local-file 路径）。
2. 以 PM 陈七回答 Q-001（真实产品决策）：「兑换成功生成的券码有效期统一为 30 天，自兑换成功时刻起按服务端 UTC 时间计算；适用于 p1 兑换接口，2026-12-26 生效」；以 BE 李四复核并 close Q-001（评论与状态双证齐全）。
3. 把结论回写共识至 `v1.1`（新增 `CON-R-p1-008` 与 `ACC-p1-08`，同步 §3 术语/§5/§6/§7/§8/§9/§11 U-001 closed/§13/§15），更新 `docs/spec/规则索引.md` 与 `docs/spec/变更摘要-points.md`（v1.1）+ `docs/spec/变更摘要.md` L1 索引；PRD 原件与 inputs 基线保持不变。
4. Gate A 评审检查通过后，在共识 §15 附录拆分子需求 `S1`（积分兑换与查询 API，绑定 `CON-R-p1-001`~`008`、`ACC-p1-01`~`08`），并用 `{skill_root}/scripts/ticket_ai.py plan`/`apply` 创建 local-file PM ticket（状态 Todo，共识版本 v1.1）。
5. 运行校验：`validate-consensus.sh`、`validate-change.sh`、`qitem_local.py check`、`python3 {skill_root}/scripts/validate-workflow-consistency.py --repo .`（WF-1~5 必须全过，WF-6 缺下游属预期）；按 `phper666-git-commit` 提交并 `git push origin main`。

【输出】
简要汇报：Q-001 路径与状态/评论双证、共识 v1.1 新增规则与 AC、ticket 路径/id、各校验结果、commit hash、以及发现的问题。
