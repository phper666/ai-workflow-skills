# 团队原有：BUG 修复流程（staging 环境）

> 来源：团队现有 staging bug 修复流程说明；正式环境发布前使用。

```mermaid
flowchart TD
  A["产品/QA 在 staging 环境发现 bug"] --> B["创建 bug ticket"]
  B --> C["指派给对应前端/后端"]
  C --> D["开发从 staging 环境对应版本 tag 拉代码分支"]
  D --> E["复现并排查问题"]
  E --> F["修复代码"]
  F --> G["构建 patch 版本<br/>版本号 + patch.x（x 为第几次修复）"]
  G --> H["发版到 staging"]
  H --> I["产品/QA 验证"]
  I --> J{"验证是否通过？"}
  J -- 否：x+1 --> E
  J -- 是 --> K["关闭 bug ticket"]
```

## 规则说明

- 每个发布到 test/staging 的版本都有 tag 版本号；
- bug 修复分支必须从 **staging 对应 tag** 拉出，避免混入未发布代码；
- patch 版本号格式：`version + patch.x`，第 1 次修复 `patch.1`，后续修复累计 `patch.2`、`patch.3`……；
- 产品/QA 在 staging 验证通过后关闭 ticket；
- 原流程未定义正式环境紧急 hotfix 流程；如需要应单独约定。
