---
id: L-0017
title: "JWT 验签偶发失败：留 60s 时钟偏移 leeway"
summary: "JWT exp/nbf 校验留 60s leeway 并同步 NTP，避免时钟偏移导致偶发 TokenExpiredError"
type: code-pitfall
module: auth
tags: ["auth", "security", "config", "error-handling"]
keywords: ["JWT", "时钟", "leeway", "exp", "签名失败", "clock skew", "TokenExpiredError", "验签"]
applies_to: ""
not_applicable: ""
status: active
born_req: m1
born_prd: 2026-11-01-m1-prd.md
promoted_to: ["CR-031"]
anchors:
  files: ["src/auth/jwt.ts"]
  symbols: ["verifyToken"]
  deps: ["jsonwebtoken@9"]
  errors: ["TokenExpiredError"]
---
# JWT 验签偶发失败：留 60s 时钟偏移 leeway

## 背景
JWT exp/nbf 校验留 60s leeway 并同步 NTP，避免时钟偏移导致偶发 TokenExpiredError

## 决策或坑
JWT exp/nbf 校验留 60s leeway 并同步 NTP，避免时钟偏移导致偶发 TokenExpiredError

## 影响
不处理会导致重复/数据不一致或线上失败。

## 适用范围
适用：通用；不适用：不适用场景

## 来源
来源需求：m1；2026-11-01-m1-prd.md；证据：见实现记录/测试

