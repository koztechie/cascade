#!/usr/bin/env bash
# Verify every demo query against the built store.
# Fails (exit 1) if any query errors or does not return the expected rows.
set -euo pipefail

RELATE="${RELATE:-./bin/relate}"
STORE="${1:-${STORE:-store/catalog.rl}}"
STORE_LABEL="${STORE_LABEL:-$STORE}"
PARAMS="${PARAMS:-data/demo_params.json}"
LOAD_SCRIPT="${LOAD_SCRIPT:-data/load.cypher}"
TEST_TMP_DIR=$(mktemp -d "${TMPDIR:-/tmp}/cascade-verify.XXXXXX")
trap 'rm -rf "$TEST_TMP_DIR"' EXIT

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

store_sha256() {
  "${PYTHON:-python3}" -c \
    'from pathlib import Path; import hashlib,sys; print(hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest())' \
    "$1"
}

echo "== verify: $STORE_LABEL (demo sku: $SKU) =="

echo "-- 01 bounded four-hop context (deterministic BFS)"
if query_out 15 "FAIL 01: query errored" "$RELATE" neighbourhood --database "$STORE" --sku "$SKU" --mode table; then
  grep -q 'Listing' <<< "$out" || { echo "FAIL 01: no reachable Listing"; fail=1; }
  grep -q 'Rule'    <<< "$out" || { echo "FAIL 01: no reachable Rule";    fail=1; }
  grep -q 'Page'    <<< "$out" || { echo "FAIL 01: no reachable Page";    fail=1; }
fi

echo "-- 02 marketplace-scoped missing-field matches"
if query_out 15 "FAIL 02: query errored" "$RELATE" query --database "$STORE" --read-only --param "sku=$SKU" --mode table < queries/02_rejected_root_cause.cypher; then
  grep -q 'gtin' <<< "$out" || { echo "FAIL 02: missing_field 'gtin' not found"; fail=1; }
  grep -q 'Google Shopping' <<< "$out" || { echo "FAIL 02: Google Shopping feed route missing"; fail=1; }
  grep -q 'Facebook Shop' <<< "$out" || { echo "FAIL 02: Facebook Shop feed route missing"; fail=1; }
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
  grep -q 'orphan_page'       <<< "$out" || { echo "FAIL 03: no orphan pages";       fail=1; }
  grep -q 'invisible_product' <<< "$out" || { echo "FAIL 03: no invisible products"; fail=1; }
fi

echo "-- 04 merge impact inventory ($FROM -> $TO)"
if query_out 20 "FAIL 04: query errored" "$RELATE" query --database "$STORE" --read-only --param "from=$FROM" --param "to=$TO" --mode table < queries/04_merge_impact_inventory.cypher; then
  grep -q 'rule'         <<< "$out" || { echo "FAIL 04: no rule inventory rows";       fail=1; }
  grep -q 'campaign'     <<< "$out" || { echo "FAIL 04: no campaign inventory rows";   fail=1; }
  grep -q 'feed_mapping' <<< "$out" || { echo "FAIL 04: no mapping inventory rows";    fail=1; }
fi

