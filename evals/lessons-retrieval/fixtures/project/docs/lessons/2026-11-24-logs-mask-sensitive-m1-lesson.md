---
id: L-0024
title: "日志里禁止输出 token 与敏感字段"
summary: "日志/错误上报必须脱敏 token、password、cookie、PII；审计字段只记录哈希或掩码"
type: pitfall
module: platform
tags: ["security", "error-handling"]
keywords: ["日志", "脱敏", "token", "password", "cookie", "PII", "敏感字段", "mask", "明文"]
applies_to: ""
not_applicable: ""
status: active
born_req: m1
born_prd: 2026-11-01-m1-prd.md
promoted_to: []
anchors:
  files: ["src/platform/logger.ts"]
  symbols: []
  deps: []
  errors: []
---
# 日志里禁止输出 token 与敏感字段

## 背景
日志/错误上报必须脱敏 token、password、cookie、PII；审计字段只记录哈希或掩码

## 决策或坑
日志/错误上报必须脱敏 token、password、cookie、PII；审计字段只记录哈希或掩码

## 影响
不处理会导致重复/数据不一致或线上失败。

## 适用范围
适用：通用；不适用：不适用场景

## 来源
来源需求：m1；2026-11-01-m1-prd.md；证据：见实现记录/测试

