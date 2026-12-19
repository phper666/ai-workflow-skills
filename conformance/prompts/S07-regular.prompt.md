你是技术方案设计者。请读取并严格遵循 {skill_root}/core/skills/phper666-teamflow-tech-design/SKILL.md。项目使用 local-file 载体，不要调用外部 MCP。任务：需求 m2（商品标签 CRUD：单模块 catalog，新增/查看/删除标签，无状态机、无外部集成、无契约变更；契约已冻结 docs/api/jira-DH-31-m2-api-contract.md，PRD docs/prd/2026-12-19-m2-tag-prd.md）。

请按 skill 完成判级与工程基线三问（git 现场、脚手架、测试框架核验）；将判级结论、一句理由与工程基线三问复核写入 docs/records/DH-31-grading.md 作为 Gate C 判级留痕；按判级结果执行后续动作（若判级为常规，应跳过技术方案，不要生成 docs/design/ 下任何方案；若判级为复杂，才按 skill 产出方案并冻结）。

不要实现业务代码；不要修改契约/PRD/共识/测试文件；不要安装依赖；不要提交 git。直接执行，不要等待确认。