echo "-- 05 MCP surface (read-only agent access)"
mcp_source_hash_before=$(store_sha256 "$STORE")
if ! mcp_out=$(printf '%s\n' \
    '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05"}}' \
    '{"jsonrpc":"2.0","id":2,"method":"tools/list"}' \
    '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"read_cypher","arguments":{"query":"MATCH (n:Product) RETURN count(n) AS c"}}}' \
    '{"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"read_cypher","arguments":{"query":"CREATE (x:Bad) RETURN x"}}}' \
    '{"jsonrpc":"2.0","id":5,"method":"tools/call","params":{"name":"blast_radius","arguments":{"sku":"PU-1004"}}}' \
    '{"jsonrpc":"2.0","id":6,"method":"tools/call","params":{"name":"rejection_causes","arguments":{}}}' \
    '{"jsonrpc":"2.0","id":7,"method":"tools/call","params":{"name":"remediation","arguments":{}}}' \
    '{"jsonrpc":"2.0","id":8,"method":"tools/call","params":{"name":"blast_radius","arguments":{"sku":"SKU-NOT-FOUND-TEST"}}}' \
    '{"jsonrpc":"2.0","id":9,"method":"tools/call","params":{"name":"blast_radius","arguments":{"sku":"AU-1028"}}}' \
    '{"jsonrpc":"2.0","id":10,"method":"tools/call","params":{"name":"read_cypher","arguments":{"query":"CALL { MATCH (p:Product {sku: \"PU-1004\"}) RETURN p } RETURN p"}}}' \
    '{"jsonrpc":"2.0","id":11,"method":"tools/call","params":{"name":"read_cypher","arguments":{"query":"MATCH (p:Product {sku: \"PU-1004\"}) SET p.cascade_match_probe = true RETURN p"}}}' \
    '{"jsonrpc":"2.0","id":12,"method":"tools/call","params":{"name":"read_cypher","arguments":{"query":"CALL { MATCH (p:Product {sku: \"PU-1004\"}) SET p.cascade_call_probe = true RETURN p } RETURN p"}}}' \
    '{"jsonrpc":"2.0","id":13,"method":"tools/call","params":{"name":"read_cypher","arguments":{"query":"MATCH (p:Product {sku: \"PU-1004\"}) RETURN p.cascade_match_probe AS match_probe, p.cascade_call_probe AS call_probe"}}}' \
    '{"jsonrpc":"2.0","id":14,"method":"tools/call","params":{"name":"simulate_change","arguments":{"proposal":{"version":1,"sku":"PU-1004","operation":{"type":"discontinue_product"}}}}}' \
    '{"jsonrpc":"2.0","id":15,"method":"tools/call","params":{"name":"simulate_change","arguments":{"proposal":{"version":1,"sku":"AU-1028","operation":{"type":"set_product_field","field":"gtin","value":"4821234567890"}}}}}' \
    | "$RELATE" serve --mcp stdio --database "$STORE"); then
  echo "FAIL 05: MCP server exited non-zero"; fail=1
else
  # The transcript is ~42 KB today. Passing it to python as MCP_OUT=... put it
  # on the execve environment: Linux caps a single environment string at
  # 131072 bytes, so growth would have surfaced as E2BIG, not as a failed
  # assertion. Keep it in a file instead.
  printf '%s\n' "$mcp_out" > "$TEST_TMP_DIR/mcp-transcript.jsonl"
  grep -Fq '"name": "read_cypher"' <<< "$mcp_out" || { echo "FAIL 05: read_cypher missing"; fail=1; }
  grep -Fq '"name": "get_schema"' <<< "$mcp_out" || { echo "FAIL 05: get_schema missing"; fail=1; }
  grep -Fq 'row_count' <<< "$mcp_out" || { echo "FAIL 05: query through MCP failed"; fail=1; }
  grep -Fq '"isError": true' <<< "$mcp_out" || { echo "FAIL 05: write not refused"; fail=1; }
  grep -Fq '"name": "blast_radius"' <<< "$mcp_out" || { echo "FAIL 05: blast_radius missing from catalog"; fail=1; }
  grep -Fq '"name": "rejection_causes"' <<< "$mcp_out" || { echo "FAIL 05: rejection_causes missing from catalog"; fail=1; }
  grep -Fq 'Legacy tool name retained for MCP compatibility' <<< "$mcp_out" || { echo "FAIL 05: rejection_causes compatibility note missing"; fail=1; }
  grep -Fq '"name": "remediation"' <<< "$mcp_out" || { echo "FAIL 05: remediation missing from catalog"; fail=1; }
  grep -Fq '"name": "simulate_change"' <<< "$mcp_out" || { echo "FAIL 05: simulate_change missing from catalog"; fail=1; }
  grep -Fq 'listings' <<< "$mcp_out" || { echo "FAIL 05: blast_radius call failed"; fail=1; }
  grep -Fq 'modeled_matches' <<< "$mcp_out" || { echo "FAIL 05: rejection_causes call failed"; fail=1; }
  grep -Fq 'no marketplace rejection diagnostics' <<< "$mcp_out" || { echo "FAIL 05: rejection tool lacks its diagnostic limitation"; fail=1; }
  if grep -Fq '"causes":' <<< "$mcp_out"; then
    echo "FAIL 05: rejection tool still exposes a misleading causes field"
    fail=1
  fi
  grep -Fq 'modeled_contract_violations_cleared' <<< "$mcp_out" || { echo "FAIL 05: remediation count missing"; fail=1; }
  if ! MCP_TRANSCRIPT="$TEST_TMP_DIR/mcp-transcript.jsonl" ${PYTHON:-python3} - <<'PY'
