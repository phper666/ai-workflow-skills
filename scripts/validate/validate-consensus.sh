#!/usr/bin/env bash
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
PY="${PYTHON_BIN:-python3}"
if ! bash "$DIR/../ensure-python.sh" --check --quiet; then
  exit 2
fi
exec "$PY" "$DIR/validate_lib.py" consensus "$@"
