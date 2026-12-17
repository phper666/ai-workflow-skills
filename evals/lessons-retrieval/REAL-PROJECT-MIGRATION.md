# 真实项目迁移验证（2026-12-17）

目标：验证新检索体系对**已有旧格式 lessons**（无 frontmatter）的兼容/迁移，不修改真实项目仓库。

## 样本

- 来源：`/Users/liyuzhao/AI/dsh-hull-desktop/docs/lessons/`（44 个 md，全部为旧格式、无 frontmatter）
- 格式分布：22 个表格型（背景/决策或坑/影响/适用范围/来源/引用）、17 个结构化多 Lesson 文档（`## Lesson N`）、其余 5 个变体表格/笔记
- 迁移在临时副本进行：`/tmp/dsh-lessons-migrate2`

## 命令与结果

```bash
python3 phper666-teamflow-lesson-deposit/scripts/lessons_tool.py \
  migrate --repo /tmp/dsh-lessons-migrate2 --apply
# converted=44 skipped=0

python3 ... lessons_tool.py lint --repo /tmp/dsh-lessons-migrate2
# LESSONS LINT OK (44 lessons)

python3 ... lessons_tool.py index --repo /tmp/dsh-lessons-migrate2 --check
# INDEX OK (44 lessons)
```

迁移策略（`migrate` 命令）：
- 解析旧表格字段（决策或坑/坑/对策 → `summary`；适用范围 → `applies_to/not_applicable`；来源 → `born_req/born_prd`；升级去向 → `promoted_to`）；
- 结构化多 Lesson 文档：取 H1 标题 + 首段摘要，正文原样保留；
- 从标题/正文推断 `module`（module aliases）、受控 `tags`（tag aliases 频率排序取 top4）、`keywords`（标题切片 + 英文/代码 token）、`anchors.files`（代码路径正则）、`anchors.errors`（EBUSY/ERR_* 等）；
- 稳定 ID `L-0001…L-0044`；生成 `INDEX.md`；不改业务代码。

## 检索抽查

| query | top1 | 说明 |
|:--|:--|:--|
| `electron-builder 产物命名含空格` | `L-0019`（electron-builder 产物命名含空格…） | ✅ |
| `全局 CSS 类名前缀撞车` | `L-0038`（全局 CSS 下的类名前缀撞车：跨模块样式泄漏） | ✅ |
| `五子需求并行交付` | 无命中 | ❌ 旧文档标题是「五子需求并行交付轮…」，但 keywords 切片未覆盖「并行交付」；需人工补 keywords/alias |

## 注意 / 局限

- `migrate` 是**启发式迁移**：module/tags/keywords/anchors 为推断值，不能替代人工抽查；迁移后必须跑 `lint` 并修正 `module/tags/keywords`。
- 旧文档正文里的元数据表格保留（与 frontmatter 重复），后续可人工清理；新文档只写 frontmatter。
- 本次未修改 `/Users/liyuzhao/AI/dsh-hull-desktop`，仅在临时副本验证；确认后可在该项目执行 `migrate --repo . --apply`。
- 旧结构化多 Lesson 文档按「一文件一条 lesson」迁移（未拆多条）；若需要按 `## Lesson` 拆条，需要后续增强。
