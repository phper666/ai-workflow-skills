---
id: L-0018
title: "刷新 token 旋转要检测重放，旧 refresh token 立即失效"
summary: "refresh token 轮换必须一次性使用并检测重放；旧 token 复用立即失效并告警"
type: pitfall
module: auth
tags: ["auth", "security", "state-machine", "idempotency"]
keywords: ["refresh token", "token 轮换", "轮换", "重放", "重放检测", "旧 token", "rotate"]
applies_to: ""
not_applicable: ""
status: active
born_req: m1
born_prd: 2026-11-01-m1-prd.md
promoted_to: []
anchors:
  files: ["src/auth/refresh.ts"]
  symbols: []
  deps: []
  errors: []
---
# 刷新 token 旋转要检测重放，旧 refresh token 立即失效

## 背景
refresh token 轮换必须一次性使用并检测重放；旧 token 复用立即失效并告警

## 决策或坑
refresh token 轮换必须一次性使用并检测重放；旧 token 复用立即失效并告警

## 影响
不处理会导致重复/数据不一致或线上失败。

## 适用范围
适用：通用；不适用：不适用场景

## 来源
来源需求：m1；2026-11-01-m1-prd.md；证据：见实现记录/测试

