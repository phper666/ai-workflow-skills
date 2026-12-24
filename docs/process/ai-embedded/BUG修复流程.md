# AI 嵌入：BUG 修复流程（staging 独立支线）

> 图例：👤 人工必须 / 🤖 AI 自动化 / 🤝 人机协同 / 🚦 门禁
> 本支线独立于需求主流程，不强制四件套；若 bug 暴露业务规则/接口契约问题，反向走共识/契约变更。
> **谁做修复**：bug ticket 仍按现有流程**指派给对应前端/后端开发负责人（人）**，不是直接指派给 AI。AI 是开发负责人内的辅助工具（分析日志、搜代码、补失败测试、给修复草案、跑测试）；代码修改与提交由开发 review 确认，patch 发版/验证/关单仍人工。
>
> **已落地 skill**：`phper666-teamflow-bugfix`（`core/skills/phper666-teamflow-bugfix/SKILL.md`）封装本流程；`core/skills/phper666-teamflow-bugfix/scripts/patch_version.py next --base <staging tag> [--style dash|plus] [--create-tag --confirm]` 只计算下一个 `patch.x`（显式确认后创建本地 tag），**不 push、不部署、不关单**。

```mermaid
flowchart TD
  B0["👤 产品/QA 在 staging 环境发现 bug"] --> B1["👤 创建 bug ticket<br/>指派给对应前端/后端开发负责人（人）"]
  B1 --> B2["🤝 phper666-teamflow-bugfix<br/>从 staging 对应版本 tag 拉 fix/&lt;ticket&gt; 分支"]
  B2 --> B3["🤝 复现问题并记录证据<br/>tag / 环境 / 日志 / 复现步骤"]
  B3 --> B4["🤖/👤 修复代码 + 回归测试<br/>非平凡修复走 TDD；👤 开发确认"]
  B4 --> B4c["🤝 PR + CI 自动 review / 测试<br/>修复 blocker/major 后人工 review"]
  B4c --> B5["👤 人工确认并发布 staging<br/>patch_version.py 计算 patch.x；--create-tag --confirm 才打本地 tag（不 push/不部署）"]
  B5 --> B6{"👤 产品/QA 在 staging 验证"}
  B6 -- 失败：patch.x+1 --> B3
  B6 -- 通过 --> B7["👤 关闭 bug ticket"]
  B3 -. "发现规则/契约问题" .-> C1["👤 建/更新 Q-item<br/>🤖 回写共识/契约/QA/Design<br/>变更传播 + 复核"]
  C1 -. 回写后继续修复 .-> B4
```

## 人工 / AI 分工

| 步骤 | 人工必须 | AI 可自动化 |
|:--|:--|:--|
| 发现/建单 | 产品/QA 发现并建 bug ticket、指派负责人 | 按模板补 bug 描述、环境/tag/日志候选 |
| 取 staging tag 分支 | 开发人工确认并创建 fix 分支 | 辅助切分支、检查基线 tag、生成回归测试 |
| 复现/排查 | 开发确认复现与根因 | 分析日志、搜索代码、补失败测试、给出修复草案 |
| 修复/测试 | 开发 review 代码、确认修复范围 | 修改代码+测试、跑本地测试/校验、补记录 |
| patch 发版 staging | 人工确认后打 `version+patch.x` 标签/发版（人工发布） | `patch_version.py` 计算下一个 `patch.x` 并校验无重复；`--create-tag --confirm` 创建本地 tag；生成发布说明/检查清单（不 push/不部署） |
| 验证/关单 | 产品/QA staging 验证并关闭 ticket | 整理证据、更新验证记录 |

## 与契约文档的关系

- **纯实现 bug（契约/共识正确，代码错）**：不更新契约；修复 + 回归测试 + 更新/补充 QA 用例（如缺场景）。
- **QA 漏测**：不改契约；AI 把回归场景补入 `docs/qa/` 用例矩阵。
- **规则/契约有歧义或错误**：必须建/更新 Q-item → 回写共识升版本 → `ref_scan.py` 影响清单 → 更新契约/OpenAPI/QA/Design → 复核后再修复发版。
- **主动改接口/行为**：同样走变更流程，禁止只改代码不更新契约/QA/Design。

## 分支与生产 hotfix

- `fix/<ticket-key>` 从 staging 对应版本 tag 拉出，PR 目标默认 `main`（若团队启用 release 维护分支则按 `团队配置.md` 合到该分支并同步回 main）；合并按团队 merge 模式，合并后清理分支/worktree；不套用 feature 的交付就绪文档门禁，但必须保留复现/回归/PR CI/review 证据。
- **生产 hotfix（团队启用时）**：原团队流程未定义正式环境紧急 hotfix；启用时按 `phper666-teamflow-bugfix` 的「生产 hotfix 最小 runbook」：优先 revert 止血（`phper666-git-rollback`），否则从生产 tag 拉 `hotfix/<ticket-key>` → 最小修复/回归 → PR 合并回 main（及发布维护分支）→ 人工发布/验证/tag → 复盘与 lessons。AI 不自动发版/关单。
