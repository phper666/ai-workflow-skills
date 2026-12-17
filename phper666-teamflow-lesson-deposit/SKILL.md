---
name: phper666-teamflow-lesson-deposit
metadata.source: https://github.com/phper666/ai-workflow-skills
description: 经验沉淀（lessons）：只沉淀有用的——可复用设计决策、踩坑记录、可复用模式、代码类坑；写入 docs/lessons/，用 YAML frontmatter（稳定 ID/模块/受控 tags/keywords/代码锚点/promoted_to）供索引和检索。三硬标准过滤（可复用/非显而易见/有代价），引用计数自证（90 天无引用 archived），检索按模块+标签（需求标识只做来源追溯）。当用户说"沉淀"、"记录经验"、"踩坑记录"、"教训"、"这个坑记一下"、或交付核验通过后需要知识回写/实现前查 lessons 时使用。角色中立：不绑定任何具体 agent/平台角色。
---

# 经验沉淀（lessons）

沉淀是事后经验（踩坑/教训/可复用模式），与事前决策（phper666-teamflow-tech-design 技术方案）是两类产物，不混。**决策让人拍板，沉淀让时间验证。**

## 写之前：三硬标准（全中才写）

1. **可复用**：换模块/换项目还能用？——决策理由、可复用模式、坑的绕法。一次性的不写
2. **非显而易见**：读文档/git log 查不到、不翻代码不知道的隐性知识。明显的没人需要记录
3. **有代价**：踩过坑、花过时间换来的。免费知识不沉淀

三条全中 → 写；缺任一 → 不写（留在 git history 即可）。

## 写之后：自证机制（不绑人审）

- **引用计数**：`scripts/lessons_tool.py refs --repo .` 扫描产物里的 `L-xxxx` 引用；后续同类工作真用到 → 引用 +1
- **90 天无新引用** → `scripts/lessons_tool.py refs --repo . --stale-days 90 [--as-of YYYY-MM-DD]` 找候选；确认后加 `--archive` 标 `status: archived`（降级不删，从索引隐藏并更新 INDEX；last reference 按引用文件 mtime/文件名出生日期估算，旧项目可先人工复核）
- 价值由“是否被再次使用”证明，不由审批证明；团队有 review 流程可顺带过滤（可选），没有则靠复用数据自愈

## 读取与升级（避免只写不读）

### 检索命令（优先，别让 AI 自由 grep）

```bash
python3 <skills_root>/phper666-teamflow-lesson-deposit/scripts/lessons_tool.py find \
  --repo <项目根> --module <模块> --text "<需求/问题摘要>" \
  [--tags a,b] [--paths 变更文件1,文件2] [--deps pkg@version] --limit 10 --json
```

- **检索键 = module + tags/keywords + 代码锚点**；`需求标识` 只做出生来源追溯，不做检索主键。
- 默认同时检索 **项目 `docs/lessons/` + 团队共享 `references/shared-lessons/`**（结果 `scope: project|shared`；共享 ID 为 `SL-xxxx`；项目条目同分优先；`--no-shared` 只查项目）；共享层只读，不复制进项目。
- 读命中 **0–3 条 active**（不全量）；候选精排看 `applies_to` / `not_applicable`；不适用直接丢弃。
- 产物里写 `参考 lessons: L-xxxx, ...`；无命中写 `lessons_checked: 0`（禁止硬凑/编造）。
- `promoted_to` 非空 = 已升级；**优先读目标 `CR/CQ/工具规则/测试`**，lesson 只做背景解释。
- 模糊查询可先跑 `index` 生成的 `docs/lessons/INDEX.md`（小文件）或 `find --limit 10` 看候选，再由模型精排。
- 未命中却实际踩坑 → 补 lesson（或补 keywords/tags/anchors/别名）并加入检索回归用例。

### 消费阶段

- **P0**：`phper666-teamflow-implement-discipline`（实现前）、`phper666-teamflow-tech-design`（方案前）、`phper666-teamflow-story-to-contract`（契约生成/复核、QA 用例/交付核验前）
- **P1**：`phper666-teamflow-consensus-doc`（Phase 0/1 只读业务类）、`phper666-teamflow-change-propagation`（影响定位）、`phper666-teamflow-consensus-scan`（去重/复盘，不把已解决项再报）
- **不读**：git 操作类（操作坑写进规则/checklist，不在每次 commit/merge 读 lessons）

### 升级去向（重复 ≥2 次或高风险/高代价）

