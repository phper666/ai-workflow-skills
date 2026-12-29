# PM/SCM 载体接入配置（workflow-setup 适配）

由 `phper666-teamflow-workflow-setup` 在 Phase 1 / 4 / 4.5 按需加载；核心 skill 只保留抽象步骤，本文件保存各 PM/SCM 载体的具体检测、初始化和状态检查命令。

## Phase 1：环境检测与项目载体段

按当前会话工具决定载体（**Q-items 载体 = 团队现有 PM 平台，推广阻力最小**）：
- Jira MCP → Jira（q-item 子任务）；TAPD → TAPD（缺陷类型+自定义字段）；Linear → Issue+label；GitHub Issues → Issue+labels+Projects v2；`OPENPROJECT_URL`+`OPENPROJECT_API_KEY` → OpenProject（自定义类型“待确认项”）
- 飞书任务模块（`create_task/get_task` 或 lark-cli 可用）→ 飞书任务清单（双清单，推荐轻量团队）；飞书 MCP → 飞书多维表格（无 PM 平台团队默认）
- 用户明确指定 → 指定优先于检测；载体地址与角色映射写入 `docs/spec/团队配置.md`（不存在则创建）

项目载体段写入格式：

```markdown
## 项目载体
- platform: <lark-task | jira | tapd | linear | github | openproject>
- ticket 载体: { idType: <tasklist_guid | projectKey | repo | workspaceId | teamId>, id: "<标识>" }
- q-item 载体: { idType: <同上>, id: "<标识>" }
```

- `platform` 用统一枚举值（见 `adapters/carrier/README.md`）；`idType` 为飞书 `tasklist_guid`/Jira `projectKey`/GitHub `repo` 等。
- **GitHub Issues 仓库选择（推荐）**：独立文档仓布局（A）下，`ticket 载体` / `q-item 载体` 同指向文档仓（如 `{ idType: repo, id: "<owner>/project-docs" }`），用 label 区分 `q-item`/ticket；不要挂到单独 BE 代码仓（耦合 BE 仓且 FE/多仓割裂）。GitHub 无原生父子层级，当前适配器把子任务表示为父 issue 内 task list；独立跨仓 dev issue 不在当前支持范围。
- 仅支持新格式 `{ idType, id }`；无 idType 的旧格式不兼容。

## Phase 4：Q-items 载体配置

按 Phase 1 载体初始化（字段映射/细节见 `phper666-teamflow-consensus-scan/references/载体适配.md`；通用字段：编号/问题/优先级/待确认角色/创建人/共识版本/章节/规则编号/状态/回答/回写位置/复核人/创建时间）：

- **飞书多维表格**：建“待确认项”表（编号/问题/回答/回写位置=文本；优先级/待确认角色/状态/共识版本=单选；创建人/复核人=人员或文本；章节/规则编号=文本；创建时间=日期）
- **飞书任务清单（双清单，全自动初始化 lark-cli）**：建 `{项目名}` 与 `{项目名}-q-item` 清单（`task tasklists create --data '{"name":"{项目名}"}'` / `task tasklists create --data '{"name":"{项目名}-q-item"}'`，记 guid）；`task custom_fields create`（resource_type=tasklist + resource_id=清单 guid）：ticket 清单 优先级(P0/P1/P2)/类型(Story/Bug/Task)/规则编号；q-item 清单 优先级(P0/P1/P2)/状态(open/answered/closed 或看板列)/编号/共识版本/规则编号/回写位置；选项 guid 保存映射到团队配置；API 不可用（缺授权）→ 降级 extra JSON 承载；工具映射见 `feishu-task.md`
- **Jira**：约定 q-item 子任务类型 + 自定义字段；**TAPD**：缺陷类型“待确认项”+自定义字段；**Linear**：Issue + label `q-item` + 自定义字段；**GitHub**：Issue + labels + Projects v2 字段；**OpenProject**：自定义工作项类型“待确认项”（UI 添加：管理→工作包类型→新建），优先级 P0/P1/P2（可选）
- 载体地址写入 `docs/spec/团队配置.md` 的「项目载体」段（`platform` + `ticket 载体` / `q-item 载体` 各 `{idType, id}`；新接入按结构化段写）

## Phase 4.5：状态就绪检查

载体建好后必检（清单见 `phper666-teamflow-consensus-scan/references/载体适配.md` 状态就绪检查章节）：

- **统一 6 态模板**：`Backlog → Todo → In Progress → Verify → Done` + `Blocked`；**ticket**：完整走 6 态；**Q-items 映射**：open=Todo、answered=Verify、closed=Done，Blocked 对 q-item 同样有效，复核不通过 Verify→Todo 打回
- **飞书任务清单**：`sections list` 查看板列——默认 6 列即满足，缺列才 `sections create`；⚠️ 新清单自带空名默认列 → **patch 改名为第一个必需态（Todo）再建其余缺失列**，**不要删除默认列**（sections delete 是 high-risk-write，需用户 `--yes` 确认，agent 不得自行确认）；目标恰好 6 列无多余
- **飞书多维表格**：查状态字段单选选项，缺则补 6 选项；**OpenProject/Linear**：默认已含必需态，用默认映射不建；**Jira**：查工作流，缺则提示用户配置（无法 API 创建）；**GitHub**：answered 需 label `q-answered`，缺则自动建
- 结果写入 `docs/spec/团队配置.md` 的 status_map（抽象状态 → 载体实际状态名/guid），供 `phper666-teamflow-consensus-scan` 闭环使用；缺失且无法自动补（Jira）→ 明确告知用户配置后重跑本阶段
