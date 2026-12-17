# shared-lessons（团队共享经验层）

放**去项目化、跨项目复用**的 lessons（与项目 `docs/lessons/` 分层）：

- 进入条件：至少两个项目/模块真正复用，或明确的通用栈/平台坑；过三硬标准（可复用/非显而易见/有代价）。
- 必须去项目化：去业务名/私有路径/内部代号；保留问题类型、等价错误码/包名/版本、反例和适用边界。
- 必填：`id`（全局共享 ID）、`module`/`tags`、`keywords`、`applies_to`、`not_applicable`、`source`、`status`。
- 共享库由 `lesson-deposit` 随 skill 分发；项目消费方按 ID 只读引用，**禁止复制项目 lesson 文件到其它项目**。
- 重复/高风险条目升级到 `templates/` 的 CQ/CR/工具规则/测试模板并回填 `promoted_to`；共享库本身也维护 `INDEX.md`。
