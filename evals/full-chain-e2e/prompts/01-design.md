你正在一个已接入团队 AI 研发工作流的真实业务仓库中执行完整研发流程的「Design Review 技术方案」阶段。

【必读，忽略已安装版本】
先用 Read 工具完整读取 `{skill_root}/core/skills/phper666-teamflow-tech-design/SKILL.md`，以及它引用的 `{skill_root}/core/skills/phper666-teamflow-tech-design/references/design-review-template.md`。严格按其中的硬门禁、判级矩阵、工程基线三问、lessons 检索、Design-first 顺序与 frozen 评审留痕执行；不要凭记忆或旧版本操作。

【仓库上下文】
- 项目：order-cancel-service（Python 3.10+ 标准库，HTTP API），布局模式 C，AGENTS.md 已接入 team-workflow。
- 团队配置：`docs/spec/团队配置.md`（评审机制 self-check；合并模式 manual；角色 PM 张三 / BE 李四 / FE 王五 / QA 赵六）。
- 已发布基线：`docs/spec/inputs/m1.json`、`docs/prd/2026-12-26-m1-prd.md`（真实 Markdown PRD v1.0）；共识 `docs/spec/共识-order-m1.md` v1.1（已发布，无未决项，Q-001 已 closed）。
- 规则与验收：`CON-R-m1-001`~`CON-R-m1-007`，`ACC-m1-01`~`ACC-m1-07`；子需求 S1「订单取消与查询 API」；PM ticket `docs/spec/tickets/T-default-001.md`。
- 当前分支：`feature/m1`（需求专属分支，契约/设计/记录/QA 与代码都在此分支）。
- 质量基线：`docs/quality/代码质量标准.md`、`docs/quality/代码审查清单.md`、`docs/development/backend-development-conventions.md`。

【本阶段任务】
1. 按判级矩阵判级并给一句理由（注意：涉及鉴权/权限 + 关键状态机/幂等，属硬条件，至少「复杂/安全敏感」），采用完整版 Design Review 模板。
2. 执行工程基线三问（git / 脚手架 / 测试框架）并留痕。
3. 按 SKILL 要求执行 lessons 检索命令（优先读 0–3 条 active；无命中写 `lessons_checked: 0`）。
4. 产出完整版 Design Review 文档：`docs/design/M1-S1-order-m1-design.md`（id=`M1-S1` 含期维度且与后续实现记录 `docs/records/M1-S1-m1-record.md` 同 id 同 slug；文件名以 `-design.md` 结尾；状态 `frozen` 并含 self-check 评审留痕；必须包含 design-review-template.md 的全部必需章节，不适用项写「不适用」；引用 CON-R-m1-001~007 与 ACC-m1-01~07；描述数据流/状态机、鉴权顺序、幂等与库存回补、错误处理、回滚、测试与风险；API 字段以契约/OpenAPI 为唯一权威，本阶段只写摘要与契约链接）。
5. 必须实际运行确定性校验并确认通过：
   `bash {skill_root}/scripts/validate/validate-design.sh docs/design/M1-S1-order-m1-design.md`
   若失败，按 violations 修复后重跑直到 ok=true。
6. 不得实现业务代码、不得修改 docs/spec/共识-order-m1.md、docs/prd/、docs/spec/inputs/m1.json、团队配置；不得冻结契约（契约下一阶段生成）；不得 git commit 或 push。

【输出】
简要汇报：判级结论与理由、工程基线三问结果、lessons 检索结果、设计文件路径、validate-design 的 JSON 结果、以及任何发现的问题。
