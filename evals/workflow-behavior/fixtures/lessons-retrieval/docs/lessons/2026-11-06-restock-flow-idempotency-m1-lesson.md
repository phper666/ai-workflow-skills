---
id: L-0006
title: "库存回补按流水幂等，禁止直接 +1"
summary: "取消/退款回补库存要有库存流水唯一键，重复事件再次回补必须被幂等拦截"
type: pitfall
module: order
tags: ["concurrency", "transaction", "idempotency"]
keywords: ["库存回补", "回补库存", "重复回补", "库存流水", "流水", "restock"]
applies_to: ""
not_applicable: ""
status: active
born_req: m1
born_prd: 2026-11-01-m1-prd.md
promoted_to: []
anchors:
  files: ["src/order/restock.ts"]
  symbols: ["StockService.restock"]
  deps: []
  errors: []
---
# 库存回补按流水幂等，禁止直接 +1

## 背景
取消/退款回补库存要有库存流水唯一键，重复事件再次回补必须被幂等拦截

## 决策或坑
取消/退款回补库存要有库存流水唯一键，重复事件再次回补必须被幂等拦截

## 影响
不处理会导致重复/数据不一致或线上失败。

## 适用范围
适用：通用；不适用：不适用场景

## 来源
来源需求：m1；2026-11-01-m1-prd.md；证据：见实现记录/测试

