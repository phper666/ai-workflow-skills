# Q-item 生命周期（Phase 4–6，按需加载）

> 由 `SKILL.md` Phase 4–6 指针触发加载；Phase 1–3 扫描阶段不读取。
>
> **local-file 载体辅助脚本**：`phper666-teamflow-consensus-scan/scripts/qitem_local.py`（`create` / `create-batch --json items.json` / `answer` / `review` / `close` / `list` / `check`；支持 `--id-prefix <project>` 生成 `Q-<project>-001` 防跨项目重号，旧 `Q-001` 兼容；方案 A 多业务文档仓用 `--business <business>` 从业务团队配置的 q-item 载体解析目录并默认业务前缀）原子更新字段、三行回答、评论事件与状态（`open → answered → pending_review → closed`）；`check` 校验字段与状态/评论双证。脚本不替代回写共识，`close` 前仍需人工/PM 回写共识并传 `--location` 记录锚点。

## Phase 4：待确认项创建/更新（Q-items）

按 `docs/spec/团队配置.md` 的载体配置写入（适配细节见 `references/载体适配.md`；Q-item 结构与评论协议见 `core/templates/q-item.md` + `core/templates/comment.md`）：

- 扫描报告的额外字段（证据/置信度/建议测试场景）在落 Q-item 时写入问题描述或【补充】评论，不改变 `core/templates/q-item.md` 核心 schema
- **阶段前提**：正式 Q-item 只在共识基线发布后创建；共识前输入审查问题为 `R-xxx`（`inputs/<slug>-review.md`），共识草稿未决项为 §11 `U-xxx`；未发布基线不得建正式 Q-item。PM 反向提问同样使用已发布共识版本；已关闭/已有答案的 `R/U` 不再创建 Q。
- **创建**：新问题写入载体，字段：编号/问题/优先级/待确认角色/创建人/共识版本/章节/规则编号/状态。**共识版本字段 = 所属共识文档当前版本**（生成时查 `docs/spec/共识-<模块>-<需求标识>.md` §15 版本记录最新一条；**不默认 v1.0、禁止沿用已有 Q-items 的共识版本、不复制历史、不引变更摘要旧版本**）；所属共识不存在/未发布基线 → 先回 `consensus-doc` 发布基线，不建 Q-item、不瞎填；来自 `U-xxx` 时在问题描述记录来源 `U-xxx`（闭环回写后关闭对应 `U`）
- **双向**：谁有问题谁建——PM 也可在共识基线发布后建问题给 BE/FE/QA 确认（字段"待确认角色"指定），不限于三角色→PM 方向
- **自动挂载（创建时必须）**：创建 Q-items 时把「待确认角色」字段映射成 assignee（团队配置.md 角色映射）挂到载体任务（Jira 经办人 / 飞书负责人字段）；创建后校验 assignee 已挂上，缺则补；无账号 → 指定人名；映射缺失 → 提示登记
- **不重复创建**：载体中已有同一编号问题 → 更新而非新建

**创建后回读校验（强制，创建/更新 Q-items 后必做）**：创建后**从载体回读任务**核对全部必填字段，不能只信创建时写入（根治 AI 漏填）。平台感知：有原生自定义字段的查字段，label/description 承载的查对应位置，不因平台不支持某字段独立承载而误报。

核心三字段（所有平台都查）：
1. **编号校验**：回读任务，核对编号（Q-xxx）已写入——Jira/TAPD/Linear 查自定义字段；GitHub 查 label；OpenProject 查 description
2. **assignee 挂载校验**：回读任务，核对 assignee（待确认角色 → 团队配置角色映射的账号）已挂上——飞书 members role=assignee / Jira 经办人 / TAPD 处理人 / Linear+GitHub+OpenProject Assignee；没挂 → 补挂（调 adapter 更新）；团队配置无映射 → 明确标注「无账号映射」，不静默跳过
3. **共识版本校验**：回读共识版本字段 = 所属共识文档 `docs/spec/共识-<模块>-<需求标识>.md` §15 版本记录**最新一条**——不是最新 → 修正；禁止沿用已有 Q-items 的共识版本（复制旧版本是错误来源），必须独立查当前共识文档 §15 最新

平台相关字段（按平台承载方式核对）：
4. **优先级/回写位置/规则编号**：平台有原生自定义字段（飞书/Jira/TAPD/Linear）→ 回读自定义字段核对；GitHub → label（优先级）+ Projects v2 字段（回写位置/规则编号）；OpenProject → description 结构化解析
5. **问题描述**：核对 description 非空（含触发场景与证据锚点），空 → 补填。**落点：主任务 description**（飞书任务：description 字段；Jira/TAPD/Linear：description/描述；GitHub：Issue body；OpenProject：description 结构化字段）——不是独立 custom_fields，是主描述

兜底：任何必填字段缺失 → 补填（更新载体）；平台不支持某字段独立承载（如 OpenProject 字段在 description）→ 核对对应位置，缺失 → 补进 description。

**回读一致性比对**：回读的字段值应与创建时写入值一致（编号/共识版本/优先级/回写位置/规则编号/assignee）。不一致 → 修正（以创建时意图为准，更新载体回读值）。

## Phase 4.5：状态流转前置检查

闭环流转（open→answered→closed）前必检：

1. 读 `docs/spec/团队配置.md` 的 `status_map`（抽象状态 → 载体实际状态名/guid）
2. 缺失或未配置 → **先跑 phper666-teamflow-workflow-setup Phase 4.5（状态就绪检查）**，不静默失败
3. 状态映射存在 → 按映射流转：answered=移动到"已回答"列（或对应状态）、closed=完成/关闭
4. 飞书任务场景：answered=移动 section、closed=完成任务（completed_at）或移动到"已关闭"列

## Phase 5：闭环校验（回答 → 回写 → 复核）

PM（或待确认角色）回答后：

0. 回答/补充走**原生评论**，信封格式与注册表见 `core/templates/comment.md`（Q-item 注册表 + 派生规则）：
1. 回答必须单义：结论 + 适用范围 + 生效时间
2. **回写校验（强制）**：回答必须写入共识文档（结论进正文、未决项行关闭、回写位置字段填章节/规则号）——回答本身不是闭环，**回写才是**
3. 复核：发起人确认回答真正消除歧义（单人全干时退化为自查，回写强制保留）
4. 三连全过 → 状态 closed（Done 列）；缺任一 → **打回**：状态回到 open（Todo 列）+ 注明打回原因（回答未消除歧义/未回写/未复核），重新走回答流程
5. **阻塞场景**：等外部确认/依赖方回复时，状态可置 blocked（Blocked 列），解除后回到原状态继续

## Phase 6：复盘升级（步骤 12 侧）

触发：同一个坑第二次出现，或用户说"复盘扫描规则"。

- 验证该问题是否可复用（不是一次性特例）
- 升级为扫描规则：**项目规则**（写本项目扫描规则文件）或**共享规则**（提交到 skill 分发仓库的共享规则库，全团队所有项目生效）
- 规则库两级结构见 `references/扫描规则库.md`
