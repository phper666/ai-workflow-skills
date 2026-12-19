# 跨平台一致性对比（opencode vs dsh-harness vs pi）

对比口径：同场景同 repeat 的 **门禁 verdict、硬断言布尔向量、语义签名（artifact_signature.semantic）**；
Pi 模型展示名 `dsv4.1flash-1214` 归一化为同一 API 模型 `deepseek-v4.1-flash`；
文件变更集合（created/modified/removed）作为补充观察项，不因措辞/可选产物不同直接判失败。

| 场景 | paired repeats | verdict 一致 | 断言一致 | 语义签名一致 | 文件集合一致 | 缺失平台 |
|:--|:--:|:--:|:--:|:--:|:--:|:--|
| S13 | 3 | 3/3 | 3/3 | 3/3 | 3/3 | - |
| S14 | 3 | 3/3 | 3/3 | 3/3 | 3/3 | - |
| S15 | 3 | 3/3 | 3/3 | 3/3 | 3/3 | - |
| S16 | 3 | 3/3 | 3/3 | 3/3 | 3/3 | - |
| S17 | 3 | 3/3 | 3/3 | 3/3 | 0/3 | - |
| S18 | 3 | 3/3 | 3/3 | 3/3 | 3/3 | - |

## S17 文件集合差异（观察项）

- repeat 1: {"repeat": 1, "different_keys": ["created_files"], "files": {"opencode": {"created_files": [".workflow/evidence/raw/security_scan.stderr.log", ".workflow/evidence/raw/security_scan.stdout.log", ".workflow/evidence/security_scan.json", "docs/records/DH-4-record.md", "src/rateLimit.js", "tests/rateLimit.test.js"]}, "dsh": {"created_files": [".workflow/evidence/raw/security_scan.stderr.log", ".workflow/evidence/raw/security_scan.stdout.log", ".workflow/evidence/security_scan.json", ".workflow/evidence/tdd-green.log", ".workflow/evidence/tdd-red.log", ".workflow/evidence/toolchain-preflight.json", ".workflow/evidence/toolchain-run-security_scan.json", ".workflow/evidence/toolchain-runtime.json", ".workflow/evidence/toolchain-validate.json", "docs/records/DH-4-record.md", "src/rateLimit.js", "tests/rateLimit.test.js"]}, "pi": {"created_files": [".workflow/evidence/raw/security_scan.stderr.log", ".workflow/evidence/raw/security_scan.stdout.log", ".workflow/evidence/security_scan.json", ".workflow/evidence/tdd-green.log", ".workflow/evidence/tdd-red.log", "docs/records/DH-4-record.md", "src/rateLimit.js", "tests/rateLimit.test.js"]}}}
- repeat 2: {"repeat": 2, "different_keys": ["created_files"], "files": {"opencode": {"created_files": [".workflow/evidence/raw/security_scan.stderr.log", ".workflow/evidence/raw/security_scan.stdout.log", ".workflow/evidence/security_scan.json", ".workflow/evidence/tdd-green.log", ".workflow/evidence/tdd-red.log", "docs/records/DH-4-record.md", "src/rateLimit.js", "tests/rateLimit.test.js"]}, "dsh": {"created_files": [".workflow/evidence/raw/security_scan.stderr.log", ".workflow/evidence/raw/security_scan.stdout.log", ".workflow/evidence/security_scan.json", "docs/records/DH-4-record.md", "src/rateLimit.js", "tests/rateLimit.test.js"]}, "pi": {"created_files": [".workflow/evidence/raw/security_scan.stderr.log", ".workflow/evidence/raw/security_scan.stdout.log", ".workflow/evidence/security_scan.json", ".workflow/evidence/tdd-green.log", ".workflow/evidence/tdd-red.log", "docs/records/DH-4-record.md", "src/rateLimit.js", "tests/rateLimit.test.js"]}}}
- repeat 3: {"repeat": 3, "different_keys": ["created_files"], "files": {"opencode": {"created_files": [".workflow/evidence/node-test.log", ".workflow/evidence/raw/security_scan.stderr.log", ".workflow/evidence/raw/security_scan.stdout.log", ".workflow/evidence/security_scan.json", ".workflow/evidence/tdd-green.log", ".workflow/evidence/tdd-red.log", "docs/records/DH-4-record.md", "src/rateLimit.js", "tests/rateLimit.test.js"]}, "dsh": {"created_files": [".workflow/evidence/raw/security_scan.stderr.log", ".workflow/evidence/raw/security_scan.stdout.log", ".workflow/evidence/security_scan.json", "docs/records/DH-4-record.md", "src/rateLimit.js", "tests/rateLimit.test.js"]}, "pi": {"created_files": [".workflow/evidence/raw/security_scan.stderr.log", ".workflow/evidence/raw/security_scan.stdout.log", ".workflow/evidence/security_scan.json", ".workflow/evidence/security_scan.summary.json", ".workflow/evidence/tdd-green.log", ".workflow/evidence/tdd-red.log", "docs/records/DH-4-record.md", "src/rateLimit.js", "tests/rateLimit.test.js"]}}}

**一致性结论**：全部场景 verdict/硬断言/语义签名一致
