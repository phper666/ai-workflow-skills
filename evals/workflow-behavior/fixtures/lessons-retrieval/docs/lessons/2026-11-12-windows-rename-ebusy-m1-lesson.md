---
id: L-0012
title: "Windows 覆盖安装 rename 旧目录会 EBUSY"
summary: "Windows 文件被占用时 overlay rename 旧目录抛 EBUSY/EPERM/ENOTEMPTY；需重试/延迟替换/失败回滚"
type: code-pitfall
module: updater
tags: ["windows", "file-io", "electron", "error-handling"]
keywords: ["EBUSY", "EPERM", "ENOTEMPTY", "rename", "覆盖安装", "文件占用", "文件锁", "overlay", "Windows"]
applies_to: "win32, electron>=37"
not_applicable: "macOS/Linux"
status: active
born_req: m1
born_prd: 2026-11-01-m1-prd.md
promoted_to: []
anchors:
  files: ["src/main/updater.ts"]
  symbols: ["Updater.swap"]
  deps: ["electron@37"]
  errors: ["EBUSY", "EPERM", "ENOTEMPTY"]
---
# Windows 覆盖安装 rename 旧目录会 EBUSY

## 背景
Windows 文件被占用时 overlay rename 旧目录抛 EBUSY/EPERM/ENOTEMPTY；需重试/延迟替换/失败回滚

## 决策或坑
Windows 文件被占用时 overlay rename 旧目录抛 EBUSY/EPERM/ENOTEMPTY；需重试/延迟替换/失败回滚

## 影响
不处理会导致重复/数据不一致或线上失败。

## 适用范围
适用：win32, electron>=37；不适用：macOS/Linux

## 来源
来源需求：m1；2026-11-01-m1-prd.md；证据：见实现记录/测试

