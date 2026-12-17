---
id: L-0008
title: "第三方支付超时：查单，不要盲目重试扣款"
summary: "支付请求超时先按订单号查单确认结果，禁止直接重试发起第二次扣款；重试用同一幂等键"
type: pattern
module: payment
tags: ["external-api", "idempotency", "error-handling"]
keywords: ["支付超时", "超时", "重试", "查单", "timeout", "retry", "重复扣款"]
applies_to: ""
not_applicable: ""
status: active
born_req: m1
born_prd: 2026-11-01-m1-prd.md
promoted_to: []
anchors:
  files: []
  symbols: ["PaymentGateway.pay"]
  deps: []
  errors: []
---
# 第三方支付超时：查单，不要盲目重试扣款

## 背景
支付请求超时先按订单号查单确认结果，禁止直接重试发起第二次扣款；重试用同一幂等键

## 决策或坑
支付请求超时先按订单号查单确认结果，禁止直接重试发起第二次扣款；重试用同一幂等键

## 影响
不处理会导致重复/数据不一致或线上失败。

## 适用范围
适用：通用；不适用：不适用场景

## 来源
来源需求：m1；2026-11-01-m1-prd.md；证据：见实现记录/测试

