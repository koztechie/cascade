#!/usr/bin/env bash
# Verify every demo query against the built store.
# Fails (exit 1) if any query errors or does not return the expected rows.
set -euo pipefail

RELATE="${RELATE:-./bin/relate}"
STORE="${1:-store/catalog.rl}"
PARAMS="data/demo_params.json"

# Row-cap guard (found by dry run #2): the official CLI defaults to 100 rows
# per statement when it detects an agent harness and stdout is not a terminal,
# which truncates gate output and fails verify for a reason that has nothing to
# do with the store. `make verify` exports RELATE_MAX_ROWS=0 for every target;
# this line covers running this script directly.
export RELATE_MAX_ROWS="${RELATE_MAX_ROWS:-0}"

SKU=$(${PYTHON:-python3} -c "import json;print(json.load(open('$PARAMS'))['sku'])")
FROM=$(${PYTHON:-python3} -c "import json;print(json.load(open('$PARAMS'))['merge_from'])")
TO=$(${PYTHON:-python3} -c "import json;print(json.load(open('$PARAMS'))['merge_into'])")

fail=0

# R1 helper — replaces the twelve copies of the old inline pattern
#   if ! out=$(...); then echo "FAIL NN: ..."; fail=1; else sed; greps; fi
#
#   query_out <display-lines | -> <exact-fail-message> <command...>
#
# On failure it prints the message verbatim, sets fail=1 and returns 1, so the
# caller's grep block is skipped — byte-identical stdout to the old pattern,
# on both the success and the error path. $out stays global on purpose: the
# caller greps the FULL output, not the displayed head.
query_out() {
  local lines="$1" msg="$2"
  shift 2
  if ! out=$("$@"); then
    echo "$msg"
    fail=1
    out=""
    return 1
  fi
  if [ "$lines" != "-" ]; then
    echo "$out" | sed -n "1,${lines}p"
  fi
  return 0
}

echo "== verify: $STORE (demo sku: $SKU) =="

echo "-- 01 neighbourhood"
if query_out 15 "FAIL 01: query errored" "$RELATE" query --database "$STORE" --read-only --param "sku=$SKU" --mode table < queries/01_neighbourhood.cypher; then
  echo "$out" | grep -q 'Listing' || { echo "FAIL 01: no reachable Listing"; fail=1; }
  echo "$out" | grep -q 'Rule'    || { echo "FAIL 01: no reachable Rule";    fail=1; }
  echo "$out" | grep -q 'Page'    || { echo "FAIL 01: no reachable Page";    fail=1; }
fi

echo "-- 02 marketplace-scoped missing-field matches"
if query_out 15 "FAIL 02: query errored" "$RELATE" query --database "$STORE" --read-only --param "sku=$SKU" --mode table < queries/02_rejected_root_cause.cypher; then
  echo "$out" | grep -q 'gtin' || { echo "FAIL 02: missing_field 'gtin' not found"; fail=1; }
  echo "$out" | grep -q 'Google Shopping' || { echo "FAIL 02: Google Shopping feed route missing"; fail=1; }
  echo "$out" | grep -q 'Facebook Shop' || { echo "FAIL 02: Facebook Shop feed route missing"; fail=1; }
fi
if ! contract_matches_json=$("$RELATE" query --database "$STORE" --read-only --mode json < queries/02_rejected_root_cause.cypher); then
  echo "FAIL 02: JSON query errored"
  fail=1
elif ! CONTRACT_MATCHES_JSON="$contract_matches_json" ${PYTHON:-python3} - <<'PY'
import json
import os

payload = json.loads(os.environ["CONTRACT_MATCHES_JSON"])
rows = payload["data"] if isinstance(payload, dict) else payload
expected = {
    ("L-0346-0", "NO-1346", "Wearables", "Facebook Shop", "Meta Catalog", "gtin"),
    ("L-0085-0", "PU-1085", "Audio", "Facebook Shop", "Meta Catalog", "gtin"),
    ("L-0250-0", "PU-1250", "Audio", "Facebook Shop", "Meta Catalog", "gtin"),
    ("L-0093-1", "VE-1093", "Wearables", "Facebook Shop", "Meta Catalog", "gtin"),
    ("L-0499-0", "AU-1499", "Sneakers", "Google Shopping", "Google Merchant Center", "gtin"),
    ("L-0081-0", "BR-1081", "Haircare", "Google Shopping", "Google Merchant Center", "gtin"),
    ("L-0256-0", "NO-1256", "Audio", "Google Shopping", "Google Merchant Center", "gtin"),
    ("L-0417-1", "OR-1417", "Fitness", "Google Shopping", "Google Merchant Center", "gtin"),
}
actual = {
    (
        row["listing"],
        row["sku"],
        row["category"],
        row["marketplace"],
        row["feed"],
        row["missing_field"],
    )
    for row in rows
}
assert len(rows) == len(expected) and actual == expected
PY
then
  echo "FAIL 02: modeled-match rows differ from the expected marketplace/feed set"
  fail=1
