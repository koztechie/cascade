#!/usr/bin/env bash
# Run all seven demo queries (queries/01..07) with the parameters recorded
# at data generation.
set -euo pipefail

RELATE="${RELATE:-./bin/relate}"
STORE="${1:-store/catalog.rl}"
PARAMS="data/demo_params.json"

SKU=$(${PYTHON:-python3} -c "import json;print(json.load(open('$PARAMS'))['sku'])")
FROM=$(${PYTHON:-python3} -c "import json;print(json.load(open('$PARAMS'))['merge_from'])")
TO=$(${PYTHON:-python3} -c "import json;print(json.load(open('$PARAMS'))['merge_into'])")

echo "## Cascade demo — store: $STORE"

echo
echo "### 01 — What is within four hops of $SKU?"
"$RELATE" query --database "$STORE" --read-only --param "sku=$SKU" --mode table \
  < queries/01_neighbourhood.cypher

echo
echo "### 02 — Which rejected listings match a synthetic required-field contract on their marketplace route?"
"$RELATE" query --database "$STORE" --read-only --mode table \
  < queries/02_rejected_root_cause.cypher

echo
echo "### 03 — What is invisible or unlinked right now?"
"$RELATE" query --database "$STORE" --read-only --mode table \
  < queries/03_orphans.cypher

echo
echo "### 04 — Merge impact inventory: what merging $FROM into $TO touches (not a simulation)"
"$RELATE" query --database "$STORE" --read-only --param "from=$FROM" --param "to=$TO" --mode table \
  < queries/04_merge_impact_inventory.cypher

echo
echo "### 05 — Which active/pending products match synthetic field contracts in the modeled risk set?"
"$RELATE" query --database "$STORE" --read-only --mode table \
  < queries/05_rejection_risk.cypher

echo
AS_OF="${AS_OF:-2026-12-09}"
echo "### 06 — Which promos are unknown, future, active or expired as of $AS_OF?"
"$RELATE" query --database "$STORE" --read-only --mode table \
  --param "as_of=\"$AS_OF\"" < queries/06_active_vs_expired.cypher \
  | sed 's/[[:space:]]*$//'

echo
echo "### 07 — Which field backfill would clear the most modeled contract violations?"
"$RELATE" query --database "$STORE" --read-only --mode table \
  < queries/07_remediation.cypher

# Pass M1 legacy: the queries used to open the store read-write and
# re-randomize shard ids; they run --read-only now, so this is a --check:
# it cannot write, it only flags a non-canonical store (stderr — stdout
# is the demo; your own data passes straight through).
${PYTHON:-python3} scripts/normalize_store.py --check "$STORE" >&2 || \
  echo "note: store is not in canonical synthetic form (fine for your own data; 'make store' normalizes the synthetic build)" >&2
