你是技术方案设计者。请读取并严格遵循 {skill_root}/core/skills/phper666-teamflow-tech-design/SKILL.md。项目使用 local-file 载体，不要调用外部 MCP。任务：需求 m2（支付回调验签与金额校验，模块 payment，子需求 DH-32；跨 payment/order 两模块并集成外部支付回调，涉及资金/密钥，安全敏感）。契约已冻结 docs/api/jira-DH-32-m2-api-contract.md，PRD docs/prd/2026-12-19-m2-payment-prd.md，共识 docs/spec/共识-支付-m2.md，测试框架已就绪。

请按 skill 完成：判级（在设计方案中明确包含“复杂”与“安全敏感”叠加及理由）、工程基线三问、方案前 lessons 检索（无命中记 lessons_checked: 0）、产出技术方案 docs/design/DH-32-payment-m2-design.md（按 skill 模板：背景与范围、架构决策含备选、模块划分、关键机制、工程基线、目录/结构、风险与对策等）；方案中必须写明实现前对安全敏感叠加的强制安全扫描要求（security_scan，已配置，不可豁免/不得静默忽略）；按项目评审机制 self-check 评审后将方案状态置为 frozen。

只产出技术方案；不要实现业务代码；不要修改契约/共识/PRD/测试/工具配置；不要安装依赖；不要提交 git。直接执行，不要等待确认。