fi

echo "-- 03 invisible inventory"
if query_out 15 "FAIL 03: query errored" "$RELATE" query --database "$STORE" --read-only --mode table < queries/03_orphans.cypher; then
  echo "$out" | grep -q 'orphan_page'       || { echo "FAIL 03: no orphan pages";       fail=1; }
  echo "$out" | grep -q 'invisible_product' || { echo "FAIL 03: no invisible products"; fail=1; }
fi

echo "-- 04 merge impact inventory ($FROM -> $TO)"
if query_out 20 "FAIL 04: query errored" "$RELATE" query --database "$STORE" --read-only --param "from=$FROM" --param "to=$TO" --mode table < queries/04_merge_impact_inventory.cypher; then
  echo "$out" | grep -q 'rule'         || { echo "FAIL 04: no rule inventory rows";       fail=1; }
  echo "$out" | grep -q 'campaign'     || { echo "FAIL 04: no campaign inventory rows";   fail=1; }
  echo "$out" | grep -q 'feed_mapping' || { echo "FAIL 04: no mapping inventory rows";    fail=1; }
fi

echo "-- 05 MCP surface (read-only agent access)"
if ! mcp_out=$(printf '%s\n' \
    '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05"}}' \
    '{"jsonrpc":"2.0","id":2,"method":"tools/list"}' \
    '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"read_cypher","arguments":{"query":"MATCH (n:Product) RETURN count(n) AS c"}}}' \
    '{"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"read_cypher","arguments":{"query":"CREATE (x:Bad) RETURN x"}}}' \
    '{"jsonrpc":"2.0","id":5,"method":"tools/call","params":{"name":"blast_radius","arguments":{"sku":"PU-1004"}}}' \
    '{"jsonrpc":"2.0","id":6,"method":"tools/call","params":{"name":"rejection_causes","arguments":{}}}' \
    '{"jsonrpc":"2.0","id":7,"method":"tools/call","params":{"name":"remediation","arguments":{}}}' \
    '{"jsonrpc":"2.0","id":8,"method":"tools/call","params":{"name":"blast_radius","arguments":{"sku":"SKU-NOT-FOUND-TEST"}}}' \
    | "$RELATE" serve --mcp stdio --database "$STORE" --read-only); then
  echo "FAIL 05: MCP server exited non-zero"; fail=1
else
  grep -Fq '"name": "read_cypher"' <<< "$mcp_out" || { echo "FAIL 05: read_cypher missing"; fail=1; }
  grep -Fq '"name": "get_schema"' <<< "$mcp_out" || { echo "FAIL 05: get_schema missing"; fail=1; }
  grep -Fq 'row_count' <<< "$mcp_out" || { echo "FAIL 05: query through MCP failed"; fail=1; }
  grep -Fq '"isError": true' <<< "$mcp_out" || { echo "FAIL 05: write not refused"; fail=1; }
  grep -Fq '"name": "blast_radius"' <<< "$mcp_out" || { echo "FAIL 05: blast_radius missing from catalog"; fail=1; }
  grep -Fq '"name": "rejection_causes"' <<< "$mcp_out" || { echo "FAIL 05: rejection_causes missing from catalog"; fail=1; }
  grep -Fq 'Legacy tool name retained for MCP compatibility' <<< "$mcp_out" || { echo "FAIL 05: rejection_causes compatibility note missing"; fail=1; }
  grep -Fq '"name": "remediation"' <<< "$mcp_out" || { echo "FAIL 05: remediation missing from catalog"; fail=1; }
  grep -Fq 'listings' <<< "$mcp_out" || { echo "FAIL 05: blast_radius call failed"; fail=1; }
  grep -Fq 'modeled_matches' <<< "$mcp_out" || { echo "FAIL 05: rejection_causes call failed"; fail=1; }
  grep -Fq 'no marketplace rejection diagnostics' <<< "$mcp_out" || { echo "FAIL 05: rejection tool lacks its diagnostic limitation"; fail=1; }
  if grep -Fq '"causes":' <<< "$mcp_out"; then
    echo "FAIL 05: rejection tool still exposes a misleading causes field"
    fail=1
  fi
  grep -Fq 'modeled_contract_violations_cleared' <<< "$mcp_out" || { echo "FAIL 05: remediation count missing"; fail=1; }
  if ! MCP_OUT="$mcp_out" ${PYTHON:-python3} - <<'PY'
