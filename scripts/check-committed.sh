#!/usr/bin/env bash
# The committed store must open read-only; verification runs separately on a
# disposable generated store and never replaces this file.
set -euo pipefail

RELATE="${RELATE:-./bin/relate}"
STORE="${1:-store/catalog.rl}"

if [ ! -f "$STORE" ]; then
  echo "FAIL committed: store is missing: $STORE" >&2
  exit 1
fi

echo "-- committed store opens read-only"
if ! out=$("$RELATE" query --database "$STORE" --read-only --mode table <<'CYPHER'
MATCH (n) RETURN count(n) AS total_nodes
CYPHER
); then
  echo "FAIL committed: store does not open read-only"
  exit 1
fi
echo "$out" | tail -n +3 | sed 's/^/   /'
echo "$out" | grep -qE '[0-9]+' || { echo "FAIL committed: no row count returned"; exit 1; }
# Pass M1: the committed store must already be normalized, otherwise every
# rebuild would churn `store/catalog.rl` in git again (idempotent check —
# a normalized file passes unchanged).
${PYTHON:-python3} scripts/normalize_store.py --check "$STORE"
echo "   OK"
