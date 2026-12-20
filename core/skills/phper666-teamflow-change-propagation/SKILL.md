---
name: phper666-teamflow-change-propagation
metadata.source: https://github.com/phper666/ai-workflow-skills
description: 团队 AI 研发工作流中的变更传播：共识文档业务规则变更后，沿规则编号定位下游影响（子需求、契约、测试场景），分级处理（纯语义跟随直接更新，破坏兼容/权限/资金/数据等争议项等责任人确认），产出影响清单并跟踪待复核闭环。当用户说"R0xx 改了，传播一下"、"共识规则变更了"、"规则改了"、"这个规则改了哪些契约受影响"、"影响清单"、"变更传播"时使用。若用户说"共识文档更新了"且语境是规则变化需要下游同步，优先本 skill（文档正文维护归 phper666-teamflow-consensus-doc）。变更摘要模板见 references/模板-变更摘要.md。
---

# 变更传播

执行工作流步骤 11：上游共识规则变化 → 影响显性化 → 下游收敛 → 复核闭环。**原则：先影响分析，再分级处理，不是全量直接改。**

## 触发

- 共识文档升版本（任何业务结论变化 = 升版本 + 变更摘要，见 phper666-teamflow-consensus-doc 纪律）
- 用户说"规则变了，传播一下"、"影响清单"
- 缺失触发痕迹时（契约/子需求引用了新规则但变更摘要无条目）：主动补生成，不静默跳过

**UI 规范变更**（`docs/ui/UI规范.md` 配色/字体/组件/布局变化）→ 沿引用定位受影响的前端实现（绑定该版本的契约/子需求/UI 类需求）→ 提示同步更新视觉；版本记录见 `docs/ui/UI规范.md` 版本记录（绑定共识版本）。

## Phase 1：变更摘要

1. 定位变更：**定点读** `docs/spec/变更摘要-<模块>.md` 最新一条 / 共识文档"本版本变更"——用 grep/ctx_search 按版本号/规则号定位，**禁全文加载**（L1 索引 `docs/spec/变更摘要.md` 只用于定位模块文件）
2. 提取：规则编号、旧结论、新结论、生效时间、变更人、变更类型
3. 变更摘要缺失 → 按 `references/模板-变更摘要.md` 生成（问清旧/新结论），**按模块分发**：详情追加到 `docs/spec/变更摘要-<模块>.md`（L2，最新在前），同时双写一行索引到 `docs/spec/变更摘要.md`（L1：日期|模块|规则#|一句话|指向模块文件）
4. 版本记录：版本行即共识文档版本索引；共识文档附录版本记录只留指针

## Phase 2：影响定位

**历史 lessons 参考（P1）**：运行 `lessons_tool.py find --repo . --module <模块> --text "<规则编号 + 变更摘要>" --tags rollback,integration,data-migration,state-machine --limit 5 --json`，读 0–3 条 active 辅助发现隐式耦合（写入影响清单「参考 lessons」）；**不替代规则引用搜索**，无命中写 `lessons_checked: 0`。

**引用图扫描（P1，确定性脚本）**：沿规则编号扫描 `docs/` 所有引用（契约/QA/设计/记录/共识/子需求等），产出影响候选并可按需生成/刷新影响清单：

```bash
python3 <skills_root>/phper666-teamflow-change-propagation/scripts/ref_scan.py scan \
  --repo . --rule <规则编号> [--rule <规则编号> ...] --json
# 从 git diff 自动发现变更规则（默认 BASE=main；可指定 origin/main 等）
python3 <skills_root>/phper666-teamflow-change-propagation/scripts/ref_scan.py scan \
  --repo . --git-diff main --json
# 首次生成影响清单
python3 <skills_root>/phper666-teamflow-change-propagation/scripts/ref_scan.py scan \
  --repo . --rule <规则编号> --write-impact
# 已有人工补齐的清单：刷新行号/引用，保留处理方式/责任人/状态
python3 <skills_root>/phper666-teamflow-change-propagation/scripts/ref_scan.py scan \
  --repo . --rule <规则编号> --refresh-impact
```