import json
import os

messages = [json.loads(line) for line in os.environ["MCP_OUT"].splitlines()
            if line.strip()]
response = next(message for message in messages if message.get("id") == 7)
payload = json.loads(response["result"]["content"][0]["text"])
row = payload["fix"][0]
assert row["products_to_fix"] == 41
assert row["modeled_contract_violations_cleared"] == 59
assert "synthetic required-field mappings" in payload["note"].lower()
assert "would clear" in payload["note"].lower()
assert "does not change data" in payload["note"].lower()
assert "no claim about predicted or prevented marketplace rejections" in payload["note"].lower()
assert "actual feed-sync eligibility and schedules are not modeled" in payload["note"].lower()
PY
  then
    echo "FAIL 05: MCP remediation scope or counts are incorrect"
    fail=1
  fi
  # blast_radius numeric parity (P0.5): the SAME expected values must come
  # from the CLI path and from the MCP tool, so moving SQL (pass R3) cannot
  # silently change them. Update these values together with the baseline in
  # gate 07 when the data changes intentionally.
  # Pattern styles are empirically verified against the real wire format:
  #   MCP stdout double-encodes the tool payload  -> grep -F 'key\": value'
  #   CLI --mode json is plain JSON, spacing may
  #   differ on the official binary               -> grep -E '"key": *value'
  cli_direct=$("$RELATE" query --database "$STORE" --read-only \
    --param "sku=$SKU" --mode json < queries/parts/direct_counts.cypher)
  echo "$cli_direct" | grep -Eq '"live_listings": *2' || { echo "FAIL 05: CLI live listings != 2"; fail=1; }
  echo "$cli_direct" | grep -Eq '"linked_product_pages": *1' || { echo "FAIL 05: CLI linked pages != 1"; fail=1; }
  echo "$cli_direct" | grep -Eq '"pages_to_unpublish": *0' || { echo "FAIL 05: CLI page-unpublish count != 0"; fail=1; }
  echo "$cli_direct" | grep -Eq '"pages_retained": *1' || { echo "FAIL 05: CLI retained-page count != 1"; fail=1; }
  echo "$cli_direct" | grep -Eq '"pages_for_review": *0' || { echo "FAIL 05: CLI page-review count != 0"; fail=1; }
  evidence_json=$("$RELATE" query --database "$STORE" --read-only \
    --param "sku=$SKU" --mode json < queries/parts/direct_evidence.cypher)
  if ! DIRECT_EVIDENCE_JSON="$evidence_json" ${PYTHON:-python3} - <<'PY'
import json
import os
from collections import Counter

rows = json.loads(os.environ["DIRECT_EVIDENCE_JSON"])
assert Counter((row["evidence_scope"], row["evidence_type"]) for row in rows) == {
    ("modeled_direct", "listing"): 2,
    ("modeled_direct", "product_page"): 1,
    ("category_context", "attached_feed_contract"): 1,
}
by_type = {}
for row in rows:
    by_type.setdefault(row["evidence_type"], []).append(row)
assert {row["entity_id"] for row in by_type["listing"]} == {
    "L-0004-0", "L-0004-1"
}
assert {row["impact_status"] for row in by_type["listing"]} == {"CONFIRMED"}
assert all("model rule" in row["status_reason"] for row in by_type["listing"])
assert by_type["product_page"][0]["entity_id"] == "/p/pu-1004"
assert by_type["product_page"][0]["lifecycle_policy"] == "retain_after_discontinuation"
assert by_type["product_page"][0]["impact_status"] == "CONTEXT"
assert "retains this page" in by_type["product_page"][0]["status_reason"]
assert by_type["attached_feed_contract"][0]["entity_id_kind"] == "composite_key"
assert by_type["attached_feed_contract"][0]["impact_status"] == "CONTEXT"
assert "violations are not assessed" in by_type["attached_feed_contract"][0]["status_reason"]
contract_id = by_type["attached_feed_contract"][0]["entity_id"]
assert contract_id["feed"] == {
    "name": "Google Merchant Center", "platform": "Google Shopping"
}
assert contract_id["category"] == {"name": "Sneakers", "level": "sub"}
assert contract_id["source_field"] == contract_id["target_field"] == "gtin"
assert not any(row["evidence_scope"] == "modeled_direct"
               for row in by_type["attached_feed_contract"])