import json
import os

with open(os.environ["MCP_TRANSCRIPT"], encoding="utf-8") as stream:
    messages = [json.loads(line) for line in stream if line.strip()]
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
  if ! MCP_TRANSCRIPT="$TEST_TMP_DIR/mcp-transcript.jsonl" ${PYTHON:-python3} - <<'PY'
import json
import os
from collections import Counter

with open(os.environ["MCP_TRANSCRIPT"], encoding="utf-8") as stream:
    messages = [json.loads(line) for line in stream if line.strip()]
response = next(message for message in messages if message.get("id") == 5)
payload = json.loads(response["result"]["content"][0]["text"])
statuses = {"CONFIRMED", "CONDITIONAL", "REVIEW", "CONTEXT", "UNKNOWN"}
assert payload["status"] == "FOUND"
assessment = payload["required_field_assessment"]
assert assessment["assessment_status"] == "CLEAR_WITHIN_MODEL"
assert assessment["category_count"] == 1
assert assessment["categories_with_required_rule"] == 1
assert assessment["required_mappings_checked"] == 1
assert assessment["missing_fields"] == 0
assert "does not prove graph completeness or external safety" in assessment["reason"]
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
    "required_field_assessment": {
        "assessment_status": "NO_DATA",
        "reason": "No Product node matches this SKU in the current graph.",
        "category_count": 0,
        "categories_with_required_rule": 0,
        "required_mappings_checked": 0,
        "incomplete_mappings": 0,
        "missing_fields": 0,
    },
}
risk_response = next(message for message in messages if message.get("id") == 9)
risk_payload = json.loads(risk_response["result"]["content"][0]["text"])
assert risk_payload["status"] == "FOUND"
assert risk_payload["required_field_assessment"]["assessment_status"] == "MODELED_RISK"
assert risk_payload["required_field_assessment"]["missing_fields"] == 1

messages_by_id = {message.get("id"): message for message in messages}
listed_tools = messages_by_id[2]["result"]["tools"]
simulate_schema = next(
    tool["inputSchema"] for tool in listed_tools
    if tool["name"] == "simulate_change")
assert simulate_schema["required"] == ["proposal"]
proposal_schema = simulate_schema["properties"]["proposal"]
assert proposal_schema["required"] == [
    "version", "sku", "operation"]
operation_schemas = proposal_schema["properties"]["operation"]["oneOf"]
field_schema = next(
    schema for schema in operation_schemas
    if schema["properties"]["type"]["enum"] == ["set_product_field"])
assert field_schema["properties"]["field"]["enum"] == ["gtin", "price", "cost"]
assert {
    value_type["type"] for value_type in
    field_schema["properties"]["value"]["oneOf"]
} == {"string", "number"}
call_read = messages_by_id[10]["result"]
assert not call_read.get("isError")
assert json.loads(call_read["content"][0]["text"])["row_count"] == 1
for message_id in (11, 12):
    assert messages_by_id[message_id]["result"]["isError"] is True
