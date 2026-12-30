# 项目定制 Bug 修复 / Hotfix 流程模板

> 用法：`workflow-setup` / `layout_setup.py apply` 会自动把 `core/templates/bugfix-flow.md` seed 到 `<docs_root>/docs/spec/flows/bugfix.md`（已存在不覆盖）；已有项目或手动配置可复制本模板填写。`phper666-teamflow-bugfix` 执行前优先读取它，其次读 `docs/spec/团队配置.md` 的 `## 发布环境` / `## Hotfix 流程` 与项目 `AGENTS.md`「项目专属」，缺失项才用 `SKILL.md` / `references/hotfix-flow.md` 通用默认。
> 模板字段是 AI 读取的约定，不要求全部填；但不要删除本文件头部「优先级/硬底线」说明。

## 0. 优先级与硬底线

- 本文件与通用 skill 默认冲突时，**以本文件的团队明确约定为准**；本文件未写的，按 `phper666-teamflow-bugfix` 通用流程。
- 硬底线（团队通常不应覆盖）：不自动关单/改父状态；不伪造测试/发布证据；远程写操作（push/pr/merge/tag）需显式确认；高风险（权限/资金/数据/安全/DB 迁移）需责任人确认与回滚方案。

## 1. 适用与触发

- 适用环境：<例如 test/uat/preprod/staging/prod/...，团队自定>
- 触发条件：<QA/产品发现 + bug ticket / 监控告警 / 工单类型 ...>
- 不适用（必须升级）：<规则/契约错误、主动改接口/行为、DB schema migration、高风险 ...>

## 2. 目标环境与基线

- 环境与发布基线来源：<git tag / 构建 commit / 流水线记录；不同环境不同基线>
- 基线确认人/方式：<发布平台/构建平台/值班人>
- 基线 tag 与构建不一致时：<用 commit id 拉分支 / 指定构建号>

## 3. 分支与版本/tag

- 分支命名：<默认 `hotfix/<base_tag>-hotfix.<X>` 或团队自定义；必须带 `hotfix/` 前缀/自定义前缀>
- 多次修复：<一 ticket 一 hotfix 分支，后续从上一 hotfix 分支/tag 递增 X；或团队其他顺延规则>
- 版本文件：<pom.xml（含子 module）/ package.json / Cargo.toml / pyproject.toml / 无 / 其他>
- 版本更新命令/方式：<mvn versions:set ... / 手工改 / 构建参数注入>
- tag 格式与方式：<`<base_tag>-hotfix.<X>`；本地 GPG 签名 + AI/人工 push / CI 自动打 tag / 其他>
- 版本/tag 自动化脚本：<沿用 `patch_version.py --style hotfix` / 团队自有脚本>

## 4. 修复流程步骤

1. <收集 ticket 字段：环境/基线/复现/期望/实际/证据/影响范围 ...>
2. <拉分支/改版本>
3. <复现/TDD/修复/回归/质量检查命令>
4. <提交/PR/review 规则；目标分支>
5. <打 tag/构建/发布>
6. <环境验证（谁验证、验证项、证据写哪）>
7. <合回开发主干/清理>
8. <关单/记录/复盘>

每步请标明执行方：`AI` / `人工` / `协作（AI 准备，人工确认）`。

## 5. 质量门禁与人工确认

- 必须运行/记录：<受影响测试、lint/typecheck、security_scan（如配置）、回归证据>
- 必须人工确认的点：<push/tag/publish/高风险变更/关单 ...>
- 阻塞条件：<测试失败/无复现证据/未 frozen/...>
- 与通用流程不同或新增的门禁：<...>

## 6. 构建、发布、验证

- 构建平台/触发方式：<Bamboo/Jenkins/GitLab CI/GitHub Actions/命令 ...>
- 发布平台/触发方式：<云平台/发布系统 plan ...>
- 验证环境与通过标准：<...>
- 失败重试/回滚：<删除重打 tag/递增 X/revert/前滚 ...>

## 7. 合回与收尾

- 开发主干/目标分支：<v1-dev/main/release 分支 ...>
- 版本恢复/合回方式：<SNAPSHOT 小版本 +1 / 原样合入 / hotfix-to-dev 分支 ...>
- 自动同步关系：<如 v1-dev 自动同步 v1-testrunner 则不再手工管>
- 关单人/记录位置：<ticket 评论 / docs/records/...>
- 复盘/lessons：<是否需要及触发条件>

## 8. 与通用流程的差异清单

- <差异 1及原因>
- <差异 2及原因>