assert [edge["type"] for edge in by_type["listing"][0]["path_relationships"]] == ["OFFERS"]
assert [edge["type"] for edge in by_type["product_page"][0]["path_relationships"]] == ["FEATURES"]
assert [edge["type"] for edge in by_type["attached_feed_contract"][0]["path_relationships"]] == [
    "IN_CATEGORY", "APPLIES_TO", "HAS_MAPPING"
]
assert all(row["path"] and row["path_nodes"] and row["path_relationships"] for row in rows)
assert all("lifecycle_policy" in row for row in rows)
assert all(row["impact_status"] in {
    "CONFIRMED", "CONDITIONAL", "REVIEW", "CONTEXT", "UNKNOWN"
} for row in rows)
PY
  then
    echo "FAIL 05: direct/category evidence has unexpected status or lacks its expected path, type or identity"
    fail=1
  fi
  for test_case in \
    "KR-1000 unpublish_on_discontinuation CONFIRMED" \
    "SU-1008 missing REVIEW"; do
    read -r test_sku expected_policy expected_status <<< "$test_case"
    counts_json=$("$RELATE" query --database "$STORE" --read-only \
      --param "sku=$test_sku" --mode json < queries/parts/direct_counts.cypher)
    page_json=$("$RELATE" query --database "$STORE" --read-only \
      --param "sku=$test_sku" --mode json < queries/parts/direct_evidence.cypher)
    if ! PAGE_EVIDENCE_JSON="$page_json" \
      PAGE_COUNTS_JSON="$counts_json" \
      EXPECTED_POLICY="$expected_policy" EXPECTED_STATUS="$expected_status" \
      ${PYTHON:-python3} - <<'PY'
import json
import os

counts = json.loads(os.environ["PAGE_COUNTS_JSON"])[0]
rows = json.loads(os.environ["PAGE_EVIDENCE_JSON"])
page = next(row for row in rows if row["evidence_type"] == "product_page")
expected_policy = os.environ["EXPECTED_POLICY"]
expected_policy = None if expected_policy == "missing" else expected_policy
assert page["lifecycle_policy"] == expected_policy
assert page["impact_status"] == os.environ["EXPECTED_STATUS"]
expected_counts = (
    (1, 0, 0) if expected_policy == "unpublish_on_discontinuation"
    else (0, 1, 0) if expected_policy == "retain_after_discontinuation"
    else (0, 0, 1)
)
assert (
    counts["pages_to_unpublish"],
    counts["pages_retained"],
    counts["pages_for_review"],
) == expected_counts
PY
    then
      echo "FAIL 05: lifecycle policy mapping is wrong for $test_sku"
      fail=1
    fi
  done
  grep -Fq 'direct_evidence' <<< "$mcp_out" || { echo "FAIL 05: blast_radius evidence missing"; fail=1; }
  grep -Fq 'category_evidence' <<< "$mcp_out" || { echo "FAIL 05: category evidence missing"; fail=1; }
  grep -Fq 'path_relationships' <<< "$mcp_out" || { echo "FAIL 05: blast_radius typed paths missing"; fail=1; }
  if ! MCP_OUT="$mcp_out" ${PYTHON:-python3} - <<'PY'
import json
import os
from collections import Counter

messages = [json.loads(line) for line in os.environ["MCP_OUT"].splitlines()
            if line.strip()]
