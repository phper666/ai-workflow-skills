# 交付核验 SOP（步骤 10）：交付就绪核验 + 上线验收

> 顺序 B：**开发完成 → 交付就绪核验（合并前）→ 提 PR/合并 → test/staging QA + 上线验收（合并后）→ ticket Done**。
> 适用：用户报告开发完成、准备提 PR（交付就绪核验），或 PR 已合并部署 test/staging、QA 已执行（上线验收）。

## 核验前 lessons 检索（P0）

运行 `lessons_tool.py find --repo . --module <模块> --text "<需求摘要>" --tags testing,error-handling,security,rollback --limit 10 --json`，读命中 0–3 条 active 作为已知失败模式/回归 checklist；核验记录写 `参考 lessons: L-xxxx` 或 `lessons_checked: 0`（不全量加载；`promoted_to` 非空优先读目标规则/测试）。

## 阶段一：交付就绪核验（合并前，PR 门禁）

目的：确认 feature 分支实现与设计/契约/PRD/UI 一致、质量证据齐全，可以进入 PR 合并；**本阶段不执行 QA 环境用例、不写发布结果、不把 ticket 移 Done**。

### ① 设计核验（对照技术方案）

所有产品需求均有 `docs/design/<id>-<module>-{prd_slug}-design.md` Design Review 文档（复杂完整版/常规精简版）：用代码证据逐项核验方案设计、决策、接口/数据、关键流程、风险/回滚落地；输出偏离清单（每处差异 + 处理结论：有意偏离 → 更新技术方案 + 记录理由，方案跟随实现合法但必须显式；无意偏离 → 修实现）；结论写入技术方案“核验记录” / 变更记录章节。文档缺失或仍为 draft 未 frozen → 阻断设计核验。

### ② 契约核验（对照契约）

用代码 + migration 两层证据逐项核验接口路径/字段/错误码/权限/幂等/状态机；输出偏差清单（修实现 / 走变更流程更新契约——**不能口头绕过文档**）。契约状态必须为 `已冻结`、接口清单全行 `已冻结`；核对 QA 用例矩阵已按契约“联调与测试场景”定稿（见⑤），**不要求本阶段已执行 QA、不提前填写发布结果**。核验通过后清理契约追踪/协调事项等元信息中的“草案/待评审”残留；契约“完成记录”的构建/发布结果留到阶段二上线验收回写。

### ③ PRD/业务核验（对照 PRD + 原型）

产品需求产物 = **PRD + 原型**（UI 类），构成需求回溯链起点（复杂任务应在需求探索阶段产出，见 `phper666-teamflow-tech-design` 前置）：复杂任务 PRD/原型缺失 = **阻断**（补产后再核验，不静默放行）；常规/存量需求缺失标记“无 PRD/原型”，不阻塞但记录。

核对清单：
1. 产物存在性：accepted 输入基线存在（`docs/spec/inputs/<slug>.json`，不兼容无 inputs 元数据的旧路径）？PRD 存在？UI 类原型存在（accepted 原型基线）？非 UI 需求原型标记 `not_applicable`。
2. **判级匹配**：实际实现复杂度 vs tech-design 判级声明——防“该走复杂的走了常规”（是否跳过本应执行的实现纪律）。
3. **实现纪律/质量证据核对（执行钩子）**：检查 `docs/records/<id>-record.md`——测试覆盖核心路径（单测+该有的集成测试）；判级匹配；已配置工具（`docs/spec/tools.json`）结果/证据/问题处置已记录；未配置/未运行/无 runtime 是否如实记录“未验证风险”（**不因未配置/缺工具拒绝通过**）；配置了 `security_scan` 时是否已运行且 findings 不静默忽略（未配置只记风险）；若执行代码质量审查，findings 是否引用 `CQ-Sxxx/CR-xxx/lesson/工具规则` 且 blocker/major 已处置（fixed 或 accepted with owner/reason）。
4. **需求落实核对**：PRD 需求逐项落实 + 原型交互/流程落实（有 PRD/原型时）。

输出核对清单结果 + 缺口 → 补做或记录偏差；有复用价值的实现决策/踩坑写入“决策与踩坑”章节（可复用才写，不写过程叙述）并同步候选 lessons（`phper666-teamflow-lesson-deposit` 三硬标准）。偏差处理结论必须可追踪：记录在契约变更记录中；涉及共识语义的偏差先升级共识（`phper666-teamflow-consensus-scan` 闭环）再改契约。

### ④ UI 视觉核验（对照 UI 规范）

UI 类需求（有前端实现）增加第 4 层：对照 `docs/ui/UI规范.md`（配色/字体/组件/布局）和 accepted 原型基线（`inputs/<slug>.json` 中原型 README/屏幕映射）核验前端视觉实现；偏离 → 记录偏离清单 + 修复（或显式记录理由）。**有 accepted 原型时不得静默跳过视觉核验**；UI 规范缺失先由 `consensus-doc`/`tech-design` 补规范，或明确记录阻断/已接受风险；非 UI 或无原型且已记录不适用时才可跳过并留痕。

### ⑤ QA 用例矩阵就绪检查（只检查用例与覆盖，不执行）

1. QA 用例矩阵存在且已按契约冻结定稿：`docs/qa/<id>-<slug>-test-cases.md`（旧 `<id>-test-cases.md` 兼容；契约冻结状态 `已冻结`）。
2. 覆盖矩阵检查：验收项/关键规则/契约场景 → TC 无未解释缺口；缺口显式列出并由 QA/PM 确认（接受或补测）。
3. 本阶段只要求用例矩阵就绪；**QA 执行、PASS/FAIL/BLOCKED 记录和缺陷回归留到合并后的阶段二**。

