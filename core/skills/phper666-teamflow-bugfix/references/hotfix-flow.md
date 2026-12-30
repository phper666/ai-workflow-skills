# Hotfix 流程（通用版）

> 适用：任一已部署目标环境发现实现 bug、需要从该环境基线拉 hotfix 分支修复的团队；不绑定 Java、Maven、Bamboo、阿里云或特定开发分支。
> 标记：🤖 AI 可辅助/执行（需按下方人工确认门禁） · 👤 人工执行 · 🤝 人机协同（AI 准备/执行，人工确认）
> 文中的 `staging`、`0.0.83`、`pom.xml`、`package.json`、`Bamboo`、`v1-dev` 等均为示例；按团队实际环境/技术栈/平台替换。

## 团队可配置项

| 配置项 | 默认/示例 | 说明 |
|:--|:--|:--|
| 目标环境 | `staging` 等已部署环境 | 在对应环境找当前运行版本；不同环境各自找基线 |
| 发布基线 | 部署 tag（优先）或该次构建 commit | tag 与构建代码不一致时用 commit id 拉分支 |
| 分支命名 | `hotfix/<base_tag>-hotfix.<X>` | 必须带 `hotfix/` 前缀、以 `-hotfix.<X>` 结尾；`X` 同基线从 1 递增 |
| 多次修复 | 一个 ticket 一个 hotfix 分支 | 首个 bug：从环境 tag 拉 `hotfix/<base_tag>-hotfix.1`；第二个 bug：从 `hotfix/<base_tag>-hotfix.1` 分支/tag 拉 `hotfix/<base_tag>-hotfix.2`，依此类推；默认后一次包含前一次修复。若团队要把多个 ticket 合入同一次 hotfix 发布，需显式约定共享集成分支/合入顺序；多 ticket 各自开发时可用 `hotfix/<ticket-key>` 子分支 |
| 版本/tag | `<base_tag>-hotfix.<X>` | 可用 `patch_version.py next --base <base_tag> --style hotfix` 计算；按团队发布规范可覆盖 |
| 版本文件 | 项目实际版本文件 | Java `pom.xml`（含子 module）、前端 `package.json`、其他语言对应版本文件；无统一版本字段则按团队构建版本规范或跳过 |
| 构建平台 | Bamboo / Jenkins / GitLab CI / GitHub Actions / 其他 | 新建构建分支选 hotfix 分支触发构建；无权限找发布/运维工程师 |
| 发布平台 | 云平台/发布系统 plan（示例阿里云） | 发布者手动或经审批的流水线触发目标环境发布 |
| 开发主干 | 团队 `dev` / `main` / release 分支（示例 `v1-dev`） | 验证通过后合回；如主干自动同步测试线（示例 `v1-testrunner`），则不再手工管测试线 |
| 人工角色 | 开发负责人 / 发布者 / 构建或运维工程师 | 人工步骤可由团队内对应角色执行；AI 不越权 |

## Ticket 输入（AI 修复依据）

人工确认发现 bug 的目标环境/基线后，AI 以 **bug ticket 内容 + 仓库代码 + 证据** 为修复输入：

- **Bug ticket 创建**：默认人工在 PM 载体（QA/产品）创建；`local-file` 载体按 `core/templates/ticket.md` 格式写入 `docs/spec/tickets/`。当前 `ticket_ai.py` 只负责需求产品 ticket/子任务，没有自动创建 bug ticket 的命令；AI 可协助整理/校验字段，但不代替 QA 确认发现环境、基线和复现证据。
- 读取：ticket key、标题/描述、目标环境、环境发布基线 tag/commit（或构建号）、复现步骤、期望/实际、日志/截图、影响范围、验收/回归要求、关联需求/契约；
- 读取入口：`local-file` ticket 为 `docs/spec/tickets/` 下对应文件（`ticket_ai.py` 解析）；外部 PM 载体按对应 adapter（Jira/TAPD/飞书任务/GitHub Issues/Linear/OpenProject）读取；
- AI 依据 ticket 定位代码、确认或复现问题、写失败测试/回归测试、最小修复并准备提交；**ticket 信息缺失/矛盾时先问 QA/用户，不猜**；
- 若 ticket 暴露的是规则/契约错误或主动改行为/接口/DB migration → 不走纯 hotfix，先 Q-item/变更传播；
- AI 不直接操作线上环境；线上复现/验证与日志证据由人工提供或经授权的只读工具获取。

## AI + 人工流程