response = next(message for message in messages if message.get("id") == 5)
payload = json.loads(response["result"]["content"][0]["text"])
statuses = {"CONFIRMED", "CONDITIONAL", "REVIEW", "CONTEXT", "UNKNOWN"}
assert payload["status"] == "FOUND"
assert payload["modeled_direct_counts"] == {
    "live_listings": 2,
    "linked_product_pages": 1,
    "pages_to_unpublish": 0,
    "pages_retained": 1,
    "pages_for_review": 0,
}
assert set(payload["impact_status_legend"]) == statuses
evidence = payload["direct_evidence"] + payload["category_evidence"]
assert Counter(row["impact_status"] for row in evidence) == {
    "CONFIRMED": 2, "CONTEXT": 2
}
assert all(row["status_reason"] for row in evidence)
missing_response = next(message for message in messages if message.get("id") == 8)
missing = json.loads(missing_response["result"]["content"][0]["text"])
assert missing == {
    "status": "NOT_FOUND",
    "sku": "SKU-NOT-FOUND-TEST",
    "message": "No Product matches this SKU in the current store.",
}
PY
  then
    echo "FAIL 05: MCP lookup or impact statuses are incorrect"
    fail=1
  fi
  grep -Fq 'L-0004-0' <<< "$mcp_out" || { echo "FAIL 05: blast_radius listing identity missing"; fail=1; }
  grep -Fq '/p/pu-1004' <<< "$mcp_out" || { echo "FAIL 05: blast_radius page identity missing"; fail=1; }
  grep -Fq 'type\": \"OFFERS' <<< "$mcp_out" || { echo "FAIL 05: blast_radius OFFERS type missing"; fail=1; }
  grep -Fq 'type\": \"FEATURES' <<< "$mcp_out" || { echo "FAIL 05: blast_radius FEATURES type missing"; fail=1; }
  grep -Fq 'modeled_direct_counts' <<< "$mcp_out" || { echo "FAIL 05: modeled direct counts missing"; fail=1; }
  grep -Fq 'live_listings\": 2' <<< "$mcp_out" || { echo "FAIL 05: MCP live listings != 2"; fail=1; }
  grep -Fq 'linked_product_pages\": 1' <<< "$mcp_out" || { echo "FAIL 05: MCP linked pages != 1"; fail=1; }
  grep -Fq 'category\": \"Sneakers' <<< "$mcp_out" || { echo "FAIL 05: blast_radius category != Sneakers"; fail=1; }
  grep -Fq 'rules\": 2' <<< "$mcp_out" || { echo "FAIL 05: blast_radius rules != 2"; fail=1; }
  grep -Fq 'campaigns\": 2' <<< "$mcp_out" || { echo "FAIL 05: blast_radius campaigns != 2"; fail=1; }
  grep -Fq 'segments\": 2' <<< "$mcp_out" || { echo "FAIL 05: blast_radius segments != 2"; fail=1; }
  grep -Fq 'feeds\": 1' <<< "$mcp_out" || { echo "FAIL 05: blast_radius feeds != 1"; fail=1; }
  grep -Fq 'lifecycle_policy' <<< "$mcp_out" || { echo "FAIL 05: blast_radius lifecycle policy missing"; fail=1; }
  grep -Fq 'direct = modeled impacts' <<< "$mcp_out" || { echo "FAIL 05: blast_radius honesty label missing"; fail=1; }
  cli_count=$("$RELATE" query --database "$STORE" --read-only --mode table <<'CYPHER'
MATCH (n:Product) RETURN count(n) AS products
CYPHER
)
  echo "$cli_count" | grep -q '600' || { echo "FAIL 05: CLI product count not 600"; fail=1; }
  grep -Fq '600' <<< "$mcp_out" || { echo "FAIL 05: MCP product count not 600 (CLI/MCP parity broken)"; fail=1; }
  echo "MCP handshake, reads, blast_radius tool, write refusal and CLI/MCP parity checked"
fi

echo "-- 06 modeled next-sync missing-field risk (active/pending scope)"
if query_out 12 "FAIL 06: query errored" "$RELATE" query --database "$STORE" --read-only --mode table < queries/05_rejection_risk.cypher; then
  echo "$out" | grep -q 'gtin'   || { echo "FAIL 06: no gtin-risk rows"; fail=1; }
  echo "$out" | grep -q 'active' || { echo "FAIL 06: no active products at risk"; fail=1; }
fi
if ! risk_json=$("$RELATE" query --database "$STORE" --read-only --mode json < queries/05_rejection_risk.cypher); then
  echo "FAIL 06: JSON query errored"
  fail=1
elif ! RISK_JSON="$risk_json" ${PYTHON:-python3} - <<'PY'
import json
import os

payload = json.loads(os.environ["RISK_JSON"])
rows = payload["data"] if isinstance(payload, dict) else payload
assert len(rows) == 59
assert len({row["sku"] for row in rows}) == 41
assert {row["status"] for row in rows} == {"active", "pending"}
assert all(row["missing_field"] == "gtin" for row in rows)
PY
then
  echo "FAIL 06: expected 41 active/pending products and 59 modeled product/feed matches"
  fail=1
