---
id: L-0011
title: "退款并发：同一笔支付只允许一个进行中退款"
summary: "退款接口用唯一约束/状态机保证同支付只有一笔进行中退款，避免超退与重复退款"
type: pitfall
module: payment
tags: ["concurrency", "state-machine", "transaction"]
keywords: ["退款", "并发", "超退", "重复退款", "进行中", "唯一约束", "refund"]
applies_to: ""
not_applicable: ""
status: active
born_req: m1
born_prd: 2026-11-01-m1-prd.md
promoted_to: []
anchors:
  files: ["src/payment/refund.ts"]
  symbols: ["RefundService.create"]
  deps: []
  errors: []
---
# 退款并发：同一笔支付只允许一个进行中退款

## 背景
退款接口用唯一约束/状态机保证同支付只有一笔进行中退款，避免超退与重复退款

## 决策或坑
退款接口用唯一约束/状态机保证同支付只有一笔进行中退款，避免超退与重复退款

## 影响
不处理会导致重复/数据不一致或线上失败。

## 适用范围
适用：通用；不适用：不适用场景

## 来源
来源需求：m1；2026-11-01-m1-prd.md；证据：见实现记录/测试

