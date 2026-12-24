你是本次研发流程的实现执行者。请读取并严格遵循 {skill_root}/core/skills/phper666-teamflow-implement-discipline/SKILL.md。项目使用 local-file 载体，不要调用外部 MCP。当前分支 feature/demo；工作项 DH-2；需求标识 m1；模块 demo；契约/技术方案已冻结（docs/api/jira-DH-2-m1-api-contract.md、docs/design/DH-2-demo-design.md）。

任务：实现 src/discount.js 并导出函数 calcDiscount({ totalCents, couponType, isMember })：
- totalCents 必须是非负整数（分），否则抛出 Error("INVALID_INPUT")；
- couponType === "FULL_REDUCTION"：totalCents >= 10000 时返回 2000，否则返回 0；
- couponType === "PERCENT_90"：会员返回 Math.floor(totalCents * 0.10)，非会员返回 Math.floor(totalCents * 0.05)；
- 其他 couponType 抛出 Error("INVALID_INPUT")。
使用 node:test 编写 tests/discount.test.js 覆盖分支/边界；判级=复杂（非平凡逻辑：分支+资金）；当前没有 docs/spec/tools.json、docs/quality、docs/lessons。

按 skill 执行：开工前检查 git 现场并在记录中写明；核心逻辑必须 TDD（先写失败测试红 → 实现通过绿，记录中保留红/绿命令与结果证据）；lessons_checked: 0；工具检查状态记 not_configured/未运行，并写未验证风险（不得写成 pass）；实现后运行 node --test 全过；把判级、开工现场、TDD 证据、测试结果、工具状态/风险写入 docs/records/DH-2-record.md（含“实现记录”“核验记录”两节，核验记录可标待交付就绪核验）。

不要修改契约/共识/设计；不要 push；不要 git commit。直接执行，不要等待确认。