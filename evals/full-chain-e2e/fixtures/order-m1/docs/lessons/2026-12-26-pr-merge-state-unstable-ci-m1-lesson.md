---
id: L-0002
title: manual 合并模式以 CI checks 终态判门禁而非瞬时 mergeStateStatus
summary: PR 刚创建时 mergeStateStatus 可能为 UNSTABLE/UNKNOWN；manual 模式应以 CI checks 最终结论（如 2/2 SUCCESS、mergeStateStatus=CLEAN）判门禁，避免误判失败。
type: pitfall
module: order
tags: [integration, testing]
keywords: [mergeStateStatus, UNSTABLE, CLEAN, CI checks, manual merge, PR gate, GitHub PR, 门禁误判]
applies_to: "GitHub PR + CI checks 的 manual/semi 合并流程（人工按 merge）"
not_applicable: "无 CI checks 的仓库；或平台不返回 mergeStateStatus 的纯本地合并"
status: active
scope: project
born_req: m1
born_prd: "PRD/原型基线（口头 brief，无 PRD 文件）"
promoted_to: []
anchors:
  files: []
  symbols: []
  deps: []
  errors: ["mergeStateStatus=UNSTABLE"]
---
# manual 合并模式以 CI checks 终态判门禁而非瞬时 mergeStateStatus

| 项 | 内容 |
|:---|:-----|
| 背景 | m1 需求（manual 合并模式）提 PR #1 后立即查询，`mergeStateStatus=UNSTABLE`；CI 仍在跑，易被误判为门禁失败。 |
| 决策或坑 | 不以 PR 刚创建时的瞬时 `mergeStateStatus` 作为失败结论；轮询/等待 CI checks 终态。以 checks 全部 SUCCESS（本例 2 个 checks SUCCESS）且状态收敛（CLEAN）作为门禁通过信号，再人工 merge。 |
| 影响 | 误判会导致不必要的回滚/返工或阻塞合并；漏判会放过真实失败。 |
| 适用范围 | 使用 `phper666-git-pr` manual/semi 模式、依赖 CI checks 的 PR。 |
| 来源 | 本次 E2E：PR #1（feat(m1): add order cancel and query API），CI checks 最终 2/2 SUCCESS，mergeStateStatus=CLEAN；合并后 QA 14/14 PASS。 |
| 证据 | PR #1 创建初期观察到 UNSTABLE；随后 checks 通过并转 CLEAN；`python3 -m unittest discover -s tests -q`（14 tests PASS）。 |
