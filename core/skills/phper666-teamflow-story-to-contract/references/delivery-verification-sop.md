# 交付核验 SOP（步骤 10）

> 适用：用户报告开发完成/提测，要求按契约核验（如“DH-12 开发完了，核验”“提测，按契约核验”）。

## 核验前 lessons 检索（P0）

运行 `lessons_tool.py find --repo . --module <模块> --text "<需求摘要>" --tags testing,error-handling,security,rollback --limit 10 --json`，读命中 0–3 条 active 作为已知失败模式/回归 checklist；核验记录写 `参考 lessons: L-xxxx` 或 `lessons_checked: 0`（不全量加载；`promoted_to` 非空优先读目标规则/测试）。

## 五层核验（同一趟跑完，顺序固定）

### ① 设计核验（对照技术方案）

所有产品需求均有 `docs/design/<id>-<module>-{prd_slug}-design.md` Design Review 文档（复杂完整版/常规精简版）：用代码证据逐项核验方案设计、决策、接口/数据、关键流程、风险/回滚落地；输出偏离清单（每处差异 + 处理结论：有意偏离 → 更新技术方案 + 记录理由，方案跟随实现合法但必须显式；无意偏离 → 修实现）；结论写入技术方案“核验记录” / 变更记录章节。文档缺失或仍为 draft 未 frozen → 阻断设计核验。

### ② 契约核验（对照契约）

用代码 + migration 两层证据逐项核验接口路径/字段/错误码/权限/幂等/状态机；输出偏差清单（修实现 / 走变更流程更新契约——**不能口头绕过文档**）；QA 按 `docs/qa/<id>-test-cases.md`（兼容 `docs/qa/<id>-<slug>-test-cases.md`）执行验收用例（接口级覆盖契约“联调与测试场景”表，核心路径+错误路径+兼容，PASS/FAIL+证据，结果与缺陷链接在 QA 报告/核验记录）；核验通过后必须填写契约“完成记录”章节（交付/验证/构建/发布结果，要有证据），并清理契约追踪/协调事项等元信息中的“草案/待评审”残留。

### ③ PRD/业务核验（对照 PRD + 原型）

产品需求产物 = **PRD + 原型**（UI 类），构成需求回溯链起点（复杂任务应在需求探索阶段产出，见 `phper666-teamflow-tech-design` 前置）：复杂任务 PRD/原型缺失 = **阻断**（补产后再核验，不静默放行）；常规/存量需求缺失标记“无 PRD/原型”，不阻塞但记录。

核对清单：
1. 产物存在性：PRD 存在？原型存在（UI 类）？
2. **判级匹配**：实际实现复杂度 vs tech-design 判级声明——防“该走复杂的走了常规”（是否跳过本应执行的实现纪律）。
3. **实现纪律/质量证据核对（执行钩子）**：检查 `docs/records/<id>-record.md`——测试覆盖核心路径（单测+该有的集成测试）；判级匹配；已配置工具（`docs/spec/tools.json`）结果/证据/问题处置已记录；未配置/未运行/无 runtime 是否如实记录“未验证风险”（**不因未配置/缺工具拒绝 Done**）；配置了 `security_scan` 时是否已运行且 findings 不静默忽略（未配置只记风险）；若执行代码质量审查，findings 是否引用 `CQ-Sxxx/CR-xxx/lesson/工具规则` 且 blocker/major 已处置（fixed 或 accepted with owner/reason）。
4. **需求落实核对**：PRD 需求逐项落实 + 原型交互/流程落实（有 PRD/原型时）。

输出核对清单结果 + 缺口 → 补做或记录偏差；有复用价值的实现决策/踩坑写入“决策与踩坑”章节（可复用才写，不写过程叙述）并同步候选 lessons（`phper666-teamflow-lesson-deposit` 三硬标准）。偏差处理结论必须可追踪：记录在契约变更记录中；涉及共识语义的偏差先升级共识（`phper666-teamflow-consensus-scan` 闭环）再改契约。

### ④ UI 视觉核验（对照 UI 规范）

UI 类需求（有前端实现）增加第 4 层：对照 `docs/ui/UI规范.md`（配色/字体/组件/布局）核验前端视觉实现；偏离 → 记录偏离清单 + 修复（或显式记录理由）；**UI 规范缺失 → 跳过视觉核验 + 记录风险项**（不阻断，留痕给后续建规范）。

