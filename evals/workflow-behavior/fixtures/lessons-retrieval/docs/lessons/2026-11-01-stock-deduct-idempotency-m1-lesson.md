---
id: L-0001
title: "并发扣减库存必须幂等"
summary: "多请求并发扣库存缺幂等键会重复扣减；用事务+幂等键/条件更新并写回归测试"
type: code-pitfall
module: order
tags: ["concurrency", "idempotency", "transaction"]
keywords: ["并发扣库存", "并发扣减", "订单库存", "重复扣减", "超卖", "幂等", "idempotency", "stock", "deduct"]
applies_to: ""
not_applicable: ""
status: active
born_req: m1
born_prd: 2026-11-01-m1-prd.md
promoted_to: ["CR-014", "test:T-023"]
anchors:
  files: ["src/order/stock.ts"]
  symbols: ["StockService.deduct"]
  deps: []
  errors: ["DUPLICATE_DEDUCT"]
---
# 并发扣减库存必须幂等

## 背景
多请求并发扣库存缺幂等键会重复扣减；用事务+幂等键/条件更新并写回归测试

## 决策或坑
多请求并发扣库存缺幂等键会重复扣减；用事务+幂等键/条件更新并写回归测试

## 影响
不处理会导致重复/数据不一致或线上失败。

## 适用范围
适用：通用；不适用：不适用场景

## 来源
来源需求：m1；2026-11-01-m1-prd.md；证据：CR-014 / test:T-023

