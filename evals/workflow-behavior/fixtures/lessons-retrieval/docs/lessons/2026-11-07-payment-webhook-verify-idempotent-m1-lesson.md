---
id: L-0007
title: "支付回调必须幂等且验签前不落库"
summary: "支付回调先验签再处理，按事件 id 幂等去重；重复通知返回成功但不重复记账"
type: code-pitfall
module: payment
tags: ["external-api", "idempotency", "security", "error-handling"]
keywords: ["支付回调", "回调", "webhook", "验签", "签名", "重复通知", "幂等", "SIGNATURE_INVALID"]
applies_to: ""
not_applicable: ""
status: active
born_req: m1
born_prd: 2026-11-01-m1-prd.md
promoted_to: ["CR-021"]
anchors:
  files: ["src/payment/webhook.ts"]
  symbols: ["PaymentWebhook.handle"]
  deps: []
  errors: ["SIGNATURE_INVALID"]
---
# 支付回调必须幂等且验签前不落库

## 背景
支付回调先验签再处理，按事件 id 幂等去重；重复通知返回成功但不重复记账

## 决策或坑
支付回调先验签再处理，按事件 id 幂等去重；重复通知返回成功但不重复记账

## 影响
不处理会导致重复/数据不一致或线上失败。

## 适用范围
适用：通用；不适用：不适用场景

## 来源
来源需求：m1；2026-11-01-m1-prd.md；证据：见实现记录/测试