- 默认扫描 `docs/**/*.{md,yaml,yml,json,jsonc,txt}`，跳过 `影响清单-*.md` 自身；每条引用输出 `rule/kind/path/line/snippet`；
- `--write-impact` 生成的清单状态为「待复核」；责任人按 `docs/spec/团队配置.md` 角色映射自动填（api/design/records→be，qa→qa，其它→pm；无映射则「待指派」）；已存在文件默认不覆盖（保护人工补齐的责任人/状态），需 `--force`；
- `--refresh-impact` 对已存在清单重算引用行号/路径，保留已有「处理方式/责任人/状态」，缺失文件按新建处理；新出现的引用行默认「待评估/待指派/待复核」；
- `--git-diff [BASE]` 从 `git diff <BASE> -- docs` 的增删行提取 `CON-R-*` 规则编号（可与 `--rule/--rules-file` 合并去重）；
- AI 仍需补充脚本扫不到的外部载体（PM 工具子需求/ticket）并交责任人确认；脚本失败/编号未登记 → 退化人工 grep + 全量通知确认。

沿规则编号找引用（AI 做，人确认）：

- `docs/api/` 契约文档中引用该规则编号的接口/场景
- 子需求（PM 工具）绑定该规则编号的条目
- 测试场景（契约"联调与测试场景"表 / QA 测试矩阵）
- 其他共识文档交叉引用（跨模块）
- 引用缺失/编号未登记 → 退化为全量通知 + 人工确认影响清单（不建图谱系统）

## Phase 3：分级处理

| 变更类型 | 处理 |
|:---------|:-----|
| 纯语义跟随（字段/规则描述变化，无争议，不破坏兼容） | **AI 直接自动更新**受影响契约（按 phper666-teamflow-story-to-contract 的幂等更新语义，不产生 -v2 副本） |
| 破坏兼容（接口路径/字段删除、类型变化） | 等责任人确认（受影响契约的经办人），列兼容影响说明 |
| 涉及权限 / 数据 / 资金 / 状态机 / 事务 / 隔离 | 等责任人确认，先改共识再改契约的顺序强制 |
| 跨模块 | 列协调事项 + 责任人 + 截止时间 |

- 责任人 = 受影响契约/ticket 的经办人（查 `docs/spec/团队配置.md` 角色映射）；无经办人 → 标"无负责人"交 PM 指派
- 只有被引用到的模块的责任人介入，**不是全员**；灵活调配团队中一人可负责多模块

## Phase 4：重跑编排（不复制逻辑）

- 受影响契约 → 按 `phper666-teamflow-story-to-contract` 的"重复执行语义"重跑收敛（幂等、零语义 diff）
- 受影响子需求/验收 → 按 `phper666-teamflow-consensus-scan` 的闭环语义更新 Q-items（如验收标准变化产生新问题）
- 受影响测试场景 → 更新契约测试矩阵表，标"待复核"

## Phase 5：影响清单 + 待复核闭环

产出影响清单（追加到对应模块文件 `docs/spec/变更摘要-<模块>.md` 或独立文件 `docs/spec/影响清单-<编号>.md`，**不堆进 L1 索引**）：

```
# 影响清单（{规则编号} 变更）
| 受影响产物 | 路径/ticket | 处理方式 | 责任人 | 状态 |
|:-----------|:------------|:---------|:-------|:-----|
| DH-12 契约 | docs/api/{platform}-dh-12-api-contract.md | 已自动更新 | 张三 | 已确认 |
| DH-15 契约 | docs/api/{platform}-dh-15-api-contract.md | 待复核 | 张三 | 待复核 |
| QA 测试矩阵 T-023 | （契约内） | 待复核 | 王五 | 待复核 |
```

- 责任人确认后解除待复核（在载体/清单中记录确认）
- **复核完成前，受影响产物不得宣称交付完成**
- 变更相关 Q-items 状态同步更新（受影响规则对应的条目）

## 产出确认

汇报：变更摘要、影响清单（数量/类型/责任人）、已自动更新的、待复核的、以及需要人工拍板的争议项列表。