unchanged = json.loads(
    messages_by_id[13]["result"]["content"][0]["text"])
assert unchanged["row_count"] == 1
assert unchanged["rows"][0] == {
    "match_probe": None,
    "call_probe": None,
}
simulated_discontinue = json.loads(
    messages_by_id[14]["result"]["content"][0]["text"])
assert simulated_discontinue["rollback"] == {
    "completed": True, "source_unchanged": True
}
assert len(simulated_discontinue["diff"]["added"]) == 2
assert all(finding["invariant_id"] ==
           "discontinued_product_has_live_listing"
           for finding in simulated_discontinue["diff"]["added"])
simulated_field_fix = json.loads(
    messages_by_id[15]["result"]["content"][0]["text"])
assert simulated_field_fix["diff"]["added"] == []
assert simulated_field_fix["diff"]["removed"]
assert all(finding["invariant_id"] == "required_field_missing"
           for finding in simulated_field_fix["diff"]["removed"])
assert simulated_field_fix["rollback"]["source_unchanged"] is True
PY
  then
    echo "FAIL 05: MCP read-only, simulation or impact behavior is incorrect"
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
mcp_source_hash_after=$(store_sha256 "$STORE")
if [ "$mcp_source_hash_before" != "$mcp_source_hash_after" ]; then
  echo "FAIL 05: MCP simulation changed the source store"
  fail=1
fi

assessment_query() {
  local store="$1"
  local sku="$2"
  "$RELATE" query --database "$store" --read-only --param "sku=$sku" \
    --mode json < queries/parts/required_field_assessment.cypher
}
if ! assessment_clear_json=$(assessment_query "$STORE" PU-1004) ||
   ! assessment_risk_json=$(assessment_query "$STORE" AU-1028) ||
   ! assessment_no_data_json=$(assessment_query "$STORE" SKU-NOT-FOUND-TEST); then
  echo "FAIL 05: required-field assessment errored on the main store"
  fail=1
else
  assessment_test_dir="$TEST_TMP_DIR/assessment"
  mkdir -p "$assessment_test_dir"
  assessment_test_store="$assessment_test_dir/fixture.rl"
  if ! "$RELATE" query --database "$assessment_test_store" --write >/dev/null <<'CYPHER'
CREATE (:Product {sku: 'ASSESS-NO-LINK', status: 'active', gtin: 'TEST'});
CREATE (:Category {name: 'Assessment unmapped', level: 'sub'});
MATCH (c:Category {name: 'Assessment unmapped'})
CREATE (:Product {sku: 'ASSESS-NO-RULE', status: 'active', gtin: 'TEST'})
  -[:IN_CATEGORY]->(c);
CREATE (:Category {name: 'Assessment incomplete', level: 'sub'});
MATCH (c:Category {name: 'Assessment incomplete'})
CREATE (:Feed {name: 'Assessment fixture'})
  -[:HAS_MAPPING]->(:Mapping {required: true})-[:APPLIES_TO]->(c);
MATCH (c:Category {name: 'Assessment incomplete'})
CREATE (:Product {sku: 'ASSESS-INCOMPLETE', status: 'active', gtin: 'TEST'})
  -[:IN_CATEGORY]->(c);
CREATE (:Category {name: 'Assessment mapped', level: 'sub'});
MATCH (c:Category {name: 'Assessment mapped'})
CREATE (:Feed {name: 'Assessment mapped fixture'})
  -[:HAS_MAPPING]->(:Mapping {target_field: 'gtin', required: true})
  -[:APPLIES_TO]->(c);
MATCH (c:Category {name: 'Assessment mapped'})
CREATE (:Product {sku: 'ASSESS-OUT-OF-SCOPE', status: 'discontinued', gtin: 'TEST'})
  -[:IN_CATEGORY]->(c);
