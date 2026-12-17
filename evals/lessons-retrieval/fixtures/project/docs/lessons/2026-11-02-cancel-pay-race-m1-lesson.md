---
id: L-0002
title: "取消订单与支付回调竞态：先落状态再发消息"
summary: "取消订单与支付回调并发时用状态机条件更新先落终态，再发领域消息"
type: code-pitfall
module: order
tags: ["concurrency", "state-machine", "error-handling"]
keywords: ["取消订单", "支付回调", "竞态", "超时关单", "状态机", "先落状态", "发消息", "ORDER_STATE_CONFLICT"]
applies_to: ""
not_applicable: ""
status: active
born_req: m1
born_prd: 2026-11-01-m1-prd.md
promoted_to: []
anchors:
  files: ["src/order/cancel.ts"]
  symbols: ["OrderService.cancel"]
  deps: []
  errors: ["ORDER_STATE_CONFLICT"]
---
# 取消订单与支付回调竞态：先落状态再发消息

## 背景
取消订单与支付回调并发时用状态机条件更新先落终态，再发领域消息

## 决策或坑
取消订单与支付回调并发时用状态机条件更新先落终态，再发领域消息

## 影响
不处理会导致重复/数据不一致或线上失败。

## 适用范围
适用：通用；不适用：不适用场景

## 来源
来源需求：m1；2026-11-01-m1-prd.md；证据：见实现记录/测试