### ⑤ QA 验收用例执行核验（对照 `docs/qa/<id>-<slug>-test-cases.md`，旧 `<id>-test-cases.md` 兼容）

1. QA 在集成后的构建/环境按用例矩阵逐条执行，记录 `PASS / FAIL / BLOCKED` + 证据（环境、构建号/commit、日志/截图/命令）。
2. FAIL → 建 Bug/Q-item（关联 TC + 严重度）→ 修复 → 重跑失败用例 + 相关回归 + 冒烟；同一缺陷修复 2 次仍未过 → 停止并升级人工。
3. 覆盖矩阵检查：验收项/关键规则 → TC 无未解释缺口；缺口显式列出并由 QA/PM 确认（接受或补测）。
4. 通过条件：无 open 的 blocker/major 缺陷；blocker 级 TC 全部 PASS（或 blocker/major 经责任人显式接受并记录理由）；覆盖缺口已说明。
5. **必须写回 QA 用例矩阵**：在 `docs/qa/<id>-<slug>-test-cases.md`（旧 `<id>-test-cases.md` 兼容）写入执行环境/构建号或 commit、每条 TC 的 `PASS/FAIL/BLOCKED`+证据链接、PASS/FAIL/BLOCKED 统计、缺陷闭环、覆盖缺口与 QA 结论/日期；同时可汇总进 `docs/records/<id>-record.md` 核验记录节；未通过 → 留 Verify，不 Done。不得只写独立核验记录而让 QA 矩阵保持“未执行”。

## 元信息回写（必须，交付核验收尾）

- **QA 用例矩阵（无论通过/不通过都必须写回）**：环境/构建号或 commit、逐 TC 结果与证据、统计、缺陷闭环、覆盖缺口、QA 结论/签字日期回写到位；元信息“契约冻结状态”保持“已冻结”。
- **核验通过时**：契约状态保持 `已冻结`、接口清单全行 `已冻结`；`完成记录` 必须补齐交付/验证/构建/发布结果及证据；清理需求追踪/协调事项等处的“草案/待评审”残留；local-file 工单从 Verify 移到 Done：`python3 scripts/ticket_ai.py status --repo . --ticket-key <T-xxx> --status Done --confirm`（ticket 实体由 Phase 9 或 `ticket_ai.py` 创建；不存在时先创建/关联，不得跳过）；外部载体按 `phper666-teamflow-consensus-scan/references/载体适配.md` 映射更新。
- **核验不通过时**：契约 `完成记录` 不得虚填交付/发布结果，保持核验失败状态或留待修复；工单留 Verify；缺口/偏差写入核验记录与 QA 矩阵（FAIL/BLOCKED + 证据）。
- **核验记录**：`docs/records/<id>-record.md` 的核验记录或独立交付核验记录写结论、五层结果、偏差/残余风险与回写位置。
- **校验**：写回后跑 `validate-contract.sh`/`validate-record.sh`（有对应校验）并 `git diff --check`；通过时确认 QA 矩阵无“未执行/待执行”残留、契约完成记录无“草案/未填写”残留。

## 通过公式、工具与状态

**核验通过 = 设计核验无偏离（或已显式记录）+ 契约核验零偏差 + ③ 核对清单无阻断项**（复杂任务 PRD/原型已补产、判级匹配、实现/质量证据记录完整；未配置工具的风险已如实记录，不阻断）+ **④ UI 类需求视觉核验无阻断偏离（或已记录）** + **⑤ QA 用例执行满足通过条件**，之后才可宣称交付完成、进入沉淀。

**说明**：工具检查是可选项——`docs/spec/tools.json` 未配置/工具未安装/无 runtime **不阻断 Done**，只记录未验证风险；客户在 CI/提交后钩子设强制门禁则由客户环境决定是否拦截。

**核验通过 → 更新 ticket 状态**：从 Verify 移到 Done（更新载体，按 `phper666-teamflow-consensus-scan/references/载体适配.md` 映射）——核验落地动作，不是随便改状态。**核验不通过 → 留在 Verify + 记录缺口**（偏差清单/待修复项），不移 Done。核验通过后 → 提示用户走 `phper666-git-pr` 提 PR 合并（顺序 A：核验通过才进主分支），合并后按 git-pr 清理分支与 worktree。