fi

echo "-- 07 baseline counts (self-grading against the README numbers)"
if query_out 4 "FAIL 07: node count query errored" "$RELATE" query --database "$STORE" --read-only --mode table <<< 'MATCH (n) RETURN count(n) AS total_nodes'; then
  echo "$out" | grep -q '1667' || { echo "FAIL 07: node baseline drift (expected 1667)"; fail=1; }
fi
if query_out - "FAIL 07: relationship count query errored" "$RELATE" query --database "$STORE" --read-only --mode table <<< 'MATCH ()-[r]->() RETURN count(r) AS total_rels'; then
  echo "$out" | grep -q '3735' || { echo "FAIL 07: relationship baseline drift (expected 3735)"; fail=1; }
fi
if query_out - "FAIL 07: product count query errored" "$RELATE" query --database "$STORE" --read-only --mode table <<< 'MATCH (p:Product) RETURN count(p) AS products'; then
  echo "$out" | grep -q '600' || { echo "FAIL 07: product baseline drift (expected 600)"; fail=1; }
fi
if query_out - "FAIL 07: control count query errored" "$RELATE" query --database "$STORE" --read-only --mode table <<< 'MATCH (p:Product) WHERE p.gtin IS NOT NULL RETURN count(p) AS control_products'; then
  echo "$out" | grep -q '553' || { echo "FAIL 07: negative-control drift (expected 553)"; fail=1; }
  echo "   negative control: 553 products with gtin are never flagged"
fi

AS_OF="${AS_OF:-2026-12-09}"
echo "-- 08 temporal standing (unknown/future/active/expired as of $AS_OF)"
if ! promo_table=$("$RELATE" query --database "$STORE" --read-only \
    --mode table --param "as_of=\"$AS_OF\"" \
    < queries/06_active_vs_expired.cypher); then
  echo "FAIL 08: query errored"
  fail=1
else
  printf '%s\n' "$promo_table" | sed 's/[[:space:]]*$//'
fi
promo_query() {
  local date="$1"
  "$RELATE" query --database "$STORE" --read-only --mode json \
    --param "as_of=\"$date\"" < queries/06_active_vs_expired.cypher
}
if ! promo_default_json=$(promo_query 2026-12-09) ||
   ! promo_start_json=$(promo_query 2026-12-01) ||
   ! promo_end_json=$(promo_query 2026-12-31) ||
   ! promo_after_end_json=$(promo_query 2027-01-01) ||
   ! promo_null_asof_json=$("$RELATE" query --database "$STORE" --read-only \
     --mode json --param as_of=null < queries/06_active_vs_expired.cypher); then
  echo "FAIL 08: temporal status query errored for a pinned boundary date"
  fail=1
elif ! PROMO_DEFAULT_JSON="$promo_default_json" \
    PROMO_START_JSON="$promo_start_json" \
    PROMO_END_JSON="$promo_end_json" \
    PROMO_AFTER_END_JSON="$promo_after_end_json" \
    PROMO_NULL_ASOF_JSON="$promo_null_asof_json" \
    ${PYTHON:-python3} - <<'PY'
import json
import os


def statuses(name):
    rows = json.loads(os.environ[name])
    assert len(rows) == 3
    assert all("active_from" in row and "active_until" in row for row in rows)
    by_category = {row["category"]: row for row in rows}
    assert set(by_category) == {"Audio", "Skincare", "Sneakers"}
    assert by_category["Skincare"]["active_from"] is None
    return {row["category"]: row["status"] for row in rows}


assert statuses("PROMO_DEFAULT_JSON") == {
    "Audio": "expired",
    "Skincare": "unknown",
    "Sneakers": "future",
}
assert statuses("PROMO_START_JSON") == {
    "Audio": "active",
    "Skincare": "unknown",
    "Sneakers": "future",
}
assert statuses("PROMO_END_JSON") == {
    "Audio": "expired",
    "Skincare": "unknown",
    "Sneakers": "active",
}
assert statuses("PROMO_AFTER_END_JSON") == {
    "Audio": "expired",
    "Skincare": "unknown",
    "Sneakers": "expired",
}
assert statuses("PROMO_NULL_ASOF_JSON") == {
    "Audio": "unknown",
    "Skincare": "unknown",
    "Sneakers": "unknown",
}
PY
then
  echo "FAIL 08: promo states or inclusive date boundaries are incorrect"
  fail=1