CREATE (:Category {name: 'Assessment second unmapped', level: 'sub'});
MATCH (mapped:Category {name: 'Assessment mapped'}),
      (unmapped:Category {name: 'Assessment second unmapped'})
CREATE (p:Product {sku: 'ASSESS-MIXED-COVERAGE', status: 'active', gtin: 'TEST'})
  -[:IN_CATEGORY]->(mapped),
  (p)-[:IN_CATEGORY]->(unmapped);
CREATE (:Category {name: 'Assessment unknown required flag', level: 'sub'});
MATCH (c:Category {name: 'Assessment unknown required flag'})
CREATE (:Feed {name: 'Assessment unknown fixture'})
  -[:HAS_MAPPING]->(:Mapping {target_field: 'gtin'})-[:APPLIES_TO]->(c);
MATCH (c:Category {name: 'Assessment unknown required flag'})
CREATE (:Product {sku: 'ASSESS-UNKNOWN-REQUIRED', status: 'active', gtin: 'TEST'})
  -[:IN_CATEGORY]->(c);
CYPHER
  then
    echo "FAIL 05: could not build the isolated assessment fixture"
    fail=1
  else
    if ! assessment_missing_link_json=$(assessment_query "$assessment_test_store" ASSESS-NO-LINK) ||
       ! assessment_no_rule_json=$(assessment_query "$assessment_test_store" ASSESS-NO-RULE) ||
       ! assessment_incomplete_json=$(assessment_query "$assessment_test_store" ASSESS-INCOMPLETE) ||
       ! assessment_out_of_scope_json=$(assessment_query "$assessment_test_store" ASSESS-OUT-OF-SCOPE) ||
       ! assessment_mixed_coverage_json=$(assessment_query "$assessment_test_store" ASSESS-MIXED-COVERAGE) ||
       ! assessment_unknown_required_json=$(assessment_query "$assessment_test_store" ASSESS-UNKNOWN-REQUIRED); then
      echo "FAIL 05: assessment query errored on isolated edge cases"
      fail=1
    elif ! ASSESSMENT_CLEAR_JSON="$assessment_clear_json" \
        ASSESSMENT_RISK_JSON="$assessment_risk_json" \
        ASSESSMENT_NO_DATA_JSON="$assessment_no_data_json" \
        ASSESSMENT_MISSING_LINK_JSON="$assessment_missing_link_json" \
        ASSESSMENT_NO_RULE_JSON="$assessment_no_rule_json" \
        ASSESSMENT_INCOMPLETE_JSON="$assessment_incomplete_json" \
        ASSESSMENT_OUT_OF_SCOPE_JSON="$assessment_out_of_scope_json" \
        ASSESSMENT_MIXED_COVERAGE_JSON="$assessment_mixed_coverage_json" \
        ASSESSMENT_UNKNOWN_REQUIRED_JSON="$assessment_unknown_required_json" \
        ${PYTHON:-python3} - <<'PY'
import json
import os


def assessment(name):
    rows = json.loads(os.environ[name])
    assert len(rows) == 1
    return rows[0]


clear = assessment("ASSESSMENT_CLEAR_JSON")
assert clear["assessment_status"] == "CLEAR_WITHIN_MODEL"
assert clear["category_count"] == 1
assert clear["categories_with_required_rule"] == 1
assert clear["required_mappings_checked"] == 1
assert clear["missing_fields"] == 0
assert "does not prove graph completeness or external safety" in clear["reason"]

risk = assessment("ASSESSMENT_RISK_JSON")
assert risk["assessment_status"] == "MODELED_RISK"
assert risk["categories_with_required_rule"] == risk["category_count"]
assert risk["required_mappings_checked"] == 1
assert risk["missing_fields"] == 1

no_data = assessment("ASSESSMENT_NO_DATA_JSON")
assert no_data["assessment_status"] == "NO_DATA"

missing_link = assessment("ASSESSMENT_MISSING_LINK_JSON")
assert missing_link["assessment_status"] == "MISSING_LINK"
assert missing_link["category_count"] == 0

