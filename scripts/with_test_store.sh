#!/usr/bin/env bash
# Build an isolated synthetic store and run one verification command against it.
set -euo pipefail

if [ "$#" -eq 0 ]; then
  echo "usage: with_test_store.sh command [args...]" >&2
  exit 2
fi

RELATE="${RELATE:-./bin/relate}"
PYTHON="${PYTHON:-python3}"
tmpdir=$(mktemp -d "${TMPDIR:-/tmp}/cascade-test.XXXXXX")
trap 'rm -rf "$tmpdir"' EXIT

store="$tmpdir/catalog.rl"
load_script="$tmpdir/load.cypher"
params="$tmpdir/demo_params.json"

CASCADE_OUT="$load_script" CASCADE_PARAMS_OUT="$params" \
  "$PYTHON" scripts/generate_data.py >/dev/null
"$RELATE" query --database "$store" --write < "$load_script"
"$PYTHON" scripts/normalize_store.py "$store" >&2

export RELATE PYTHON
export STORE="$store" PARAMS="$params" LOAD_SCRIPT="$load_script"
export STORE_LABEL=store/catalog.rl
"$@"