```mermaid
flowchart TD
  subgraph HUMAN["👤 人工执行（AI 不自动做）"]
    H1["1. 确认目标环境 + 当前部署 tag/commit<br/>（tag 与构建代码不一致时用 commit id）+ bug ticket"]
    H2["5. 人工 review 后确认 commit/push"]
    H3["7. 构建平台新建构建分支（选 hotfix 分支）<br/>触发构建；无权限找发布/运维工程师"]
    H4["8. 发布者触发目标环境发布 plan"]
    H5["9. 目标环境验证 hotfix 是否通过"]
    H6["11. 确认合回开发主干后关单 + 复盘"]
  end
  subgraph AI["🤖 AI 辅助（可自动准备/执行，需确认门禁）"]
    A1["2. 读取 ticket + 证据；记录基线<br/>算下一个 X；从当前环境 tag 或上一 hotfix 分支/tag<br/>拉 hotfix/&lt;base_tag&gt;-hotfix.&lt;X&gt;"]
    A2["3. 修改项目版本文件为<br/>&lt;base_tag&gt;-hotfix.&lt;X&gt;"]
    A3["4. 复现 + TDD/回归 + 最小修复<br/>规则/契约问题回 Q-item/变更传播"]
    A4["6a. 生成 tag 名称/校验 tag 定位；<br/>可在显式确认后打本地签名 tag"]
    A5["10. 验证通过后准备合回提交：<br/>版本改回开发态（如 x.x.(x+1)-SNAPSHOT）"]
  end
  subgraph CO["🤝 协作（AI 准备/执行，人工确认）"]
    C1["6b. push 签名 tag<br/>（配置好 GPG/remote 凭证时 AI 可直接执行；<br/>执行前显式确认；失败先查配置/权限）"]
    C2["10b. 人工确认合回开发主干<br/>（hotfix-to-dev 等分支/PR）"]
  end
  H1 --> A1 --> A2 --> A3 --> H2 --> A4 --> C1 --> H3 --> H4 --> H5
  H5 -->|通过| A5 --> C2 --> H6
  H5 -->|不通过：继续修复或重打 tag| A3
```

## 详细步骤

1. **确认目标环境与基线（👤）**
   - 在目标环境对应部署平台找到 service 当前运行的 tag；必要时查发布日构建记录确认对应 commit。
   - 特别情况 tag 与构建代码不一致：用该次构建的 commit id 拉分支。
   - 记录：目标环境、基线 tag 或 commit id、服务/模块名、bug ticket。
2. **读取 ticket + 创建 hotfix 分支（🤖 + 人工确认）**
   - 读取 ticket 内容与证据（见上节）；信息不足先问 QA/用户。
   - 从基线创建分支：`hotfix/<base_tag>-hotfix.<X>`（必须带 `hotfix/` 前缀，结尾 `-hotfix.<X>`）。
   - `X` 为该基线 tag 下的 hotfix 次数：首次 `1`，第二次 `2`，依此类推。
     - 首个 bug：从目标环境当前部署 tag（或 commit id）拉 `hotfix/<base_tag>-hotfix.1`；
     - 第二个 bug：从上一 hotfix 分支/tag（如 `hotfix/<base_tag>-hotfix.1`）拉 `hotfix/<base_tag>-hotfix.2`；
     - 默认后者包含前者修复；如果某个 bug 不能带上前一 hotfix 的改动，改用独立基线并人工确认，不默认链式覆盖。
   - 可用以下命令计算下一个序号（只计算/可选创建本地 tag，不 push；签名 tag 加 `--signed --tag-message "<msg>"`）：
     ```bash
     python3 <skills_root>/phper666-teamflow-bugfix/scripts/patch_version.py next \
       --base <base_tag> --style hotfix [--create-tag --confirm] [--signed --tag-message "msg"]
     ```
   - 若团队是多个 ticket 合入一次 hotfix 发布：显式约定共享集成分支/合入顺序；各 ticket 可从集成分支切 `hotfix/<ticket-key>` 再合回（前提：改动不冲突）。
3. **修改项目版本号（🤖）**
   - 按项目实际版本文件（根及子模块）把版本改为 `<base_tag>-hotfix.<X>`：
     - Java/Maven：`mvn versions:set -DgenerateBackupPoms=false -DnewVersion=0.0.83-hotfix.1`（含子 module）
     - 前端：`package.json` 的 `version`
     - 其他语言/构建体系：对应版本文件（如 `build.gradle`、`Cargo.toml`、`pyproject.toml` 等）
   - 项目没有统一版本字段或由构建参数注入版本：跳过文件修改，在发布记录中注明版本来源，按团队发布规范执行。
