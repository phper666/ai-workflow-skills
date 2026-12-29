#!/bin/bash
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
exec bash "$DIR/run-python.sh" "$DIR/install_ticket_hooks.py" "$@"
