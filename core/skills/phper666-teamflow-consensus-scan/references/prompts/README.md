# 共识扫描 Prompt Pack（v1）

本目录把原来 `SKILL.md` 里“三行视角表”的隐式提示词拆成可组合的 prompt 文件：

| 文件 | 用途 |
|:--|:--|
| `wrapper.md` | 所有视角共用的角色原则、输入约定、硬性要求、严重度口径与输出格式 |
| `role-be.md` | BE 视角目标 / 必查维度 / 非目标 |
| `role-fe.md` | FE 视角目标 / 必查维度 / 非目标 |
| `role-qa.md` | QA 视角目标 / 必查维度 / 非目标 |
| `merge.md` | 合并三视角报告：语义去重、交叉引用、保留分歧 |
| `adjudicate.md` | 独立裁决：证据复核、重新定级、标记人工分诊 |

## 使用方式

### fast（默认，单 agent 三视角）

1. 加载 `wrapper.md` + `role-{be|fe|qa}.md`；
2. 对每个视角分别执行扫描：
   - 输入同一份共识当前版本（长文按章节/规则分块）；
   - `<rules>` = `docs/spec/扫描规则.md`（如存在）+ `references/扫描规则库.md`；
   - `<context>` = PRD/原型/代码摘录（如有）；
3. 视角之间不要把上一视角的完整发现带入下一次扫描（只在 merge 阶段合并）；
4. 三个视角完成后用 `merge.md` 去重，再用 `adjudicate.md` 复核/定级；
5. 人工分诊 P0/P1/P2，再走 `SKILL.md` Phase 4 创建/更新 Q-items。

### deep（复杂 / 安全敏感 / 跨模块推荐）

- BE、FE、QA 分别在**独立 session**（可选不同模型）加载对应 prompt 扫描；
- 扫描完由独立的 adjudicator（不参与扫描）执行 `adjudicate.md`；
- 保留视角分歧，不强行统一。

## 与现有产物的关系

- 扫描报告：按 `wrapper.md` 的输出格式（覆盖清单 / 发现表 / 待确认问题 / 规则命中 / 汇总）；
- Q-item：仍按 `core/templates/q-item.md` + `core/templates/comment.md` 落载体，核心字段与回读校验按 `SKILL.md` Phase 4 执行；
- 扫描报告里的证据、置信度、建议测试场景在落 Q-item 时写入问题描述或【补充】评论（不改变 Q-item 核心 schema）。

## 测试

`evals/scan-prompt-pack/` 提供固定用例和断言；静态校验脚本为 `scripts/validate-scan-prompt-pack.py`。