4. **修复 bug + 回归（🤖）**
   - 按 `SKILL.md` 基于 ticket 做复现证据、TDD/失败测试、最小修复、回归测试；禁止放宽既有断言迁就实现。
   - 若发现是规则/契约错误、主动改行为/接口或 DB migration：停止纯 hotfix，按 `phper666-teamflow-consensus-scan` / `phper666-teamflow-change-propagation` 更新共识/契约/QA/Design 后再继续。
5. **commit / push（🤝）**
   - 提交到 hotfix 分支；commit/PR 带当前 ticket `Refs:`。
   - push、PR、人工 review 由人工确认；AI 不自动 push/合并。
6. **打 tag（🤖/🤝）**
   - 正常情况下该 ticket 代码修复/提交完成后，即可按版本 `<base_tag>-hotfix.<X>` 打签名 tag；默认一 ticket 一 hotfix 分支/tag，不要求等其它 ticket 合入。
   - AI 可自动化：校验 tag 定位不重复、生成 tag 名称，在显式确认后执行本地签名 tag `git tag -s` 并推送 `git push origin <tag>`（配置好本地 GPG/remote 凭证时 AI 命令可直接执行；**能人工推送就应能让 AI 用同一命令推送**，失败先排查 GPG/remote 凭证/分支保护/权限配置，而不是假设需要手工）：
     ```bash
     git tag -s 0.0.83-hotfix.1 -m "msg"
     git push origin 0.0.83-hotfix.1
     ```
   - 远程写操作（push tag/分支）仍须按 git 纪律先取得用户显式确认；确认后由 AI 执行命令或人工执行均可。
   - 若已打 tag 后该分支又有提交：人工确认后删除本地/远端 tag 重打（或按团队规则递增 X）：
     ```bash
     git tag -d <tagName>
     git push origin --delete tag <tagname>
     ```
   - 若团队由 CI/发布平台自动打 tag，按团队规范执行。
7. **构建（👤）**
   - 把 hotfix 分支提交到构建平台：新建构建分支选该 hotfix 分支，触发对应构建 plan/流水线（无权限联系发布/运维工程师）。
   - 构建产物/镜像进入团队制品仓库/镜像仓库；成功后反馈发布者。
8. **发布与验证（👤）**
   - 发布者手动触发目标环境发布 plan/流水线（或经审批的自动流水线）。
   - 发布完成验证 hotfix 是否通过；通过后继续合回流程；不通过继续修复（已打 tag 则按步骤 6 删除重打或递增 `X`）。
9. **合回开发主干（🤝）**
   - 验证通过后准备合回提交：如项目采用 `-SNAPSHOT` 开发版本，建临时分支（示例 `hotfix-to-dev`）把版本改回开发态并升小版本（示例 `0.0.126-hotfix.1` → `0.0.127-SNAPSHOT`）：
     ```bash
     mvn versions:set -DgenerateBackupPoms=false -DnewVersion=x.x.(x+1)-SNAPSHOT
     ```
     非 Maven 项目按同样语义修改版本文件；不使用 SNAPSHOT 的项目直接把版本恢复到开发主干约定并合回。
   - 合入开发主干（示例 `v1-dev`/`main`）；如开发主干自动同步测试分支（示例 `v1-testrunner`），不再手工合并测试分支；合并/PR 由人工确认。
   - 如线上问题适合用 revert 撤销合并提交止血，另按 `phper666-git-rollback` 执行（新增反向 commit，不 reset 已推送分支）。
10. **收尾（👤/🤖）**
    - 产品/QA/负责人确认验证通过并关闭 ticket（人工；AI 不自动关单）。
    - 修复记录写入 ticket 评论或 `docs/records/<ticket>-bugfix-record.md`（团队需要时）；可复用经验按 `phper666-teamflow-lesson-deposit` 沉淀。
    - 复盘根因、止血/回滚、监控/测试缺口。

## 项目内定制（bug 修复 / hotfix 团队差异）

读取优先级：**`<docs_root>/docs/spec/flows/bugfix.md`（团队定制流程；`workflow-setup`/`layout_setup.py apply` 自动 seed `core/templates/bugfix-flow.md`，已存在不覆盖；模板说明见 `bugfix-flow-custom-template.md`）> 项目 `AGENTS.md`「项目专属」/ `docs/spec/团队配置.md` 的团队约定 > 本文件通用默认**。
- 非 hotfix 的 `fix/<ticket-key>` 修复差异：`## 发布环境` + 项目 `AGENTS.md`「项目专属」+ `docs/development/*` + `docs/spec/tools.json` / `docs/quality/*` / `docs/spec/规则索引.md` / `docs/lessons/`；
- 确定性脚本（`bug_assign.py`、`commit_ticket_check.py`、`patch_version.py`）有固定默认行为（如分支前缀、编号/校验规则）；特殊团队模型需扩展脚本参数/代码或 fork 仓库，不能只靠 markdown 配置；
- 可在 `docs/spec/团队配置.md` 增加可选 `## Hotfix 流程` 段（纯指引、无强制 schema；缺失时用本文件默认）覆盖 hotfix 细节，例如：

