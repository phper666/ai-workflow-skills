---
name: phper666-git-resolve-conflicts
metadata.source: https://github.com/phper666/ai-workflow-skills
description: "git merge/rebase 冲突解决：merge / rebase / cherry-pick / revert 进行中停住、出现 unmerged files 或冲突标记时使用（用户说“解决冲突 / rebase 冲突了 / merge 冲突了”）。流程：识别操作与当前步骤 → 读 base/ours/theirs 与 commit/PR/issue 意图 → 机械冲突自动处理、语义冲突保留双方意图（不盲目 --ours/--theirs，不默认 --abort）→ 清理冲突标记并跑项目检查 → 按操作类型完成 commit / rebase --continue / cherry-pick --continue / revert --continue，rebase 循环直到全部提交重放。团队 git 冲突场景优先使用本 skill；用户显式指定其他 skill 除外。角色中立：不绑定任何具体 agent/平台角色。"
---

# git merge/rebase 冲突解决

目标：在不丢失双方意图的前提下完成当前 merge / rebase / cherry-pick / revert，而不是只把冲突标记删掉。

## 触发时机

- `git status` 显示 `Unmerged paths` / `both modified`；工作区出现 `<<<<<<<` / `=======` / `>>>>>>>`。
- merge、rebase（含 `pull --rebase`）、cherry-pick、revert 停在冲突；用户说“解决冲突 / rebase 冲突了 / merge 冲突了”。
- 不用于：合并已完成但行为异常（按 `phper666-teamflow-bugfix` 或常规排查）；明确要撤销合并（`phper666-git-rollback`）。

## 步骤

### 1. 确认当前操作与现场

```bash
git status --short --branch
git diff --name-only --diff-filter=U
```

- 从 `git status` 和 `.git` 状态识别：merge（`MERGE_HEAD`）、rebase（`rebase-merge/` 或 `rebase-apply/`，可能连续多个提交）、cherry-pick（`CHERRY_PICK_HEAD`）、revert（`REVERT_HEAD`）。
- 记录当前分支、被合入的分支或正在重放的提交；本次 merge/rebase 的目标从 PR、ticket、commit message 获取。
- 不切分支、不 stash 丢弃现场、不直接 reset。

### 2. 读双方意图（primary sources）

对每个冲突文件先看 base 与两边，再看历史：

```bash
git show :1:<path>   # base（共同祖先）
git show :2:<path>   # ours：当前分支 / rebase 的新基线侧
git show :3:<path>   # theirs：被合入分支 / rebase 正在重放的提交侧
git log --merge -p -- <path>
```

- **rebase 语义反转**：rebase 时 `ours` = 新基线（含已重放提交），`theirs` = 正在重放的提交；按名字选边可能选反。始终看 base、提交内容与测试判断。
- 读 commit message、PR、issue、ticket、相关测试与调用方，理解每边为什么改；不要只看 diff 猜。

### 3. 分类解决

- **机械冲突（自动处理）**：双方新增 import、列表/枚举并集、版本号/依赖声明、纯格式/空白、lockfile、生成文件。
  - lockfile / 生成产物：不手改；用项目包管理器或生成命令重生成（如 `npm install` / `pnpm install` / `yarn install` / `bundle install` / `go mod tidy`，以项目为准）。
- **语义冲突（逐 hunk 处理）**：
  - 能兼容 → 合并双方行为，保留两边逻辑与测试覆盖。
  - 不能兼容 → 选符合本次合并目标的一边，明确记录被丢弃的行为与理由。
  - 真正歧义或高风险（鉴权/权限、支付/资金、DB schema/migration、对外契约、关键状态机/幂等/事务）→ 暂停并向用户说明双方差异，由用户决定；不要自行猜测。
- 禁止：整文件盲目 `--ours`/`--theirs`、凭空发明新行为、只删冲突标记了事。

### 4. 验证

```bash
git diff --check
git grep -nE '^(<<<<<<<|=======|>>>>>>>)' -- . || true
```

- 确认无残留冲突标记、无冲突临时文件、staged diff 合理。
- 找项目自动化检查并运行：优先 typecheck → 受影响测试（覆盖双方意图的最小测试）→ 更大范围测试 → format/lint；命令来源：`package.json`、`Makefile`、CI 配置、README。
- 冲突修复引入的新失败必须修到通过；无法运行的检查明确记录原因，不伪造通过。

### 5. 完成当前操作

先 `git add <resolved files>`，再按操作类型收尾：

| 操作 | 完成命令 |
|------|----------|
| merge | `git commit`（保留有意义的 merge 信息） |
| rebase | `git rebase --continue`；若还有下一个冲突，回到步骤 1 循环，直到 rebase 完成 |
| cherry-pick | `git cherry-pick --continue`（多提交序列同理循环） |
| revert | `git revert --continue`（多提交序列同理循环） |

- **不默认 `--abort`**：只有用户明确决定放弃本次操作时才 `git merge --abort` / `git rebase --abort` / `git cherry-pick --abort` / `git revert --abort`。
- 不自动 push；rebase 重写历史后若流程需要推送，只用 `git push --force-with-lease`，禁止 `git push --force`。
- 不顺手改无关代码/重构；不要把非冲突变更混入。

### 6. 报告

输出简短摘要：当前操作（merge/rebase/cherry-pick/revert）、冲突文件、逐文件解决方式（保留双方 / 选边及理由 / lockfile 重生成）、运行过的检查与结果、最终 `git status` 是否干净且操作已完成。

## 与团队流程衔接

- PR 分支更新/合并冲突解决后 → 回到 `phper666-git-pr` 继续 push/PR 合并流程。
- 并行 worktree 分支冲突 → 优先由写了该改动的会话处理；解决后回到 `phper666-git-pr` / `phper666-git-worktree` 收尾。
- bugfix/hotfix 分支与 main 冲突 → 解决后继续 `phper666-teamflow-bugfix` 的证据门禁与合并边界。
- revert 冲突 → 解决后继续 `phper666-git-rollback`。
