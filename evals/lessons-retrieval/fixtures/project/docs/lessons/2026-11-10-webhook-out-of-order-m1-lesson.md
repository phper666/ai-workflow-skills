---
id: L-0010
title: "Webhook 乱序：用事件时间/版本号判定新旧"
summary: "Webhook 到达顺序不可信；按事件版本/业务时间比较，旧事件不得覆盖新状态"
type: pitfall
module: payment
tags: ["external-api", "state-machine", "integration"]
keywords: ["webhook", "乱序", "顺序", "版本号", "事件时间", "覆盖状态", "事件"]
applies_to: ""
not_applicable: ""
status: active
born_req: m1
born_prd: 2026-11-01-m1-prd.md
promoted_to: []
anchors:
  files: ["src/payment/webhook.ts"]
  symbols: ["PaymentWebhook.applyEvent"]
  deps: []
  errors: []
---
# Webhook 乱序：用事件时间/版本号判定新旧

## 背景
Webhook 到达顺序不可信；按事件版本/业务时间比较，旧事件不得覆盖新状态

## 决策或坑
Webhook 到达顺序不可信；按事件版本/业务时间比较，旧事件不得覆盖新状态

## 影响
不处理会导致重复/数据不一致或线上失败。

## 适用范围
适用：通用；不适用：不适用场景

## 来源
来源需求：m1；2026-11-01-m1-prd.md；证据：见实现记录/测试

