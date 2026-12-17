---
id: L-0014
title: "自动更新 channel 不一致导致静默不更新"
summary: "latest.yml 与 electron-updater channel 不一致会静默失败不更新；发版配置必须一致并加启动检查"
type: pitfall
module: updater
tags: ["electron", "config", "integration"]
keywords: ["自动更新", "channel", "latest.yml", "electron-updater", "静默失败", "不更新", "更新渠道"]
applies_to: ""
not_applicable: ""
status: active
born_req: m1
born_prd: 2026-11-01-m1-prd.md
promoted_to: ["CR-021"]
anchors:
  files: ["src/main/updater-config.ts"]
  symbols: []
  deps: []
  errors: []
---
# 自动更新 channel 不一致导致静默不更新

## 背景
latest.yml 与 electron-updater channel 不一致会静默失败不更新；发版配置必须一致并加启动检查

## 决策或坑
latest.yml 与 electron-updater channel 不一致会静默失败不更新；发版配置必须一致并加启动检查

## 影响
不处理会导致重复/数据不一致或线上失败。

## 适用范围
适用：通用；不适用：不适用场景

## 来源
来源需求：m1；2026-11-01-m1-prd.md；证据：见实现记录/测试

