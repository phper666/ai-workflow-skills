---
id: L-0005
title: "重复提交下单：幂等键 + 唯一约束"
summary: "客户端生成 Idempotency-Key，服务端唯一约束+同键返回同一结果，UI 禁用按钮不能替代幂等"
type: pattern
module: order
tags: ["idempotency", "validation", "api-contract"]
keywords: ["重复下单", "重复提交", "重复订单", "幂等键", "Idempotency-Key", "唯一约束"]
applies_to: ""
not_applicable: ""
status: active
born_req: m1
born_prd: 2026-11-01-m1-prd.md
promoted_to: ["CR-014"]
anchors:
  files: ["src/order/create.ts"]
  symbols: ["OrderService.create"]
  deps: []
  errors: []
---
# 重复提交下单：幂等键 + 唯一约束

## 背景
客户端生成 Idempotency-Key，服务端唯一约束+同键返回同一结果，UI 禁用按钮不能替代幂等

## 决策或坑
客户端生成 Idempotency-Key，服务端唯一约束+同键返回同一结果，UI 禁用按钮不能替代幂等

## 影响
不处理会导致重复/数据不一致或线上失败。

## 适用范围
适用：通用；不适用：不适用场景

## 来源
来源需求：m1；2026-11-01-m1-prd.md；证据：见实现记录/测试