no_rule = assessment("ASSESSMENT_NO_RULE_JSON")
assert no_rule["assessment_status"] == "NOT_ASSESSED"
assert no_rule["category_count"] == 1
assert no_rule["required_mappings_checked"] == 0
assert "no required-field mapping path" in no_rule["reason"]

incomplete = assessment("ASSESSMENT_INCOMPLETE_JSON")
assert incomplete["assessment_status"] == "NOT_ASSESSED"
assert incomplete["incomplete_mappings"] == 1

out_of_scope = assessment("ASSESSMENT_OUT_OF_SCOPE_JSON")
assert out_of_scope["assessment_status"] == "NOT_ASSESSED"

mixed_coverage = assessment("ASSESSMENT_MIXED_COVERAGE_JSON")
assert mixed_coverage["assessment_status"] == "NOT_ASSESSED"
assert mixed_coverage["category_count"] == 2
assert mixed_coverage["categories_with_required_rule"] == 1

unknown_required = assessment("ASSESSMENT_UNKNOWN_REQUIRED_JSON")
assert unknown_required["assessment_status"] == "NOT_ASSESSED"
assert unknown_required["incomplete_mappings"] == 1
PY
    then
      echo "FAIL 05: required-field assessment conflates absent data, links or risk"
      fail=1
    else
      echo "   OK: absent data, missing links, unassessed scope, modeled risk and scoped clear are distinct"
    fi
  fi
fi

echo "-- 06 modeled next-sync missing-field risk (active/pending scope)"
if query_out 12 "FAIL 06: query errored" "$RELATE" query --database "$STORE" --read-only --mode table < queries/05_rejection_risk.cypher; then
  grep -q 'gtin'   <<< "$out" || { echo "FAIL 06: no gtin-risk rows"; fail=1; }
  grep -q 'active' <<< "$out" || { echo "FAIL 06: no active products at risk"; fail=1; }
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
  grep -q '1667' <<< "$out" || { echo "FAIL 07: node baseline drift (expected 1667)"; fail=1; }
fi
if query_out - "FAIL 07: relationship count query errored" "$RELATE" query --database "$STORE" --read-only --mode table <<< 'MATCH ()-[r]->() RETURN count(r) AS total_rels'; then
  grep -q '3735' <<< "$out" || { echo "FAIL 07: relationship baseline drift (expected 3735)"; fail=1; }
fi
if query_out - "FAIL 07: product count query errored" "$RELATE" query --database "$STORE" --read-only --mode table <<< 'MATCH (p:Product) RETURN count(p) AS products'; then
  grep -q '600' <<< "$out" || { echo "FAIL 07: product baseline drift (expected 600)"; fail=1; }
fi
if query_out - "FAIL 07: control count query errored" "$RELATE" query --database "$STORE" --read-only --mode table <<< 'MATCH (p:Product) WHERE p.gtin IS NOT NULL RETURN count(p) AS control_products'; then
  grep -q '553' <<< "$out" || { echo "FAIL 07: negative-control drift (expected 553)"; fail=1; }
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
  grep -q 'gtin' <<< "$out" || { echo "FAIL 09: gtin remediation row missing"; fail=1; }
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

echo "-- 10 parameter safety and CLI result semantics"
if query_out 3 "FAIL 10: query errored" "$RELATE" query --database "$STORE" --read-only --param "sku=PU-1004'OR'1'='1" --mode table < queries/01_neighbourhood.cypher; then
  if grep -q 'Listing' <<< "$out"; then
    echo "FAIL 10: injection-like parameter returned data — parameterization broken"
    fail=1
  else
    echo "   OK: injection-like parameter returned no rows"
  fi
