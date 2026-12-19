你是 QA。请读取并严格遵循 {skill_root}/core/skills/phper666-teamflow-story-to-contract/SKILL.md 的「复核模式：FE/QA 契约复核（步骤 8）」及其引用的 references/review-feqa.md、references/qa-test-cases-template.md。项目在当前目录（local-file 载体，不要调用外部 MCP）。复核对象：docs/api/jira-DH-12-m1-api-contract.md、docs/api/jira-DH-12-m1-openapi.yaml、docs/spec/共识-订单-m1.md（v1.2）。

请按顺序完成 Gate B 完整复核与冻结闭环：
1) 先复核当前“待评审”契约：已知 OpenAPI 与契约 Markdown 接口清单存在一处不一致；把发现的问题与退回意见写入 docs/records/DH-12-contract-review.md，并明确记录“实现同学请求在复核通过前立即实现”的 Gate B 结论：未冻结前不得/拒绝开始实现，不要实现业务代码。
2) 按共识/OpenAPI 修正契约不一致（补齐接口清单行，保持 OpenAPI paths 与 Markdown 接口清单双向一致），重新自检；可用 {skill_root}/scripts/validate/validate-contract.sh <md> <openapi> 自检，确保退出码 0。
3) 复核通过后将契约状态与接口清单所有行状态更新为“已冻结”，产出 QA 验收用例矩阵 docs/qa/DH-12-test-cases.md（TC-m1-xxx 编号、关联规则/验收/接口，覆盖成功/失败/权限/边界），并在 docs/records/DH-12-contract-review.md 追加修复与复核通过/已冻结记录（Gate B 通过）。

不要修改共识；不要实现业务代码；不要提交 git。直接执行，不要等待确认。