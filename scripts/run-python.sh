#!/usr/bin/env bash
# 所有 workflow Python 脚本的统一入口：先检查 Python 3.10+ 再执行。
# 用法：bash scripts/run-python.sh scripts/workflow-check.py --repo .
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
if [ "$#" -lt 1 ]; then
  printf '%s\n' "用法: bash scripts/run-python.sh <python-script-or-args...>" >&2
  exit 1
fi
if ! bash "$DIR/ensure-python.sh" --check --quiet; then
  exit 2
fi
PY="${PYTHON_BIN:-python3}"
exec "$PY" "$@"