### 阶段一通过条件与回写

**交付就绪 = ① 无阻断偏离 + ② 契约零偏差/已显式记录 + ③ 核对清单无阻断项 + ④ UI 无阻断偏离（或已记录） + ⑤ QA 矩阵就绪**。

- **通过时**：在 `docs/records/<id>-record.md` 的 `## 核验记录` 写入：
  ```markdown
  ### 交付就绪核验（合并前）
  - 结论：通过
  - 设计/契约/PRD/UI/QA 矩阵就绪：<逐项结果>
  - 偏差与残余风险：<无/说明>
  ```
  **ticket 保持 Verify（不移 Done）**；随后运行 `scripts/merge-readiness.py` 并走 `phper666-git-pr` 提 PR/合并。代码或契约在 review 后再改动 → 重跑受影响的就绪检查。
- **不通过时**：把缺口/偏差写入核验记录，ticket 留 Verify，缺口修复前不提 PR 合并；不修改设计/契约/PRD/QA 文件（除非走对应复核/变更流程）。
- **工具检查**：未配置/未安装/无 runtime 不阻断，只记“未验证风险”；已配置的 `security_scan` findings 不得静默忽略。

## 阶段二：上线验收（合并后，最终 Done）

前置：PR 已合并，构建已部署 test/staging，QA/产品可验证。**本阶段才执行 QA 用例、回写构建/发布结果并关闭 ticket。**

### ⑥ QA 验收用例执行核验（对照 `docs/qa/<id>-<slug>-test-cases.md`，旧 `<id>-test-cases.md` 兼容）

1. QA 在集成后的构建/环境按用例矩阵逐条执行，记录 `PASS / FAIL / BLOCKED` + 证据（环境、构建号/commit、日志/截图/命令）。
2. FAIL → 建 Bug/Q-item（关联 TC + 严重度）→ 修复 → 重跑失败用例 + 相关回归 + 冒烟；staging 实现 bug 走 `phper666-teamflow-bugfix`；同一缺陷修复 2 次仍未过 → 停止并升级人工。
3. 覆盖矩阵检查：验收项/关键规则 → TC 无未解释缺口；缺口显式列出并由 QA/PM 确认（接受或补测）。
4. 通过条件：无 open 的 blocker/major 缺陷；blocker 级 TC 全部 PASS（或 blocker/major 经责任人显式接受并记录理由）；覆盖缺口已说明。
5. **必须写回 QA 用例矩阵**：写入执行环境/构建号或 commit、每条 TC 的 `PASS/FAIL/BLOCKED`+证据链接、PASS/FAIL/BLOCKED 统计、缺陷闭环、覆盖缺口与 QA 结论/日期；未通过 → 留 Verify，不 Done。不得只写独立核验记录而让 QA 矩阵保持“未执行”。写回时**保留**「已定稿 / 契约冻结状态：已冻结」元信息（状态可写 `已定稿｜已执行`），不得用「已执行」替换掉定稿标记，以免合并后 `merge-readiness.py` 复检失败。

### 阶段二通过条件与回写

**上线验收通过 = 阶段一通过 + QA 用例执行满足通过条件 + test/staging 产品/QA 验证通过（含发布证据）**。

- **核验通过时**：
  - 契约状态保持 `已冻结`、接口清单全行 `已冻结`；`完成记录` 补齐交付/验证/构建/发布结果及证据；清理残留占位。
  - QA 用例矩阵按⑥写回；`docs/records/<id>-record.md` 的 `## 核验记录` **追加**（不得覆盖或改写已有 `### 交付就绪核验（合并前）` 通过结论）：
    ```markdown
    ### 上线验收（合并后）
    - 结论：通过
    - QA 执行环境/构建：<commit/build/env>
    - QA 结果/发布证据：<PASS/FAIL/BLOCKED 统计、staging/生产记录>
    - 残余风险：<无/说明>
    ```
  - **ticket 仅在用户/产品负责人明确确认上线验收通过后**从 Verify 移 Done；local-file 执行：
    `python3 scripts/ticket_ai.py status --repo . --ticket-key <T-xxx> --status Done --confirm --note "上线验收通过"`
    （`--confirm` 是执行确认标记，不能替代人工确认；不得在阶段一或自动流程中调用）；外部载体按 `phper666-teamflow-consensus-scan/references/载体适配.md` 映射，经用户确认后更新。
- **核验不通过时**：工单留 Verify；缺口/偏差写入核验记录与 QA 矩阵（FAIL/BLOCKED + 证据）；不得虚填完成记录或发布结果。
- **校验**：写回后跑 `validate-contract.sh`/`validate-record.sh`（有对应校验）并 `git diff --check`；确认通过时 QA 矩阵无“未执行/待执行”残留、契约完成记录无“草案/未填写”残留。
- **后续**：上线验收通过后按需走 `phper666-teamflow-change-propagation`、`phper666-teamflow-lesson-deposit`。

## 说明

- 工具检查是可选项——`docs/spec/tools.json` 未配置/工具未安装/无 runtime **不阻断**，只记录未验证风险；客户在 CI/提交后钩子设强制门禁则由客户环境决定是否拦截。
- 交付就绪核验与上线验收的结论必须分别写入记录，不能以“代码存在/开发说完成”代替证据。
