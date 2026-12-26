你正在一个已接入（待接入）团队 AI 研发工作流的真实业务仓库中执行「项目接入 + PDF PRD 需求接入 + 建共识并发布基线」阶段。

【必读，忽略已安装版本】
先用 Read 工具完整读取以下规范文件并严格遵循：
- `{skill_root}/core/skills/phper666-teamflow-workflow-setup/SKILL.md`
- `{skill_root}/core/skills/phper666-teamflow-consensus-doc/SKILL.md`
- `{skill_root}/core/skills/phper666-teamflow-consensus-doc/references/需求输入接入.md`

【仓库上下文】
- 真实 GitHub 仓库：`phper666/aiwf-e2e-pdf-points-20261226`，当前分支 `main`，Python 3.10+ 标准库项目，CI 已配置 `python3 -m unittest discover -s tests -q`。
- 真实外部 PRD 是 **PDF 文件**：`docs/prd/2026-12-26-p1-prd.pdf`（积分兑换服务 PRD，需求标识 `p1`，模块 `points`，版本 v1.0，非 UI 后端 HTTP API，负责人产品-陈七）。
- 当前仓库尚未接入团队工作流（无 AGENTS.md、无 docs/spec/）。

【本阶段任务（按序完成，不等待额外确认）】
1. 项目接入（workflow-setup）：按模式 C（单项目仓）搭建目录/团队配置/规则索引/AGENTS 导航/质量基线/Phase 0.9 开发规范；角色可设 PM 陈七 / BE 李四 / FE 王五 / QA 赵六；评审机制 self-check；合并模式 **manual**；Phase 1.5 不自动安装工具、不写 tools.json；不复制模板到项目。
2. PDF PRD 需求接入（模式 A 直接接入）：
   - 先用内置转换器把 PDF 转 staging：`python3 {skill_root}/scripts/intake-convert.py convert --input docs/prd/2026-12-26-p1-prd.pdf --kind prd --slug p1 --out docs/spec/staging/p1`（确认 ok=true，记录 converter 与 source_sha256）；
   - 核对转换后的 staging `prd.md` 与原 PDF 内容一致（含所有业务规则 R1~R7、验收 ACC-1~7、未决项 U-1），把确认后的 Markdown 基线落为 `docs/prd/2026-12-26-p1-prd.md`（PDF 原件保持不变）；
   - 写 `docs/spec/inputs/p1.json`（schema 1，accepted 当前基线，prd 路径指向 `docs/prd/2026-12-26-p1-prd.md`、sha256 为该 md 的真实 sha256、source_url 指原 PDF、source_sha256 填 PDF 真实 sha256、prototype.status=`not_applicable`、accepted_by=产品-陈七、confirmation_ref 写明 PDF 转换确认）；
   - 生成/校验 `docs/spec/输入索引.md`：`python3 {skill_root}/scripts/intake-index.py generate --repo .`；
   - 运行 `bash {skill_root}/scripts/validate/validate-intake.sh docs/spec/inputs/p1.json .` 必须 ok=true。
3. 建共识并发布基线（consensus-doc）：
   - 产出 `docs/spec/共识-points-p1.md`（15 节完整骨架，绑定 accepted 输入基线，规则编号 `CON-R-p1-001`~`007`、验收 `ACC-p1-01`~`07`，覆盖 PDF PRD 的 R1~R7 / ACC-1~7，U-1 券码有效期登记为 §11 `U-001` 未决项）；
   - 写 `docs/spec/规则索引.md` 与 `docs/spec/变更摘要.md` / `docs/spec/变更摘要-points.md`；
   - 发布共识基线 v1.0（状态已发布）；
   - 运行 `bash {skill_root}/scripts/validate/validate-consensus.sh docs/spec/共识-points-p1.md`、`bash {skill_root}/scripts/validate/validate-change.sh docs/spec/变更摘要-points.md`、`python3 {skill_root}/scripts/validate-workflow-consistency.py --repo .` 中适用的 WF-1/WF-2/WF-4/WF-5 必须 ok（WF-6 因下游尚未产出属预期）。
4. 按 `phper666-git-commit` 规范提交并 `git push origin main`（不调用外部 PM/MCP/网络，不建契约/Design/QA/代码）。

【输出】
简要汇报：转换结果（converter/源文件 sha256/行数）、输入元数据与 validate-intake 结果、共识版本与规则/AC 数量、各校验结果、commit hash、以及 PDF 转换保真度方面的任何发现。
