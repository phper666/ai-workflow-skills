---
id: SL-0002
title: "多模块全局 CSS 类名前缀撞车导致跨模块样式泄漏"
summary: "多个模块 CSS 全局加载时，共享类名前缀会让一个模块的样式泄漏到另一个模块；新模块选前缀前先 grep 已有前缀表，必要时按模块重命名并加域隔离"
type: pitfall
module: ui
tags: ["ui", "integration"]
keywords: ["CSS", "类名前缀", "class prefix", "样式泄漏", "全局样式", "撞车", "多模块", "scope css"]
applies_to: "多模块全局 CSS（SPA/Electron 渲染层）"
not_applicable: "CSS Modules/shadow DOM/样式独立打包"
status: active
scope: shared
born_req: ""
born_prd: ""
promoted_to: []
anchors:
  files: []
  symbols: []
  deps: []
  errors: []
---
# 多模块全局 CSS 类名前缀撞车

## 背景
笔记模块搜索框出现双圈边框/不回流；两轮修 input 盒模型无效；根因是通知中心模块同名类（`.nt-` 前缀）样式泄漏到笔记模块。

## 决策或坑
- 所有模块 CSS 全局加载时，**类名前缀就是命名空间**；两个模块使用相同/相近前缀会双向污染。
- 新模块定类名前缀前先 grep 已有模块前缀表（或建立项目前缀表约定）。
- 根治：模块类名唯一前缀全量重命名；临时域内特异性压制只是创可贴。

## 影响
症状离根因极远（样式双圈查两轮才定位到另一模块 CSS），不根治会撞一个堵一个。

## 适用范围
适用：CSS 全局共享的多模块前端（Electron/SPA）。
不适用：CSS Modules、shadow DOM、模块 CSS 独立加载。

## 来源
来自 dsh-hull-desktop 项目经验（去项目化）。
