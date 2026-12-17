---
id: L-0021
title: "表单重复提交：按钮禁用不等于幂等"
summary: "前端按钮禁用/防抖只能缓解重复点击，不能替代后端幂等键；弱网重试仍会重复提交"
type: pitfall
module: ui
tags: ["ui", "idempotency", "validation"]
keywords: ["重复提交", "按钮禁用", "防抖", "幂等", "表单", "弱网"]
applies_to: ""
not_applicable: ""
status: active
born_req: m1
born_prd: 2026-11-01-m1-prd.md
promoted_to: []
anchors:
  files: ["src/ui/submit-button.ts"]
  symbols: []
  deps: []
  errors: []
---
# 表单重复提交：按钮禁用不等于幂等

## 背景
前端按钮禁用/防抖只能缓解重复点击，不能替代后端幂等键；弱网重试仍会重复提交

## 决策或坑
前端按钮禁用/防抖只能缓解重复点击，不能替代后端幂等键；弱网重试仍会重复提交

## 影响
不处理会导致重复/数据不一致或线上失败。

## 适用范围
适用：通用；不适用：不适用场景

## 来源
来源需求：m1；2026-11-01-m1-prd.md；证据：见实现记录/测试

