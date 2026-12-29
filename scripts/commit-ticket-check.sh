#!/bin/bash
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
exec bash "$DIR/run-python.sh" "$DIR/commit_ticket_check.py" "$@"