- 可自动化 → 工具规则/provider（`docs/spec/tools.json`）+ 测试用例；
- 可判断 → `docs/quality/代码审查清单.md`（`CR-xxx`）或 `docs/quality/代码质量标准.md`（`CQ-Sxxx`）；
- 纯背景经验 → 留在 `docs/lessons/`；
- 升级后在 frontmatter `promoted_to` 写 `CR-xxx` / `CQ-Sxxx` / `test:...` / `tool:...`；lesson 保留来源链，可被后续引用或 90 天后归档；
- **代码类坑优先升级**：回归测试 > lint/semgrep 工具规则 > CR/CQ；`lessons` 只负责解释 why/反例/适用边界。

## 元数据规范（frontmatter 是唯一事实源）

模板见 [`references/lesson-template.md`](references/lesson-template.md)；受控词表见 [`references/lessons-config.json`](references/lessons-config.json)（项目可用 `docs/lessons/lessons-config.json` 扩展）。

- 必填：`id`（`L-0001` 递增稳定唯一）、`title`、`summary`（≤240 字）、`type`（decision/pattern/pitfall/code-pitfall/domain-rule/test-trap）、`module`（canonical）、`tags`（受控词表）、`keywords`（中英同义词/错误码/包名）、`status`、`born_req`、`born_prd`、`promoted_to`；
- 可选：`applies_to` / `not_applicable`（精排过滤）、`anchors`（代码类坑必填）：`files` / `symbols` / `deps` / `errors`；
- 元数据只写 frontmatter，正文不再重复元数据表；正文写背景、决策/坑、影响、适用范围、来源/证据（代码坑给 3–5 行错误写法 vs 正确写法，不贴大段代码）；
- 修改后运行 `scripts/lessons_tool.py index --repo .` 更新 `docs/lessons/INDEX.md`，提交前 `scripts/lessons_tool.py lint --repo .`（校验 ID/标签/必填/`promoted_to` 格式）。
- **旧项目迁移**：已有 `docs/lessons/` 旧版表格格式（无 frontmatter）→ 先预览 `scripts/lessons_tool.py migrate --repo . --json`（不写文件），再 `--apply` 写入 frontmatter + 自动生成 INDEX；迁移是启发式（module/tags/keywords/anchors 推断），迁移后跑 `lint` 并抽查修正，不直接改业务代码。

### 跨项目共享（分层，不复制）

```
项目 docs/lessons/                         ← 项目特定（带路径/业务名）
lesson-deposit/references/shared-lessons/  ← 团队共享（去项目化、标适用栈/版本；当前 SL-0001..SL-0004）
templates → CQ/CR/工具规则/测试模板        ← 强制规则
```

进入共享层：至少两个项目/模块真正复用，或明确的通用栈/平台坑；去项目化（去业务名/路径/私有词）；标 `applies_to` / `not_applicable`、`scope: shared`；保留 `source` 链接；**禁止直接复制项目 lesson 文件到其它项目**。共享条目用 `SL-xxxx` 稳定 ID + `INDEX.md`（`lessons_tool.py index --shared` / `lint --shared`）；消费方按 ID 引用，不复制正文。

## 产出

`docs/lessons/<date>-<slug>-{prd_slug}-lesson.md`（slug 用主题词，如 `2026-08-15-overlay-atomic-swap-m1-lesson.md`；`{prd_slug}` = 需求标识（复杂需求 = PRD 文件名中的 slug，如 `2026-08-14-m1-prd.md` → `m1`；常规需求 = 需求 slug，手给短标识如 `login`），标识该经验由哪个需求阶段讨论出来——出生标记，不影响跨期复用，适用范围由 frontmatter `applies_to/not_applicable` 管；**需求标识必填，不留空占位**）。

## 触发时机

- 交付核验通过后：实现决策/踩坑的候选 lessons（phper666-teamflow-story-to-contract 交付核验“决策与踩坑”章节同步候选）
- 踩坑当时：用户说“这个坑记一下”、“记个教训”
- 复盘时：phper666-teamflow-consensus-scan 复盘升级顺带审 lessons 质量（重复/过时的归档）

## 纪律

- 只写可复用知识：不写 UI 调整、CRUD、配置变更、纯过程叙述
- 不写流水账；单篇聚焦一个可复用点
- lessons 是索引不是日志——过程叙述留在 git history
- 旧的 >90 天无引用条目 → `status: archived` 标注，不删除
- 重复/高风险经验 → 按「读取与升级」升级到 `docs/quality/`（CQ/CR）或工具规则/测试，并回填 `promoted_to`；不能只堆经验不改规则
- 不要用“需求标识”作为检索主键；不要把 tags 写成自由词（lint 会拦）；不要在多个阶段全量读 lessons
