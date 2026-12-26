---
id: L-0001
title: 对象级鉴权下 404 与存在性隐藏的顺序张力
summary: 已认证但资源不存在返回 404，与“非本人不得泄露资源是否存在”存在语义张力；需先定鉴权顺序（先 401/鉴权，再 404/归属策略）并在共识里显式裁决。
type: pitfall
module: order
tags: [auth, api-contract, security]
keywords: [对象级鉴权, 存在性泄露, 404, 403, 401, X-User-Id, order not found, ownership, existence leak]
applies_to: "任何带对象级授权的资源查询/操作 API（HTTP/REST）"
not_applicable: "无归属概念的公开资源；或业务明确允许暴露存在性"
status: active
scope: project
born_req: m1
born_prd: "PRD/原型基线（口头 brief，无 PRD 文件）"
promoted_to: []
anchors:
  files: []
  symbols: []
  deps: []
  errors: ["ORDER_NOT_FOUND", "FORBIDDEN", "UNAUTHORIZED"]
---
# 对象级鉴权下 404 与存在性隐藏的顺序张力

| 项 | 内容 |
|:---|:-----|
| 背景 | m1 订单取消/查询：共识要求非本人 403 且不泄露订单是否存在（CON-R-m1-001），同时已认证但订单不存在返回 404（CON-R-m1-005）。Design Review 才发现张力：若对“非本人+不存在”返回 404，会泄露“该 ID 不存在”；若一律 403，又与“已认证本人查不存在=404”冲突。 |
| 决策或坑 | 显式裁决鉴权顺序：先校验身份凭证（缺失/空 X-User-Id→401，不查订单，CON-R-m1-007）；再查资源是否存在（不存在→404）；再校验归属（非本人→403，且因已确认存在才可判归属，不对不存在资源走归属分支）。将“本人不存在=404”与“非本人不泄露存在性”分开写入共识/契约/测试。 |
| 影响 | 顺序不清会造成信息泄露（存在性探测）或错误码分支混乱，QA/实现各自猜测，后续接口复用同模式时重复踩坑。 |
| 适用范围 | 有 owner/userId 绑定的资源 GET/POST/DELETE；需防枚举/存在性泄露的 API。 |
| 来源 | 共识 `docs/spec/共识-order-m1.md` v1.1（CON-R-m1-001/005/007，Q-001）；Design `docs/design/M1-S1-order-m1-design.md`；契约 `docs/api/local-T-default-001-m1-api-contract.md`。 |
| 证据 | Design 鉴权顺序（先 401→再 404→再 403→再业务）；QA TC-m1-005/006/011~014 覆盖不存在/非本人/缺失 header；`python3 -m unittest discover -s tests -q`（14 tests PASS）。 |