```markdown
## Hotfix 流程
- 目标环境: test / staging / prod（按团队）
- 分支命名: hotfix/<base_tag>-hotfix.<X>
- 版本/tag: <base_tag>-hotfix.<X>
- 版本文件: pom.xml（含子 module）/ package.json / 其他
- 构建平台: Bamboo / Jenkins / GitLab CI / GitHub Actions / 其他
- 发布平台: ...
- 开发主干/回退方式: v1-dev（自动同步 v1-testrunner）/ main ...
- tag 方式: 本地 GPG 签名后 AI/人工 push / CI 自动打 tag
- 人工确认角色: 开发负责人 / 发布者 / 发布或运维工程师
```

团队差异还可通过项目 `docs/development/*` 开发规范、`docs/spec/tools.json`、`docs/quality/`、`docs/lessons/`、`docs/spec/规则索引.md` 等既有项目级配置表达；不要直接改全局 skill 来塞单团队差异（共同约定可改 `core/` 模板/规范或 fork 仓库）。

## 通用性边界（是否适用于所有开发团队）

这套流程是**可复用的通用骨架**，不等于对任何团队零改造适用。适用前提与需要裁剪的场景：

- **默认适用**：有 git 仓库、可部署的服务/应用、环境能定位当前运行版本（tag/commit）、构建与发布平台分离、至少一个非生产验证环境的团队；语言/框架/云平台不限。
- **不能直接套用的常见场景**：
  - 无版本 tag、trunk-based 持续部署：用部署 commit/build id 做基线，弱化版本文件和 tag；合并回步骤改为团队主干策略；
  - 多版本线并行（同时维护多个生产版本）：每条基线/release 分支独立维护 `hotfix.<X>`，并明确 cherry-pick 与晋级规则；`hotfix.1 → hotfix.2` 链式默认只适用于同一基线且后者包含前者的环境；
  - 并行 hotfix 冲突/多个 bug 同发型：改用共享集成分支或按 ticket 分支 + 人工合入顺序，避免相互覆盖；
  - Monorepo/多服务/多语言：按服务维度独立版本基线、分支和构建；不要把所有服务绑在同一版本号；
  - DB schema/数据迁移、权限/资金等高风险：需额外设计评审、回滚/前滚方案、责任人确认和安全扫描，不能只靠 hotfix 分支；
  - 移动端/应用商店发布、Serverless、配置/Feature Flag 类发布：验证与发布路径不同（商店审核/灰度/开关回退），需替换构建发布步骤；
  - 全自动 CI/CD 团队：可把人工构建/发布/验证交给流水线门禁与自动回滚，但仍需保留人工审批/值班确认边界；
  - 合规/审计团队：补充签名 tag/制品签名、RBAC、双人复核、变更审计等。
- **结论**：流程骨架（基线定位 → `hotfix/` 分支 → 版本/修复/测试 → 打 tag → 构建/发布/验证 → 合回）对多数「有部署环境的版本化服务团队」通用；对无 tag、多版本线并行、数据迁移、移动端/全自动发布等团队需按上表裁剪配置后才能用。

## AI 执行检查

- [ ] 已读取 ticket 内容 + 证据（缺失已向 QA/用户确认）
- [ ] 已记录目标环境 + 基线 tag/commit（人工确认）
- [ ] 分支名带 `hotfix/` 前缀且符合 `hotfix/<base_tag>-hotfix.<X>`；首个/后续 X 正确（默认一 ticket 一 hotfix，后续从上一 hotfix 分支/tag 拉出）
- [ ] 项目版本文件（如适用）改为 `<base_tag>-hotfix.<X>`
- [ ] 失败测试/复现证据 + 最小修复 + 回归测试通过
- [ ] 契约/规则问题已回退到 Q-item/变更传播（如适用）
- [ ] tag 名称与版本一致；签名 tag 已按确认门禁创建/推送（AI 可在确认后执行；失败先查 GPG/remote 凭证）
- [ ] 已提醒人工：构建/发布验证/合回/关单（AI 未自动执行）
- [ ] 验证通过后已准备（如适用）开发态版本回退与合回分支/PR
