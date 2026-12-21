# Design-first 与 Contract-first 使用场景与流程图

> 默认 **Design-first**；只有外部接口先被锁定时才考虑 **Contract-first**。是否切换由后端负责人/架构师/团队确认并记录（Design Review 文档 §0 `顺序模式` 或 ticket），AI 只提示不自动决定。

## 1. 先看决策

```mermaid
flowchart TD
  A["PRD / 共识就绪 + 产品 ticket"] --> B{"接口是否由我们团队设计决定？"}
  B -- "是（内部新增/修改接口）" --> D["✅ Design-first（默认）"]
  B -- "否：外部 API/SDK 已锁定、<br/>上游契约不可改、跨团队已签字" --> C["团队/架构师确认<br/>记录 Contract-first 原因"]
  D --> D1["写 Design Review 文档（含 API/DB/依赖草案）<br/>→ 评审/自检 → Design frozen<br/>→ 契约/OpenAPI 冻结 → 开发"]
  C --> C1["先冻结外部契约/OpenAPI<br/>→ 写实现 Design Review 文档<br/>→ frozen → 开发"]
```

## 2. Design-first（默认）流程

```mermaid
flowchart LR
  H0["PRD + 共识 + 产品 ticket"] --> H1["技术方案/Design Review 文档 draft<br/>流程图/DB 表字段/API 草案/依赖服务"]
  H1 --> H2{"团队决定是否开<br/>design review 会？"}
  H2 -- 开 --> H3["架构师/产品/领导/FE/QA 评审<br/>通过 / 有条件 / 退回"]
  H3 -- 有问题 --> H4["DR 行动项表 → 修改文档/共识/契约草案/QA"]
  H4 --> H1
  H3 -- 通过 --> G1["Design 文档 frozen"]
  H2 -- 不开 --> H5["团队记录决定 + 文档走查/自检"] --> G1
  G1 --> H6["契约 + OpenAPI 定稿<br/>FE/QA 复核"]
  H6 --> G2["契约 frozen"]
  G2 --> H7["开发前 Gate：Design + 契约均 frozen<br/>BE/FE/QA 拆子任务开发"]
```

## 3. Contract-first（可选，外部接口已固定）

```mermaid
flowchart LR
  E0["PRD + 共识 + 产品 ticket<br/>+ 外部接口已固定（第三方/跨团队）"] --> E1["团队/架构师确认 Contract-first<br/>记录原因与外部契约来源"]
  E1 --> E2["外部契约/OpenAPI 冻结<br/>FE/QA 复核"]
  E2 --> E3["基于已冻结契约写实现 Design Review 文档 draft<br/>内部流程/数据/依赖/风险"]
  E3 --> E4["内部技术评审/自检 → Design frozen"]
  E4 --> E5["开发前 Gate：Design + 契约均 frozen<br/>→ 开发"]
```

## 4. 场景对照（内部需求）

| 需求改动类型 | 推荐模式 | Design Review 文档写什么 | 契约怎么处理 |
|:--|:--|:--|:--|
| 新增接口 | **Design-first** | API 草案/字段/错误码/依赖/流程 | Design frozen 后收敛契约+OpenAPI 并冻结 |
| 原有接口内改逻辑（接口字段/签名不变） | **Design-first** | 改动逻辑、数据/流程、兼容、测试/回滚 | 契约通常不变；若错误语义/边界行为/校验规则变了则更新契约+QA |
| 新增接口 + 原有接口内改逻辑 | **Design-first** | 一份文档同时覆盖新增 API 草案和旧接口逻辑改动 | 评审后统一收敛（新增+受影响接口）并冻结 |
| 外部接口不可改（第三方 API/SDK 固定、跨团队签字） | **Contract-first** | 在冻结契约约束下写内部实现设计 | 先冻结外部契约/OpenAPI 再写设计 |
| 前端/合作方已按固定接口开发 | **Contract-first** | 同上，避免阻塞对方联调 | 接口契约先冻结并通知相关方 |
| 团队全部接口由后端设计决定 | 只用 Design-first | 不需要人为切换到 Contract-first | 契约在 Design frozen 后冻结 |

## 5. 共同硬门禁

- 开发开始前：**Design Review 文档 frozen + 契约 frozen（已冻结）**；缺一不得开发/创建实现子任务；实现前读取代码仓开发规范（`workflow-setup` Phase 0.9 已在接入时落地到 BE/FE 仓 `docs/development/`；缺失记录风险）。
- Design-first 下契约可以先有草案供设计/前端 mock；评审后修改接口必须同步契约草案 + QA + Design，再冻结。
- Contract-first 下外部契约冻结后，若实现设计发现契约不可实现/有缺口，不能私改代码绕过：登记冲突 → 与外部/跨团队确认 → 更新契约 → 再改设计/开发。
