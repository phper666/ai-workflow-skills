---
id: L-0016
title: "macOS 签名后 zip 解压丢 exec 权限"
summary: "macOS 分发 zip 需保留二进制执行位或签名前处理；解压后无 exec 权限会启动失败"
type: pitfall
module: updater
tags: ["electron", "file-io", "security"]
keywords: ["签名", "zip", "权限", "chmod", "exec", "macOS", "可执行"]
applies_to: "darwin, electron"
not_applicable: ""
status: active
born_req: m1
born_prd: 2026-11-01-m1-prd.md
promoted_to: []
anchors:
  files: ["scripts/package-mac.sh"]
  symbols: []
  deps: []
  errors: ["EACCES"]
---
# macOS 签名后 zip 解压丢 exec 权限

## 背景
macOS 分发 zip 需保留二进制执行位或签名前处理；解压后无 exec 权限会启动失败

## 决策或坑
macOS 分发 zip 需保留二进制执行位或签名前处理；解压后无 exec 权限会启动失败

## 影响
不处理会导致重复/数据不一致或线上失败。

## 适用范围
适用：darwin, electron；不适用：不适用场景

## 来源
来源需求：m1；2026-11-01-m1-prd.md；证据：见实现记录/测试

