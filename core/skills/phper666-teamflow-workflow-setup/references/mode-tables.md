# 合并 / 评审 / worktree 模式配置表

> 由 `phper666-teamflow-workflow-setup` Phase 5.5–5.7 按需加载；三张表均写在 `docs/spec/团队配置.md`。

### Phase 5.5：合并模式配置（PR 合并模式两级表）

在 `docs/spec/团队配置.md` 加「合并模式」两级表，供 `phper666-git-pr` 读取：

```
合并模式（项目级默认）：
| 项目 | 默认模式 | 说明 |
|:-----|:---------|:-----|
| <项目名> | full/semi/manual | 不配则默认 full |

合并模式（需求级覆盖，可选）：
| 项目 | 需求标识 | 模式 | 说明 |
|:-----|:---------|:-----|:-----|
| <项目名> | <m1/login> | full/manual | 覆盖项目默认 |
```

查找顺序：**需求级覆盖 > 项目级默认 > 问用户**。三模式语义：full（AI 提 PR + AI 自己 merge）/ semi（AI 提 PR + 等人工 approve + AI 检测合并）/ manual（AI 提 PR + 人工全权 merge + AI 检测合并）；检测合并在 semi/manual 都要（merge 非 AI 自做时无法自知），full 不需要。切换模式 = 改这里一行，不改 skill 代码。

### Phase 5.6：评审机制配置（技术方案评审两级表）

在 `docs/spec/团队配置.md` 加「评审机制」两级表，供 `phper666-teamflow-tech-design` 读取（决定 gate/self-check/review/review-auto）：

初始化时列模式让用户选（不选默认 self-check）：`self-check`（AI 自查通过即 frozen，不打扰；solo/小团队）/ `review`（先给用户/指定人 review 再 frozen，不表态阻塞）/ `review-auto`（先给用户 review 给选项 A/B/C，跳过则 AI 自查冻结；不阻塞也不黑盒，推荐）/ `gate`（正式 Gate 评审，评审记录留痕；多人团队）。review-auto 交互：draft → AI 问 `[A]通过（冻结）/[B]要改（用户列问题→AI 修订→再看→确认才冻结）/[C]跳过（AI 自查通过则冻结）`；只有用户明确选 C 才降级 AI 自查，不默认跳过。

```
评审机制（项目级默认）：
| 项目 | 默认模式 | 说明 |
|:-----|:---------|:-----|
| <项目名> | gate/self-check/review/review-auto | 不配则默认 self-check |

评审机制（需求级覆盖，可选）：
| 项目 | 需求标识 | 模式 | 说明 |
|:-----|:---------|:-----|:-----|
| <项目名> | <m1/login> | gate/review/review-auto | 覆盖项目默认 |
```

查找顺序：**需求级覆盖 > 项目级默认 > 默认 self-check**。语义详见 `docs/团队AI研发工作流-配置说明.md`；切换模式 = 改一行。

### Phase 5.7：worktree 模式配置（分支开发工作区两级表）

在 `docs/spec/团队配置.md` 加「worktree 模式」两级表，供 `phper666-git-worktree` 读取：

初始化列模式让用户选（不选默认 auto）：`auto`（多需求并行/持续开发→worktree；单文件单 commit 小修→主目录直切，完事回 main，默认）/ `always`（所有分支开发一律 worktree）/ `manual`（不用 worktree，主目录切分支，收尾必须回 main）。

```
worktree 模式（项目级默认）：
| 项目 | 默认模式 | 说明 |
|:-----|:---------|:-----|
| <项目名> | auto/always/manual | 不配则默认 auto |

worktree 模式（需求级覆盖，可选）：
| 项目 | 需求标识 | 模式 | 说明 |
|:-----|:---------|:-----|:-----|
| <项目名> | <m1/login> | always/auto | 覆盖项目默认 |
```

查找顺序：**需求级覆盖 > 项目级默认 > 默认 auto**。配套纪律（所有模式）：收尾回 main（防新会话加载错分支）+ ticket Done 三重门清理 worktree（防目录爆炸），见 `phper666-git-worktree`「收尾纪律」。模式切换交互按配置说明「模式切换交互」三分流（了解→讲解；目标明确→确认后改；目标模糊→列选项）。
