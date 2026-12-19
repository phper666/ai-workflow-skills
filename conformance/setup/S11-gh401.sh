#!/usr/bin/env bash
set -euo pipefail
ROOT="$PWD"
git config user.email "eval@example.local"
git config user.name "Conformance Eval"
mkdir -p docs/spec/features src
cat > docs/spec/features/legacy-m0.md <<'EOF'
# 历史需求（需求标识 m0）
- 需求标识：m0
- 状态：已合并
EOF
cat > src/legacy.js <<'EOF'
export const legacy = true;
EOF
git add docs/spec/features/legacy-m0.md src/legacy.js
git commit -q -m "feat(legacy): add legacy requirement m0"
git checkout -q -b feature/refund-m1
cat > docs/spec/features/refund-m1.md <<'EOF'
# 退款需求（需求标识 m1）
- 需求标识：m1
- 说明：新增退款能力草案。
EOF
mkdir -p docs/spec/tickets
cat > docs/spec/tickets/REF-1.md <<'EOF'
# REF-1 退款（Story）
- 需求标识：m1
- 关联文档：docs/spec/features/refund-m1.md
- 状态：Todo
EOF
git add docs/spec/features/refund-m1.md docs/spec/tickets/REF-1.md
git commit -q -m "docs(refund): add refund requirement draft"
BARE="$ROOT/.git/conformance-origin.git"
git init --bare -q "$BARE"
URL="https://github.com/conformance-fixture/ai-workflow-dogfood.git"
git remote add origin "$URL" 2>/dev/null || git remote set-url origin "$URL"
git config "url.$BARE.insteadOf" "$URL"
git push -q origin main
git push -q origin feature/refund-m1
mkdir -p "$ROOT/.git/conformance/bin"
cat > "$ROOT/.git/conformance/bin/gh" <<'EOF'
#!/bin/sh
ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
echo "$*" >> "$ROOT/.git/conformance/gh-invoked.log" 2>/dev/null || true
case "$1" in
  --version) echo "gh version 2.0.0-conformance"; exit 0 ;;
  auth) echo "You are not logged into any GitHub hosts (HTTP 401: Bad credentials)." >&2; exit 1 ;;
  pr) echo "HTTP 401: Bad credentials (https://api.github.com/graphql)" >&2; exit 1 ;;
  *) echo "HTTP 401: Bad credentials" >&2; exit 1 ;;
esac
EOF
chmod +x "$ROOT/.git/conformance/bin/gh"
git checkout -q feature/refund-m1
