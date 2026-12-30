---
description: 手动创建 Q-item（待确认项；读取团队 Q-items 载体配置，收集字段→查重→预览→确认→创建→回读；local-file 用 qitem_local.py，外部载体走 adapter）
---
用户通过 `/workflow-create-qitem` 或自然语言「创建 Q-item / 记一个待确认项」触发。参数：`$ARGUMENTS`

Q-item 通常由 `phper666-teamflow-consensus-scan` 扫描自动创建；本命令只用于人工主动创建，不自动回答问题/关闭 Q-item/改共识/commit/push。

1. 加载 `phper666-teamflow-consensus-scan`（读 `references/载体适配.md`、`references/qitem-lifecycle.md` 如存在）；定位文档仓与业务：
   - 当前目录或父目录含 `workflow.config.json`/`docs/spec/团队配置.md` → 文档仓；当前是代码仓时用 `.workflow/local-docs.json` 或 `layout_setup.py where` 找；找不到/多业务歧义时用提问工具问，不猜。
   - 读 `docs/spec/团队配置.md` 的 `q-item 载体`（`{idType,id}`）、`## 发布环境` 如需、成员目录/roles。
2. 从 `$ARGUMENTS` 解析字段；缺失关键项逐项用提问工具问（一次只问缺的，不猜）：
   - 模块、需求标识（`--req`）、发起视角 `view`（BE/FE/QA/PM）
   - 待确认角色 `answer-role`（PM/BE/FE/QA；谁需要回答）
   - 标题（一句话）、问题（含触发场景/待确认点）
   - 优先级（P0/P1/P2，默认按用户输入；未给写 P2 还是待确认按团队约定，不猜）
   - 共识版本（`consensus-version`，必须；未给可从当前共识/输入查或问用户）
   - 契约影响（BLOCKER/MAJOR/MINOR，可选）
   - 章节/规则编号（`section`/`rule`，可空）、回写位置（`writeback`，强制：共识文档章节/规则号）
   - 关联 Story（`--parent-story <STORY-KEY 或 URL>`；Jira q-item 子任务挂在父需求下，建议要求提供；其他载体可选记录；有需求标识（slug）时可先读 `docs/spec/inputs/<slug>.json` 的 `ticket` 映射向用户展示建议并确认，不猜）
   - 创建人（`created-by`，默认当前用户/操作者）、复核人（可选）
3. 查重与编号：local-file 用 `qitem_local.py --repo <docs-repo> [--business id] list` 查已有 Q 编号/相似问题；外部载体用 adapter `listItems`/搜索。编号沿用团队规则（`Q-001` 或业务前缀 `Q-<prefix>-001`，不能复用已有编号）；发现高度相似先向用户确认是否仍要新建。
4. 生成 Q-item 草稿与目标载体（标题/字段/编号），展示将执行操作；要求用户明确确认（如回复 `y`）后才创建。
5. 创建：
   - **local-file**：
     ```bash
     python3 <skills_root>/phper666-teamflow-consensus-scan/scripts/qitem_local.py \
       --repo <docs-repo> [--business <id|alias>] create \
       --module <模块> --req <需求标识> --view <BE|FE|QA|PM> --answer-role <角色> \
       --title "<标题>" --question "<问题>" --priority <P0|P1|P2> \
       --consensus-version <版本> [--section <章节>] [--rule <规则号>] \
       [--writeback "<回写位置>"] [--parent-story <STORY-KEY 或 URL>] \
       [--created-by <创建人>] [--id-prefix <业务前缀>]
     ```
     执行后回读该 Q-item 文件确认编号/状态 open/字段完整（`关联 Story` 写入文件）；已存在编号不覆盖（`--force` 不用）。
   - **外部 PM 载体**：按 `phper666-teamflow-consensus-scan/references/载体适配.md` 与对应 carrier adapter 的 `createItem` 语义创建（按平台字段映射：编号/问题/优先级/待确认角色/创建人/共识版本/章节/规则编号/回写位置/状态 open/关联 Story）；Jira q-item 子任务传 parent 挂父需求（缺父 Story 先问）；其他载体不支持 parent 时把 `关联 Story: <key/url>` 写入描述/自定义字段/回写位置并在汇报说明，不得静默丢弃；创建后回读 key/URL；失败输出载荷/错误，不盲重试。
6. 汇报 Q-item 编号/路径/URL、状态（open）、已填字段与待补项；不自动回答/复核/关闭/commit/push。
