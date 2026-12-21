# AI 工单拆解 SOP（产品 ticket + BE/FE/QA 子任务）

> 目标：让 AI 读取已确认的 PRD/共识/Design/契约/QA，自动生成并（在授权与 adapter 就绪时）创建**产品需求 ticket + BE/FE/QA 子任务**，并回读校验、防重复、留链接。
>
> 当前落地状态：`story-to-contract` 已内置「后端实现子任务预览 → 确认 → 创建 → 回读」流程；**产品 ticket、FE/QA 子任务的自动创建按本 SOP 扩展**（需要配置对应工单平台 adapter/凭证/写权限）。未配置 adapter 时只输出草稿清单，由人工在工单平台建单。

## 0. 前提与安全边界

1. 工单平台已写入 `docs/spec/团队配置.md`，且平台 adapter 实现 `readItem` / `createItem` / `listItems` / `addComment`（见 `adapters/carrier/interface.md`）；自研平台需补 adapter；
2. 认证环境变量/凭据由人来配置，不写入仓库、不输出到日志；
3. **当前实现状态（诚实说明）**：`docs/spec/团队配置.md` **尚未定义工单自动创建配置字段**，现有 `story-to-contract` 只对后端子任务做“预览 → 用户确认 → 创建 → 回读”，产品 ticket/FE/QA 子任务自动创建尚未实现。即本 SOP 的“默认预览确认”是当前唯一行为，不能通过配置直接变成全自动；
4. 若要支持可配置策略，建议后续在 `docs/spec/团队配置.md` 增加：
   ```yaml
   ticket_automation:
     product_ticket: confirm   # confirm（默认） | auto（显式授权）
     subtasks: confirm         # confirm（默认） | auto（显式授权）
     close_ticket: never       # 固定 never，禁止自动关闭/改 Done
   ```
   未配置/读取失败一律回退 `confirm`；`auto` 仅项目级显式配置且用户书面授权后生效；任何模式都禁止自动关闭父 ticket/子任务；
5. **禁止猜测负责人、优先级、标签、项目字段**——必须来自团队配置/用户确认；负责人未确定可先留空并标注；
6. 创建前必须先查已有父/子 ticket 防重复；创建后必须回读校验；写操作失败不盲重试。

## 1. 输入

- 需求标识（slug）与产品需求 ticket（可选；不存在则先创建草稿）
- PRD/原型链接
- 共识文档路径 + 版本（Gate A 通过）
- Design Review 文档路径/状态（frozen）
- 契约 md + OpenAPI（冻结或待冻结状态按模式判断）
- QA 验收用例矩阵路径
- `docs/spec/团队配置.md`（角色映射/负责人/载体标识）
- 代码仓链接（BE/FE 仓库、分支/PR 约定）

## 2. 标准流程

```text
1. 读团队配置 + 工单载体 adapter；确认当前用户/权限
2. 若产品 ticket 已存在：readItem + 读 children，先做去重检查
   若不存在：AI 生成产品 ticket 草稿（标题/描述/AC/文档链接/依赖/优先级）
            → 产品确认（或按已授权策略直接创建）→ createItem → 回读校验拿到 key/url
3. AI 读取 产品 ticket + PRD/共识/Design/契约/QA，生成 BE/FE/QA 子任务草稿表
4. 预览给产品/技术负责人/各角色负责人确认（字段、负责人、依赖、AC）
5. 检查已有同模块子任务，防重复（存在则更新/复用，不重复建单）
6. createItem(parent=product ticket, type=子任务, title/description/assignee...)
7. 回读每个子任务校验：parent 挂载、编号、标题、描述、负责人、文档链接、AC
8. 输出创建结果清单（key/url/parent/role/assignee）+ 失败/跳过项；写入记录/链接
```

## 3. 工单模板

### 3.1 产品需求 ticket（Story）

```text
标题：<模块>-<需求标识>：<一句话目标>
类型：Story（产品需求）
描述：
  ## 背景与目标
  ## 范围（做） / 非目标（不做）
  ## 验收标准（AC）
  ## 文档链接
  - PRD：<链接>
  - 共识：<路径 @ 版本>
  - Design Review：<路径>（frozen）
  - 契约/OpenAPI：<路径>
  - QA 验收用例：<路径>
  ## 依赖与风险
  ## 待确认事项 / Q-items
```

### 3.2 子任务模板

| 子任务 | 标题 | 描述必须包含 | DoD |
|:--|:--|:--|:--|
| BE | `[BE] <模块>-<需求标识>：后端实现` | 范围/接口/数据/逻辑、AC、Design/契约/QA 链接、依赖、风险 | 代码+单测/接口测试通过；实现记录；契约对齐 |
| FE | `[FE] <模块>-<需求标识>：前端实现/对接` | 页面/交互/字段/状态、Design/契约/UI 规范链接、AC、依赖 | 代码+测试/自测；联调通过；视觉规范符合 |
| QA | `[QA] <模块>-<需求标识>：测试与验收` | 测试范围、QA 用例矩阵链接、环境/数据要求、AC/风险、缺陷流程 | 用例执行 PASS/FAIL/BLOCKED + 证据；准出结论 |

## 4. AI 指令模板

### 4.1 产品 ticket 创建（草稿/预览）

```text
你是产品需求整理助手。根据已确认的 PRD <path>、共识 <path @ vX.Y>、Q-items 闭环结果、Design/契约/QA 链接，生成 1 个产品 ticket 草稿。
输出：标题、类型、描述（按 3.1 模板）、建议优先级/负责人/标签（如来源不明确写“待确认”）、所有文档链接、待确认项。
禁止编造未在文档中出现的需求；完成后只输出预览，不要直接写工单平台（除非已明确授权自动创建）。
```

### 4.2 子任务拆解（BE/FE/QA）

```text
你是技术负责人/交付助手。请根据产品 ticket <key/url>、PRD、共识 <version>、Design Review <path/state>、契约 <path>、QA 用例 <path>、团队配置 <path>，按 3.2 模板拆出 BE/FE/QA 子任务草稿。
要求：
- 每个子任务都必须有：标题、范围、依赖、AC、文档链接、DoD、建议负责人（仅用团队配置中已确认映射，否则写“待确认”）
- 检查现有子任务列表避免重复；若已有同模块子任务，输出“复用/更新”而不是新建
- 遵守 Design + 契约 frozen 的实现前置门禁；若文档未 frozen，只输出“尚不可开发”的风险提示
输出：Markdown/JSON 预览表 + 创建顺序；等确认后再调用 createItem。
```

## 5. 幂等、失败与验证

- **幂等**：创建前按父 ticket、标题/模块、现有 children、文档链接查重；重复执行应返回已有 key，不重复建单；
- **回读**：创建后必须 `readItem`/`listItems` 回读核对 parent、类型、标题、描述、负责人、链接；
- **失败**：字段/权限/网络失败输出原因与已完成清单，不重复盲重试；已创建项不删除，人工接管补齐；
- **记录**：在 `docs/records/<id>-<slug>-record.md` 或 ticket 评论记录子任务 key/url、创建人、时间、异常项；
- **非目标**：本 SOP 不自动改父 ticket 状态、不自动关闭子任务、不替代产品需求判断。