fi
# A trailing statement that matches nothing must be the reported result. The
# renderer used to keep the last NON-empty statement, so this script printed the
# first query's rows as its answer — a silently wrong result.
multi=$(printf '%s\n%s\n' \
  'MATCH (n:Product) RETURN count(n) AS products;' \
  "MATCH (n:Product) WHERE n.sku='NO-SUCH-SKU' RETURN n.sku AS x;" \
  | "$RELATE" query --database "$STORE" --read-only --mode json) || multi="<error>"
if [ "$multi" = "[]" ]; then
  echo "   OK: a trailing empty statement is reported, not the earlier rows"
else
  echo "FAIL 10: two-statement query returned '$multi', expected []"
  fail=1
fi
# --mode csv must quote: an unquoted comma in a value shifted every column.
csv_out=$(printf '%s\n' "RETURN 'a,b' AS first, 'c' AS second" \
  | "$RELATE" query --database "$STORE" --read-only --mode csv) || csv_out="<error>"
if grep -q '^"a,b",c$' <<< "$csv_out"; then
  echo "   OK: csv output quotes values containing a comma"
else
  echo "FAIL 10: csv output did not quote a comma-bearing value: $csv_out"
  fail=1
fi
# `relate query` must default to read-only: without that default the usage
# line printed in queries/*.cypher dirtied the committed store on a plain run.
"$RELATE" query --database "$STORE" --mode json \
  <<<'MATCH (n) RETURN count(n) AS n' >/dev/null || fail=1
if ${PYTHON:-python3} scripts/normalize_store.py --check "$STORE" >/dev/null 2>&1; then
  echo "   OK: a plain relate query leaves the store byte-normalized"
else
  echo "FAIL 10: relate query without --read-only rewrote the store (default is not read-only)"
  fail=1
fi

echo "-- 11 generator determinism and strict report JSON handling"
DET="$TEST_TMP_DIR/generated.cypher"
DET_PARAMS="$TEST_TMP_DIR/generated-params.json"
if ! CASCADE_OUT="$DET" CASCADE_PARAMS_OUT="$DET_PARAMS" \
    PYTHONHASHSEED=1 ${PYTHON:-python3} scripts/generate_data.py >/dev/null 2>&1; then
  echo "FAIL 11: generator errored under PYTHONHASHSEED=1"; fail=1
else
  if cmp -s "$LOAD_SCRIPT" "$DET"; then
    echo "   OK: byte-identical under a different hash seed"
  else
    echo "FAIL 11: generator output differs under PYTHONHASHSEED=1 — not reproducible"
    fail=1
  fi
  if cmp -s "$PARAMS" "$DET_PARAMS"; then
    echo "   OK: demo SKU and generator fingerprint are deterministic"
  else
    echo "FAIL 11: demo metadata differs under PYTHONHASHSEED=1"
    fail=1
  fi
fi
report_test_dir="$TEST_TMP_DIR/report-json"
mkdir -p "$report_test_dir"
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

echo "-- 12 isolated change simulation and recovery"
if ! (
    PYTHONPATH="$PWD/scripts" .venv/bin/python tests/test_simulation.py "$STORE" &&
    PYTHONPATH="$PWD/scripts" .venv/bin/python tests/test_import_csv.py &&
    PYTHONPATH="$PWD/scripts" .venv/bin/python tests/test_graph_walk.py &&
    PYTHONPATH="$PWD/scripts" .venv/bin/python tests/test_viewer_safety.py &&
    PYTHONPATH="$PWD/scripts" .venv/bin/python tests/test_mcp_protocol.py "$STORE" &&
    PYTHONPATH="$PWD/scripts" .venv/bin/python tests/test_error_paths.py
); then
  echo "FAIL 12: simulation, import, bounded traversal, MCP or local UI test failed"
  fail=1
else
  echo "   OK: CLI, MCP, BFS bounds, loopback UI, CSV import, canonical findings, rollback and recovery"
fi

if [ "$fail" -ne 0 ]; then
  echo "== verify: FAILED =="
  exit 1
fi
echo "== verify: OK =="
