# 项目

<!-- team-workflow:begin -->
## AI 研发工作流（已接入）

- 流程定义见全局 AGENTS.md `team-workflow` 段；未加载 → 跑 phper666-teamflow-workflow-setup 或按 README 加载
- 文档地图：docs/spec/（共识/规则索引/团队配置/tools.json/变更摘要）、docs/spec/inputs/<slug>.json（输入元数据）、docs/spec/输入索引.md（由 inputs 生成）、docs/api/（契约）、docs/qa/、docs/quality/、docs/design/、docs/prd/、docs/prototype/、docs/ui/、docs/lessons/
- 载体：Q-items 见 docs/spec/团队配置.md；工具配置见 docs/spec/tools.json（未配置/未验证风险会记录）
- 设计与评审（Design-first）：所有产品需求必产共识/契约/QA/Design Review 四件套；新需求使用 `phper666-teamflow-tech-design/references/design-review-template.md`（含流程图/数据库表字段设计/API 接口与数据结构/依赖服务与上下游）；评审通过/frozen 后再冻结契约；开发前 Design Review 文档与契约均须 frozen；外部接口固定可 Contract-first
- 项目专属：order-cancel-service（Python 3.10+，标准库，后端 HTTP API）；开发规范见 `docs/development/backend-development-conventions.md`；FE N/A（无前端代码仓）；单测 `python3 -m unittest discover -s tests -q`；CI 见 `.github/workflows/ci.yml`；未配置 `docs/spec/tools.json`（工具检查未验证风险，后续可补配）
<!-- team-workflow:end -->