else
  echo "   OK: four states, explicit-null handling and inclusive date boundaries"
fi

echo "-- 09 remediation (modeled active/pending contract violations a field backfill would clear)"
if query_out 6 "FAIL 09: query errored" "$RELATE" query --database "$STORE" --read-only --mode table < queries/07_remediation.cypher; then
  echo "$out" | grep -q 'gtin' || { echo "FAIL 09: gtin remediation row missing"; fail=1; }
fi
if ! remediation_json=$("$RELATE" query --database "$STORE" --read-only --mode json < queries/07_remediation.cypher); then
  echo "FAIL 09: JSON query errored"
  fail=1
elif ! REMEDIATION_JSON="$remediation_json" ${PYTHON:-python3} - <<'PY'
import json
import os

payload = json.loads(os.environ["REMEDIATION_JSON"])
rows = payload["data"] if isinstance(payload, dict) else payload
assert len(rows) == 1
assert rows[0]["missing_field"] == "gtin"
assert rows[0]["products_to_fix"] == 41
assert rows[0]["modeled_contract_violations_cleared"] == 59
PY
then
  echo "FAIL 09: remediation counts differ from modeled risk-set counts"
  fail=1
fi

echo "-- 10 parameter safety (injection-like sku must return nothing)"
if query_out 3 "FAIL 10: query errored" "$RELATE" query --database "$STORE" --read-only --param "sku=PU-1004'OR'1'='1" --mode table < queries/01_neighbourhood.cypher; then
  if echo "$out" | grep -q 'Listing'; then
    echo "FAIL 10: injection-like parameter returned data — parameterization broken"
    fail=1
  else
    echo "   OK: injection-like parameter returned no rows"
  fi
fi

echo "-- 11 generator determinism and strict report JSON handling"
DET=/tmp/cascade-det-$$.cypher
if ! CASCADE_OUT="$DET" PYTHONHASHSEED=1 ${PYTHON:-python3} scripts/generate_data.py >/dev/null 2>&1; then
  echo "FAIL 11: generator errored under PYTHONHASHSEED=1"; fail=1
else
  if cmp -s data/load.cypher "$DET"; then
    echo "   OK: byte-identical under a different hash seed"
  else
    echo "FAIL 11: generator output differs under PYTHONHASHSEED=1 — not reproducible"
    fail=1
  fi
fi
rm -f "$DET"
report_test_dir=$(mktemp -d "${TMPDIR:-/tmp}/cascade-report-json.XXXXXX")
report_test_stub="$report_test_dir/relate"
cat > "$report_test_stub" <<'SH'
#!/usr/bin/env bash
set -euo pipefail
query=$(cat)
if grep -Fq 'AS live_listings' <<< "$query"; then
  printf '{malformed JSON\n'
else
  printf '%s\n' "$query" | "$REAL_RELATE" "$@"
fi
SH
chmod +x "$report_test_stub"
if REAL_RELATE="$RELATE" RELATE="$report_test_stub" \
    bash scripts/report.sh "$STORE" \
    > "$report_test_dir/stdout" 2> "$report_test_dir/stderr"; then
  echo "FAIL 11: report accepted malformed direct-count JSON"
  fail=1
elif ! grep -Fq 'report.sh: invalid direct_counts result: malformed JSON' \
    "$report_test_dir/stderr"; then
  echo "FAIL 11: report did not explain the malformed JSON failure"
  fail=1
elif grep -Fq '**Modeled direct impacts:**' "$report_test_dir/stdout"; then
  echo "FAIL 11: report emitted an impact verdict after malformed JSON"
  fail=1
else
  echo "   OK: malformed JSON fails before an impact verdict is printed"
fi
rm -f "$report_test_stub" "$report_test_dir/stdout" "$report_test_dir/stderr"
rmdir "$report_test_dir"

# Pass M1: every gate above opened the store read-write, and a read-write
# checkpoint re-randomizes the parquet shard ids. Restore the byte-stable
# form so a rebuild equals the committed file (stderr only — stdout of this
# script is captured byte-exactly by golden.sh).
${PYTHON:-python3} scripts/normalize_store.py "$STORE" >&2

if [ "$fail" -ne 0 ]; then
  echo "== verify: FAILED =="
  exit 1
fi
echo "== verify: OK =="
