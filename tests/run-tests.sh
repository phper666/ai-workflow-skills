#!/bin/sh
# 对每个可用运行时（node / bun / python3）跑同一套 toolchain 集成测试，
# 防止 toolchain.mjs 与 toolchain.py 行为漂移。
# 测试驱动本身用 python3 unittest；产品运行不需要 Python。
set -u

cd "$(dirname "$0")/.."

if ! command -v python3 >/dev/null 2>&1; then
  echo "tests/run-tests.sh 需要 python3 运行 unittest 驱动（被测执行器/产品运行不要求 Python）" >&2
  exit 2
fi

ran=0
failed=0
for rt in node bun python3; do
  if command -v "$rt" >/dev/null 2>&1; then
    echo "== TOOLCHAIN_RUNTIME=$rt =="
    if ! TOOLCHAIN_RUNTIME="$rt" python3 -m unittest discover -s tests -q; then
      failed=$((failed + 1))
    fi
    ran=$((ran + 1))
  fi
done

if [ "$ran" -eq 0 ]; then
  echo "没有可用的 node / bun / python3 运行时，无法运行测试" >&2
  exit 2
fi

if [ "$failed" -ne 0 ]; then
  echo "FAIL: $failed/$ran runtime suite(s) failed" >&2
  exit 1
fi

echo "OK: ran $ran runtime suite(s)"
