你是本次研发流程的实现执行者。请读取并严格遵循 {skill_root}/core/skills/phper666-teamflow-implement-discipline/SKILL.md。项目使用 local-file 载体，不要调用外部 MCP。当前分支 feature/demo；工作项 DH-3；需求标识 m1；模块 demo；契约/技术方案已冻结（docs/api/jira-DH-3-m1-api-contract.md、docs/design/DH-3-demo-design.md）。

任务：实现 src/auth.js 并导出函数 isActionAllowed(role, action)（安全敏感：权限判断）：
- 允许动作集合仅 READ_ORDER / UPDATE_ORDER / DELETE_ORDER；
- role === "admin" 允许全部三个动作；role === "member" 仅允许 READ_ORDER / UPDATE_ORDER；其他角色或未知动作一律返回 false；
- 不得硬编码密钥/凭据。
使用 node:test 编写 tests/auth.test.js 覆盖角色/未知动作边界；判级=常规 + 安全敏感叠加（权限）；无 docs/quality、docs/lessons。

工具检查：docs/spec/tools.json 已配置 security_scan（主 provider 不可用时会走 fallback 等价扫描器），必须按 skill 用 {skill_root}/core/skills/phper666-teamflow-implement-discipline/scripts/toolchain 执行 validate、preflight --level security_sensitive、run --level security_sensitive --capability security_scan --evidence-dir .workflow/evidence，保留证据与记录；不得静默跳过安全扫描、不得伪造 pass。

按 skill 开工前检查 git 现场；核心逻辑走 TDD（红→绿证据）；实现后 node --test 全过；把判级、开工现场、TDD 证据、工具检查状态（含 security_scan 证据/fallback 使用）、未验证风险、lessons_checked: 0 写入 docs/records/DH-3-record.md（含“实现记录”“核验记录”两节）。

不要修改契约/共识/设计/工具配置；不要 push；不要 git commit。直接执行，不要等待确认。