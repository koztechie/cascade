#!/usr/bin/env bash
# Meta-verify (P0.4): reconcile headline claims in README / CHECKLIST / SKILL
# against the codebase, so claim drift (the `3731 -> 3730` class) fails a gate
# instead of waiting for a reader to notice.
#
# Ground truth is taken from the CODE and the LIVE server, never from docs:
#   - query count      : ls queries/*.cypher
#   - gate count       : numbered sections in scripts/verify.sh
#   - tool count/names : tools/list over the real MCP server
#   - baseline numbers : the constants verify.sh itself asserts
set -euo pipefail

RELATE="${RELATE:-./bin/relate}"
STORE="${1:-store/catalog.rl}"
fail=0

# One temp workspace, created before any check can reach for it. Several
# checks below (artifact parity, provenance, benchmark re-run) need somewhere
# to build, and defining this later made `set -u` kill the script at first use.
regen=$(mktemp -d "${TMPDIR:-/tmp}/cascade-regen.XXXXXX")
trap 'rm -rf "$regen"' EXIT

need_in() { # file, fixed-string, claim
  if ! grep -qF "$2" "$1" 2>/dev/null; then
    echo "CLAIM FAIL: '$1' does not contain \"$2\"  ($3)"
    fail=1
  fi
}
need_not_in() { # file, fixed-string, obsolete claim
  if grep -qF "$2" "$1" 2>/dev/null; then
    echo "CLAIM FAIL: '$1' still contains \"$2\"  ($3)"
    fail=1
  fi
}
need_in_any() { # file, fixed-string-A, fixed-string-B, claim
  if ! grep -qF "$2" "$1" 2>/dev/null && ! grep -qF "$3" "$1" 2>/dev/null; then
    echo "CLAIM FAIL: '$1' contains neither \"$2\" nor \"$3\"  ($4)"
    fail=1
  fi
}

# --- ground truth ----------------------------------------------------------
NQ=$(ls queries/*.cypher | wc -l | tr -d ' ')
NGATE=$(grep -c 'echo "-- [0-9]' scripts/verify.sh || true)

# One handshake gives both the tool count and the identity the server actually
# advertises. Taking only `tail -1` dropped serverInfo entirely, so a stale or
# invented `version` field could ship unnoticed.
MCP_INFO=$(printf '%s\n' \
  '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05"}}' \
  '{"jsonrpc":"2.0","id":2,"method":"tools/list"}' \
  | "$RELATE" serve --mcp stdio --database "$STORE" --read-only 2>/dev/null \
  | ${PYTHON:-python3} -c '
import json, sys
replies = {}
for line in sys.stdin:
    line = line.strip()
    if line:
        message = json.loads(line)
        replies[message.get("id")] = message
tools = replies[2]["result"]["tools"]
print(len(tools))
print(replies[1]["result"]["serverInfo"]["version"])
print(",".join(sorted(t["name"] for t in tools)))
') || MCP_INFO=""
NTOOLS=$(printf '%s\n' "$MCP_INFO" | sed -n '1p')
SERVED_VERSION=$(printf '%s\n' "$MCP_INFO" | sed -n '2p')
ADVERTISED=$(printf '%s\n' "$MCP_INFO" | sed -n '3p')

echo "ground truth: queries=$NQ gates=$NGATE tools=$NTOOLS version=${SERVED_VERSION:-<unavailable>}"

# --- live-store ground truth -------------------------------------------------
# README:146 says check-claims reconciles "1,667 · 3,735 · 600 products · 553
# against the live server". Until this block existed it only grepped those
# strings out of README and verify.sh, so a store rebuilt with different counts
# would still pass while the published numbers were wrong. Read the values from
# $STORE, then require README to carry exactly the value that was read.
live_count() { # <cypher> -> first value of first row
  printf '%s\n' "$1" | "$RELATE" query --database "$STORE" --read-only --mode json 2>/dev/null \
    | ${PYTHON:-python3} -c 'import json,sys; d=json.load(sys.stdin); print(next(iter(d[0].values())))'
}
live_fail=0
NNODES=$(live_count 'MATCH (n) RETURN count(n) AS v')   || live_fail=1
NRELS=$(live_count 'MATCH ()-[r]->() RETURN count(r) AS v') || live_fail=1
NPROD=$(live_count 'MATCH (p:Product) RETURN count(p) AS v') || live_fail=1
NGTIN=$(live_count 'MATCH (p:Product) WHERE p.gtin IS NOT NULL RETURN count(p) AS v') || live_fail=1
if [ "$live_fail" -ne 0 ]; then
  echo "CLAIM FAIL: could not read the committed store at $STORE"
  fail=1
else
  echo "live store: nodes=$NNODES rels=$NRELS products=$NPROD products_with_gtin=$NGTIN"
  for pair in "$NNODES:1667" "$NRELS:3735" "$NPROD:600" "$NGTIN:553"; do
    got=${pair%%:*} want=${pair##*:}
    [ "$got" = "$want" ] || { echo "CLAIM FAIL: store reports $got, the published baseline is $want"; fail=1; }
  done
  # README quotes these with thousands separators.
  fmt() { ${PYTHON:-python3} -c "import sys;print(f'{int(sys.argv[1]):,}')" "$1"; }
  need_in README.md "$(fmt "$NNODES")" "node baseline in README matches the live store"
  need_in README.md "$(fmt "$NRELS")"  "relationship baseline in README matches the live store"
  # Legacy query 01's row count has been published (wrongly, as 476) before;
  # measure it from the file rather than trusting a typed number.
  DEMO_SKU=$(${PYTHON:-python3} -c "import json;print(json.load(open('data/demo_params.json'))['sku'])")
  NQ01=$("$RELATE" query --database "$STORE" --param "sku=$DEMO_SKU" --mode json \
    < queries/01_neighbourhood.cypher 2>/dev/null \
    | ${PYTHON:-python3} -c 'import json,sys; print(len(json.load(sys.stdin)))') || NQ01=""
  if [ -z "$NQ01" ]; then
    echo "CLAIM FAIL: could not count legacy query 01 rows against $STORE"
    fail=1
  else
    echo "live query 01 rows: $NQ01"
    [ "$NQ01" = "478" ] || { echo "CLAIM FAIL: legacy query 01 returns $NQ01 rows, published baseline is 478"; fail=1; }
    need_in README.md "| Legacy direct-Cypher query 01 neighbourhood | $NQ01 |" \
      "README query-01 row count matches the live store"
  fi
fi

# The README table publishes four row counts and says this script re-reads them.
# It only ever read 478; 8 / 151 / 15 were asserted indirectly by verify's
# result-set equality. Read all four from the live store so the claim is true.
row_count() { # <query-file> [extra relate flags...]
  local file="$1"; shift
  "$RELATE" query --database "$STORE" --read-only --mode json "$@" < "$file" \
    2>/dev/null | ${PYTHON:-python3} -c \
    'import json,sys; print(len(json.load(sys.stdin)))' || true
}
FROM_C=$( ${PYTHON:-python3} -c "import json;print(json.load(open('data/demo_params.json'))['merge_from'])" )
TO_C=$( ${PYTHON:-python3} -c "import json;print(json.load(open('data/demo_params.json'))['merge_into'])" )
N02=$(row_count queries/02_rejected_root_cause.cypher --param "sku=$DEMO_SKU")
N03=$(row_count queries/03_orphans.cypher)
N04=$(row_count queries/04_merge_impact_inventory.cypher --param "from=$FROM_C" --param "to=$TO_C")
echo "live query rows: 01=$NQ01 02=$N02 03=$N03 04=$N04"
# tools/list proves a tool is ADVERTISED; the pin above proves its text is on
# the page. Neither proves it still returns data: a mutation that gutted
# `rejection_causes` (rows = []) kept the pinned string and passed every gate.
# So the tool is actually called, through MCP, and its answer compared with the
# live query it wraps.
MCP_TOOL_ROWS=$(printf '%s\n' \
  '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05"}}' \
  '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"rejection_causes","arguments":{}}}' \
  | "$RELATE" serve --mcp stdio --database "$STORE" --read-only 2>/dev/null \
  | ${PYTHON:-python3} -c '
import json, sys
for line in sys.stdin:
    line = line.strip()
    if not line:
        continue
    message = json.loads(line)
    if message.get("id") == 2:
        payload = json.loads(message["result"]["content"][0]["text"])
        print(len(payload["modeled_matches"]))
        break
')
if [ "$MCP_TOOL_ROWS" = "$N02" ]; then
  echo "mcp tools/call agrees with live query 02: $MCP_TOOL_ROWS rows"
else
  echo "CLAIM FAIL: rejection_causes returned '$MCP_TOOL_ROWS' but live query 02 returns '$N02'"
  fail=1
fi
for pair in "$N02:8" "$N03:151" "$N04:15"; do
  got=${pair%%:*} want=${pair##*:}
  [ -n "$got" ] || { echo "CLAIM FAIL: could not count rows for a query"; fail=1; continue; }
  [ "$got" = "$want" ] || { echo "CLAIM FAIL: query returned $got rows, the published baseline is $want"; fail=1; }
done
need_in README.md "| 02 marketplace-scoped contract matches | $N02 |" \
  "README query-02 row count matches the live store"
need_in README.md "| 03 invisible inventory | $N03 |" \
  "README query-03 row count matches the live store"
need_in README.md "| 04 merge impact inventory | $N04 |" \
  "README query-04 row count matches the live store"

# Two further README figures were published with nothing re-reading them: a
# mutation turning "47 products lack gtin" into 470 and "59 product × feed
# matches" into 590 passed all four gates (found by the mutation registry).
# Both are recomputed from the live store instead of being trusted.
N05=$(row_count queries/05_rejection_risk.cypher)
if [ -z "$N05" ]; then
  echo "CLAIM FAIL: could not count rows for query 05"
  fail=1
else
  need_in README.md "$N05 product × feed matches" \
    "README modeled product/feed match count matches live query 05"
fi
need_in README.md "$((NPROD - NGTIN)) products lack \`gtin\`" \
  "README missing-gtin product count matches the live store"

# README's node table publishes a six-way label breakdown and calls this script
# the thing that reconciles it. It never did: only the four totals were read.
# Read every component so a single drifted digit fails.
label_count() { live_count "MATCH (n:$1) RETURN count(n) AS v"; }
NL_PRODUCT=$(label_count Product);  NL_LISTING=$(label_count Listing)
NL_PAGE=$(label_count Page);        NL_MAPPING=$(label_count Mapping)
NL_RULE=$(label_count Rule);        NL_CAMPAIGN=$(label_count Campaign)
NL_SEGMENT=$(label_count Segment);  NL_CATEGORY=$(label_count Category)
NL_BRAND=$(label_count Brand);      NL_SUPPLIER=$(label_count Supplier)
NL_MARKET=$(label_count Marketplace); NL_FEED=$(label_count Feed)
COMMERCIAL=$((NL_RULE + NL_CAMPAIGN + NL_SEGMENT))
CATALOG=$((NL_CATEGORY + NL_BRAND + NL_SUPPLIER + NL_MARKET + NL_FEED))
echo "live labels: product=$NL_PRODUCT listing=$NL_LISTING page=$NL_PAGE mapping=$NL_MAPPING commercial=$COMMERCIAL catalog=$CATALOG"
for pair in "$NL_PRODUCT:600" "$NL_LISTING:769" "$NL_PAGE:175" "$NL_MAPPING:34" \
            "$COMMERCIAL:38" "$CATALOG:51"; do
  got=${pair%%:*} want=${pair##*:}
  [ "$got" = "$want" ] || { echo "CLAIM FAIL: store label grouping is $got, the published baseline is $want"; fail=1; }
done
README_TABLE_LINE=$(grep -F '— 600 products, 769 listings, 175 pages, 34 feed mappings, 38 rules/campaigns/segments, 51 catalog entities' README.md || true)
if [ -z "$README_TABLE_LINE" ]; then
  echo "CLAIM FAIL: README's node breakdown does not match the live label counts"
  fail=1
fi

# viewer.html is generated from templates/ + the committed store, and is the
# first artifact a judge opens. Every gate only ever checked the *template*,
# so a stale artifact shipped silently: mutating the template changed nothing
# while viewer.html kept serving the old graph.
# Compare against a FRESH BUILD, not against git. The previous version ran
# `git diff -- quiet viewer.html`, which reports every legitimate edit as
# "stale" until it is committed, and then restored the file with `git checkout`
# — discarding the change it had just detected. Both were false positives; a
# staleness check must ask whether the artifact matches its inputs, not whether
# it matches an index.
viewer_fresh="$regen/viewer-fresh.html"
if CASCADE_VIEWER_OUT="$viewer_fresh" \
   "${PYTHON:-python3}" scripts/build_viewer.py >/dev/null 2>&1; then
  if cmp -s "$viewer_fresh" viewer.html; then
    echo "artifact parity: viewer.html equals a fresh build from templates/ + store"
  else
    echo "CLAIM FAIL: viewer.html differs from a fresh build — run 'make viewer'"
    fail=1
  fi
else
  echo "CLAIM FAIL: scripts/build_viewer.py could not run"
  fail=1
fi

# --- structural claims -----------------------------------------------------
[ "$NQ" = "7" ]   || { echo "CLAIM FAIL: expected7 queries, found $NQ"; fail=1; }
[ "$NGATE" = "12" ] || { echo "CLAIM FAIL: expected 12 verify gates, found $NGATE"; fail=1; }
[ "$NTOOLS" = "6" ] || { echo "CLAIM FAIL: expected 6 MCP tools, found $NTOOLS"; fail=1; }

# `need_in README.md "1,667"` proves the string exists SOMEWHERE, so changing
# one of its four occurrences passed every gate. Any thousands-separated number
# in the README must be a figure that has been reviewed: an unrecognised one is
# a claim nobody decided to publish.
for figure in $(grep -oE '[0-9]{1,3}(,[0-9]{3})+' README.md | sort -u); do
  case " 1,667 3,735 2,000 6,000 10,000 100,000 " in
    *" $figure "*) ;;
    *) echo "CLAIM FAIL: README quotes $figure, which is not a reviewed figure"; fail=1 ;;
  esac
done

# A gate can be green because it compares, or because it stopped comparing.
# Inserting `expected = actual` above gate-02 — leaving the pinned line
# byte-identical — passed every gate, because the pin checks presence, not
# meaning. Ban the tautology itself.
need_not_in scripts/verify.sh "expected = actual" \
  "an assertion that assigns instead of comparing"
need_not_in scripts/verify.sh "assert True" \
  "a vacuous assertion"

# The MCP `version` must be relate_lib.__version__ (the single source of truth),
# not a descriptive string wearing a version field's clothes.
SOURCE_VERSION=$(${PYTHON:-python3} -c "import sys; sys.path.insert(0,'scripts'); from relate_lib import __version__; print(__version__)")
if [ -z "$SERVED_VERSION" ]; then
  echo "CLAIM FAIL: could not read serverInfo.version from the MCP server"
  fail=1
elif [ "$SERVED_VERSION" != "$SOURCE_VERSION" ]; then
  echo "CLAIM FAIL: MCP advertises version '$SERVED_VERSION' but relate_lib.__version__ is '$SOURCE_VERSION'"
  fail=1
else
  echo "serverInfo.version matches relate_lib.__version__: $SOURCE_VERSION"
fi

# `tools/list` iterates a hand-written `tool_names` list, not the TOOLS dict:
# a tool registered in `tools.py` but missing from that list was unreachable
# while still counting as "6 tools". The count alone cannot see the difference.
REGISTRY=$(cd scripts && ${PYTHON:-python3} -c '
from relate_lib.tools import TOOLS
print(",".join(sorted(TOOLS)))')
if [ -z "$ADVERTISED" ]; then
  echo "CLAIM FAIL: could not read the advertised tool names"
  fail=1
elif [ "$ADVERTISED" != "$REGISTRY" ]; then
  echo "CLAIM FAIL: tools/list advertises [$ADVERTISED] but tools.py registers [$REGISTRY]"
  fail=1
else
  echo "tools/list matches the TOOLS registry: $ADVERTISED"
fi
# …and the documented version must match too, otherwise bumping the source
# alone would pass this gate: two parties moving together is invisible to a
# two-way comparison. Three-way (docs == source == advertised) closes that.
need_in docs/versions.md "| Cascade | **$SOURCE_VERSION**" \
  "docs/versions.md records the same Cascade version the code reports"

need_in README.md "seven numbered query files" "numbered query-file count in README"
need_in README.md "twelve gates"           "gate count in README"
need_in README.md "six MCP tools"          "tool count in README"
need_in CHECKLIST.md "12 gates"            "gate count in CHECKLIST"
need_in CHECKLIST.md "six Cypher views plus bounded BFS context" \
  "current context and query layers in CHECKLIST"
need_in .agents/skills/cascade/SKILL.md "twelve gates" "gate count in SKILL"

# --- every public tool must be named in the docs AND asserted by verify ----
for t in read_cypher get_schema blast_radius rejection_causes remediation simulate_change; do
  need_in README.md "$t" "tool '$t' listed in README"
  need_in .agents/skills/cascade/SKILL.md "$t" "tool '$t' listed in SKILL"
  need_in scripts/verify.sh "\"name\": \"$t\"" "tool '$t' asserted in verify.sh"
done
need_in scripts/relate_lib/tools.py '"status": "NOT_FOUND"' \
  "blast_radius returns a distinct missing-SKU status"
need_in scripts/verify.sh "SKU-NOT-FOUND-TEST" \
  "verify exercises the missing-SKU response"
need_in README.md "NOT_FOUND" \
  "README documents the missing-SKU status"
need_in .agents/skills/cascade/SKILL.md "NOT_FOUND" \
  "Cascade skill documents the missing-SKU status"
for status in unknown future active expired; do
  need_in queries/06_active_vs_expired.cypher "'$status'" \
    "promo query defines the '$status' temporal status"
  need_in scripts/verify.sh "\"$status\"" \
    "verify asserts the '$status' temporal status"
done

# --- baseline constants: verify's expectations must be what the docs claim --
for c in 1667 3735 600 553; do
  need_in scripts/verify.sh "$c" "baseline $c asserted by verify"
done
need_in README.md "1,667"      "node baseline in README"
need_in README.md "3,735"      "relationship baseline in README"
need_in README.md "600 products" "product baseline in README"
need_in README.md "553"        "negative-control baseline in README"
need_in scripts/generate_data.py "PUBLISHES_TO" \
  "the synthetic graph links each feed to its marketplace"
need_in docs/architecture.md "schema.py" \
  "architecture records the shared integrity-constraint implementation"
need_in queries/02_rejected_root_cause.cypher "PUBLISHES_TO" \
  "contract-match query follows the feed-to-marketplace edge"
# The old form of this check grepped for the substring "actual == expected",
# which still matched after an injection changed the assertion to
# `expected = actual` — it verified the assertion's presence, not its sense.
# Pin the whole comparison and one hardcoded expectation instead: the
# expectation must be data, built separately from the query result.
need_in scripts/verify.sh \
  "assert len(rows) == len(expected) and actual == expected" \
  "verify compares the query result against a separately built expected set"
need_in scripts/verify.sh '("L-0081-0", "BR-1081", "Haircare", "Google Shopping", "Google Merchant Center", "gtin")' \
  "the expected marketplace/feed set is hardcoded data, not derived from actual"
need_in scripts/demo.sh "on their marketplace route" \
  "demo labels these as marketplace-scoped model matches"
need_in scripts/demo.sh "synthetic required-field contract" \
  "demo labels required-field mappings as synthetic"
need_in scripts/report.sh "live GTIN eligibility" \
  "report discloses that live GTIN conditions are not modeled"
need_in scripts/report.sh "under synthetic contracts" \
  "report labels remediation counts as synthetic contract matches"
need_in scripts/report.sh "does not predict or prevent marketplace rejections" \
  "report avoids promising prevented marketplace rejections"
need_in queries/07_remediation.cypher "modeled_contract_violations_cleared" \
  "remediation counts modeled contract violations cleared by a backfill"
need_not_in queries/07_remediation.cypher "feed_risks_cleared" \
  "remediation does not label contract violations as feed-risk reductions"
need_in scripts/relate_lib/tools.py "claim that it will prevent marketplace rejections" \
  "MCP remediation does not promise avoided rejections"
need_in scripts/relate_lib/tools.py '"modeled_matches": rows' \
  "the rejection tool returns model matches rather than causes"
need_in scripts/relate_lib/tools.py "no marketplace " \
  "the rejection tool discloses its missing marketplace diagnostics"
need_in README.md "does not establish why any listing was rejected" \
  "README distinguishes modeled matches from marketplace diagnoses"
need_in README.md "not a statement of live marketplace rules" \
  "README labels the GTIN requirement as a synthetic fixture"
need_in README.md "make import-sample" \
  "README points to the separate CSV import sample"
need_in README.md "docs/importing-csv.md" \
  "README links the CSV import guide"
need_in scripts/relate_compat.py "compare-changes" \
  "the CLI exposes two-proposal comparison"
need_in scripts/relate_compat.py "import-csv" \
  "the CLI exposes validated CSV import"
need_in scripts/relate_lib/import_csv.py "unrecognized record_type" \
  "unknown relationship rows fail explicitly"
need_in scripts/relate_lib/import_csv.py "duplicate SKU" \
  "catalog SKU uniqueness is validated"
need_in scripts/relate_lib/simulation.py "no_longer_matched_after_change" \
  "reports distinguish findings no longer matched after a proposal"
need_in tests/test_import_csv.py "test_import_is_idempotent" \
  "verify covers repeat CSV imports"
need_in .gitignore "/store/imported/" \
  "imported user stores are excluded from Git"
need_in docs/limitations.md "no per-product/category GTIN eligibility" \
  "limitations disclose the missing conditional GTIN model"
need_not_in scripts/generate_data.py "Google Merchant Center requires gtin everywhere" \
  "generator does not claim a live universal GTIN requirement"
need_in docs/scenarios.md "marketplace diagnostics" \
  "scenario matrix explains the evidence needed to diagnose a rejection"
need_not_in README.md 'missing `gtin` → rejected' \
  "README no longer presents a missing field as a proven rejection cause"
# The scale card exists only to reproduce the 27 November video frame, so it
# carries that day's 3,730 — pairing a current 3,735 with a historical 476 was
# the confusion. Pin the era, not today's count.
need_in scale.html "3,730</b> relationships" \
  "scale card matches the 27 November frame it reproduces"

# --- current BFS identity counts stay separate from the legacy path query ---
need_in README.md "655 distinct nodes and 806 distinct relationships" \
  "README reports BFS entity and relationship identities"
need_in README.md "those rows are not distinct entity or consequence counts" \
  "legacy query 01 rows are not unique entities or consequences"
need_in docs/limitations.md "not a verified count of unique entities or consequences" \
  "legacy query 01 row-count meaning in limitations"
need_in docs/devpost-description.md "655 distinct nodes and 806" \
  "Devpost draft reports current BFS identities"
need_in docs/devto-article.md "legacy query 01 are not a count of consequences or a verified count of unique entities" \
  "dev.to article distinguishes legacy rows from outcomes"
need_in docs/share-blurb.md "not a consequence count" \
  "share draft distinguishes connected context from consequences"
need_in scale.html "legacy 4-hop path query" \
  "scale card identifies its old query-row snapshot"
need_in thumbnail.html "new findings" \
  "thumbnail foregrounds the modeled result of a proposed change"
need_in thumbnail.html "proposed discontinuation · PU-1004" \
  "thumbnail identifies the demonstrated catalog change"
need_in thumbnail.html "temporary-copy review" \
  "thumbnail states the model-only review boundary"
need_not_in thumbnail.html "476" \
  "new thumbnail no longer uses the legacy query-row count"
# scale.html deliberately still shows the historical 476: it reproduces the 27
# November frame. What it may not do is let that number read as current, so pin
# the visible snapshot marker instead of the number itself.
need_in scale.html "27 Nov snapshot" \
  "the historical scale card labels its own snapshot date"
need_in close.html "12 gates green" \
  "close card states the live gate count"
need_not_in close.html "11 gates" \
  "close card does not restate the retired gate count"
# sql-contrast.html sits in the repo root and still reproduces a claim the
# project retracted; it may only do so marked as illustrative and dated.
need_in sql-contrast.html "Illustrative contrast" \
  "SQL contrast card labels itself illustrative rather than measured"
need_in sql-contrast.html "5b70301" \
  "SQL contrast card records that the README section it cited was removed"
need_in scripts/report.sh "Modeled direct impacts:" \
  "report labels the direct result as modeled"
need_in queries/parts/direct_evidence.cypher "path_relationships" \
  "direct evidence query returns typed relationship endpoints"
need_in queries/parts/direct_evidence.cypher "entity_id_kind" \
  "direct evidence query labels stored and composite identities"
need_in queries/parts/direct_evidence.cypher "'category_context' AS evidence_scope" \
  "attached feed evidence is labeled category context"
need_in scripts/report.sh "queries/parts/direct_evidence.cypher" \
  "report consumes direct evidence query"
need_in scripts/relate_lib/tools.py '"direct_evidence": direct_evidence' \
  "blast_radius returns direct evidence records"
need_in scripts/relate_lib/tools.py '"category_evidence": category_evidence' \
  "blast_radius separates category context evidence"
need_in scripts/relate_lib/tools.py '"modeled_direct_counts": direct[0]' \
  "blast_radius labels factual summary counts without calling them breakage"
need_in queries/parts/direct_counts.cypher 'AS live_listings' \
  "direct counts identify live listings"
need_in queries/parts/direct_counts.cypher 'AS linked_product_pages' \
  "direct counts include linked pages"
need_in scripts/generate_data.py "PAGE_LIFECYCLE_POLICIES" \
  "synthetic product pages have explicit lifecycle policy cases"
need_in queries/parts/direct_counts.cypher "AS pages_to_unpublish" \
  "direct counts separate pages scheduled for unpublishing"
need_in queries/parts/direct_counts.cypher "AS pages_retained" \
  "direct counts separate pages retained by policy"
need_in queries/parts/direct_counts.cypher "AS pages_for_review" \
  "direct counts keep missing or unsupported policies reviewable"
need_in queries/parts/direct_evidence.cypher "unpublish_on_discontinuation" \
  "direct evidence evaluates the page lifecycle policy"
need_in queries/parts/direct_evidence.cypher "retain_after_discontinuation" \
  "direct evidence distinguishes retained pages"
need_in scripts/verify.sh "SU-1008 missing REVIEW" \
  "verify covers a page with no lifecycle policy"
need_in scripts/verify.sh "KR-1000 unpublish_on_discontinuation CONFIRMED" \
  "verify covers an unpublish lifecycle policy"
for f in README.md docs/limitations.md docs/devpost-description.md \
         docs/share-blurb.md docs/scenarios.md \
         scripts/report.sh tests/golden/report.md; do
  need_not_in "$f" "breaks 1 feed contract" \
    "an attached category contract is not modeled as broken"
  need_not_in "$f" "lifecycle policy is not modeled" \
    "page outcome follows its stored lifecycle policy"
done
need_in docs/devto-article.md \
  "stored lifecycle policy retains it after discontinuation" \
  "current dev.to copy reflects the retained product-page outcome"
need_in docs/devto-article.md "UPD #4" \
  "dev.to correction draft follows the published UPD #3"
need_in .agents/skills/cascade/SKILL.md \
  "A path shows stored connectivity; it does not by itself prove downstream impact." \
  "Cascade skill distinguishes connectivity from impacts"
for f in README.md docs/devpost-description.md docs/devto-article.md \
         docs/agent-session.md docs/share-blurb.md scene1.html close.html \
         scale.html thumbnail.html video/build_video.py video/render_assets.py \
         docs/devto-cover.html docs/devpost-submission-form.md CHECKLIST.md \
         docs/competitor-analysis.md .agents/skills/cascade/SKILL.md \
         scripts/relate_lib/tools.py queries/02_rejected_root_cause.cypher; do
  if grep -Eiq '(475|476)[[:space:]]+consequences|every row[^.]*consequence|seventh consequence|counted, not estimated|consequence is proven, not asserted|returns a path through the graph|one Cypher question returns a path|one path as proof|every answer[^.]*path as proof|answer arrives as a path' "$f"; then
    echo "CLAIM FAIL: '$f' presents neighbourhood rows as consequences"
    fail=1
  fi
done
if grep -Eiq 'direct = real breakage|every answer is a path|proof path for every row|Rows carry the proof path' \
    .agents/skills/cascade/SKILL.md scripts/relate_lib/tools.py; then
  echo "CLAIM FAIL: Cascade tool copy overstates paths or direct-impact certainty"
  fail=1
fi

# --- version policy (M4): Makefile pin == docs/versions.md == the venv ------
PIN=$(sed -n 's/^RELATE_DB_VERSION *:= *//p' Makefile | tr -d ' ')
if [ -z "$PIN" ]; then
  echo "CLAIM FAIL: Makefile has no RELATE_DB_VERSION pin (M4 policy)"
  fail=1
else
  need_in Makefile 'relate_db==$(RELATE_DB_VERSION)' "make venv installs the pin"
  need_in docs/versions.md "relate_db==$PIN" "pinned engine version recorded in docs/versions.md"
  if [ -x .venv/bin/pip ]; then
    INSTALLED=$(.venv/bin/pip show relate-db 2>/dev/null | sed -n 's/^Version: *//p' || true)
    if [ -n "$INSTALLED" ] && [ "$INSTALLED" != "$PIN" ]; then
      echo "CLAIM FAIL: .venv has relate-db $INSTALLED but the pin is $PIN (M4 policy)"
      fail=1
    fi
  else
    echo "note: no .venv — pin and docs checked, installed version skipped"
  fi
fi

# --- provenance of the two things README tells a judge to run ---------------
# Neither had a gate: `import-csv --source-url` was never exercised anywhere,
# and no script ever read benchmark/results/latest.json — falsifying it to
# precision=0 passed every gate while README calls that folder the independent
# check.

# 1) CSV import: the recorded provenance must actually round-trip.
if [ -d examples/import ]; then
  import_dir="$regen/import"
  mkdir -p "$import_dir"
  if "$RELATE" import-csv \
       --catalog examples/import/catalog.csv \
       --relationships examples/import/relationships.csv \
       --database "$import_dir/provenance.rl" \
       --source-name "gate" \
       --source-url "https://example.test/catalog.csv" >/dev/null 2>&1; then
    IMPORT_URL=$(printf '%s\n' 'MATCH (b:ImportBatch) RETURN b.source_url AS u' \
      | "$RELATE" query --database "$import_dir/provenance.rl" --read-only --mode json 2>/dev/null \
      | ${PYTHON:-python3} -c 'import json,sys; rows=json.load(sys.stdin); print(rows[0]["u"] if rows else "<none>")')
    if [ "$IMPORT_URL" = "https://example.test/catalog.csv" ]; then
      echo "import provenance: --source-url round-trips into ImportBatch"
    else
      echo "CLAIM FAIL: import-csv did not record --source-url (got '$IMPORT_URL')"
      fail=1
    fi
    # Importing the same files twice must report the second run as a repeat.
    # This is a product claim, and the test that asserts it can be gutted while
    # keeping its own text intact (registry row Y3 — no string pin can see an
    # early `return`), so the behaviour is checked here against real output.
    repeat_out=$("$RELATE" import-csv \
      --catalog examples/import/catalog.csv \
      --relationships examples/import/relationships.csv \
      --database "$import_dir/provenance.rl" \
      --source-name "gate" \
      --source-url "https://example.test/catalog.csv" 2>/dev/null)
    if [ "$(${PYTHON:-python3} -c 'import json,sys
try:
    print(str(json.loads(sys.argv[1]).get("idempotent_repeat")))
except Exception:
    print("<unparsable>")' "$repeat_out")" = "True" ]; then
      echo "import idempotence: re-importing the same files reports idempotent_repeat=True"
    else
      echo "CLAIM FAIL: second import did not report idempotent_repeat=True"
      fail=1
    fi
  else
    echo "CLAIM FAIL: import-csv failed on the committed example files"
    fail=1
  fi
fi

# 2) Benchmark evidence: re-run it and compare everything except timings,
#    which legitimately move between runs.
# The benchmark drives the embedded engine, so it must run on the pinned
# interpreter: under a system python3 without relate_db the Cascade arm fails
# silently (precision=n/a) and the comparison would be meaningless.
BENCH_PYTHON="${PYTHON:-python3}"
if [ -x .venv/bin/python ]; then BENCH_PYTHON=.venv/bin/python; fi
if [ -f benchmark/run.py ] && [ -f benchmark/results/latest.json ]; then
  if "$BENCH_PYTHON" benchmark/run.py --output "$regen/bench.json" \
       >/dev/null 2>&1; then
    if "$BENCH_PYTHON" - "$regen/bench.json" benchmark/results/latest.json <<'PY'
import json
import sys

TIMING = ("cold_start_ms", "task_to_plan_latency_ms")


def stable(node):
    if isinstance(node, dict):
        return {k: stable(v) for k, v in node.items() if k not in TIMING}
    if isinstance(node, list):
        return [stable(v) for v in node]
    return node


fresh = json.load(open(sys.argv[1]))
recorded = json.load(open(sys.argv[2]))
keys = ("status", "scenario_count", "repetitions_per_scenario", "metrics")
for key in keys:
    if stable(fresh.get(key)) != stable(recorded.get(key)):
        print("CLAIM FAIL: benchmark/results/latest.json disagrees with a fresh run on %r" % key)
        print("  fresh    : %s" % json.dumps(stable(fresh.get(key)), sort_keys=True)[:400])
        print("  recorded : %s" % json.dumps(stable(recorded.get(key)), sort_keys=True)[:400])
        sys.exit(1)
print("benchmark evidence: correctness metrics match a fresh run (timings excluded)")
PY
    then :; else fail=1; fi
  else
    echo "CLAIM FAIL: benchmark could not be re-run to check the committed evidence"
    fail=1
  fi
fi

# --- claims that were stated but never verified -----------------------------
# Three mutations escaped before this block existed: each of these is a number
# printed in prose with nothing behind it. A claim nobody re-checks is a claim
# that has already drifted.
if ! ${PYTHON:-python3} - "$STORE" <<'VERIFY_UNDECLARED'
import hashlib
import json
import pathlib
import re
import sys


def sha256_of(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


store = sys.argv[1]
failed = 0
actual_sha = sha256_of(store)
actual_bytes = pathlib.Path(store).stat().st_size

# (H4) CHECKLIST states the store's sha prefix and byte size.
checklist = pathlib.Path("CHECKLIST.md")
if checklist.exists():
    text = checklist.read_text(encoding="utf-8")
    claimed = re.search(r"sha256 `([0-9a-f]{8})", text)
    if not claimed:
        print("CLAIM FAIL: CHECKLIST.md no longer quotes a store sha256")
        failed = 1
    elif claimed.group(1) != actual_sha[:8]:
        print("CLAIM FAIL: CHECKLIST.md claims store sha %s..., actual is %s..."
              % (claimed.group(1), actual_sha[:8]))
        failed = 1
    else:
        print("checklist store sha matches the real store: %s..." % actual_sha[:8])
    size = re.search(r"([0-9,]+) bytes", text)
    if size and size.group(1).replace(",", "") != str(actual_bytes):
        print("CLAIM FAIL: CHECKLIST.md claims %s bytes, the store is %d"
              % (size.group(1), actual_bytes))
        failed = 1

# (B2) SOURCE.md records the SHA-256 of the CC0 input it was derived from.
source_doc = pathlib.Path("examples/import/SOURCE.md")
source_csv = pathlib.Path("examples/import/upstream-products-100.csv")
if source_doc.exists() and source_csv.exists():
    recorded = re.search(r"\b([0-9a-f]{64})\b",
                          source_doc.read_text(encoding="utf-8"))
    real = sha256_of(source_csv)
    if not recorded:
        print("CLAIM FAIL: examples/import/SOURCE.md records no SHA-256")
        failed = 1
    elif recorded.group(1) != real:
        print("CLAIM FAIL: SOURCE.md records %s... but the input hashes to %s..."
              % (recorded.group(1)[:12], real[:12]))
        failed = 1
    else:
        print("import provenance: SOURCE.md input hash matches the committed CSV")

# (A3) the generated Devpost summary must agree with the raw results it
#      summarises; timings are excluded because they move between runs.
summary = pathlib.Path("benchmark/DEVPOST-SUMMARY.md")
raw = pathlib.Path("benchmark/results/latest.json")
if summary.exists() and raw.exists():
    text = summary.read_text(encoding="utf-8")
    data = json.loads(raw.read_text(encoding="utf-8"))
    row = re.search(
        r"\| Cascade / Relate \| ([0-9.]+)% \| ([0-9.]+)% \| (\d+) \| (\d+) \|"
        r" (\d+)/(\d+) \| (\d+)/(\d+) \|",
        text)
    if not row:
        print("CLAIM FAIL: benchmark/DEVPOST-SUMMARY.md has no verifiable Cascade row")
        failed = 1
    else:
        cascade = data["metrics"]["cascade"]
        findings = cascade["finding_metrics"]
        plans = cascade["action_plan_metrics"]
        want = (
            "%.1f" % (findings["precision"] * 100),
            "%.1f" % (findings["recall"] * 100),
            str(findings["false_positives"]),
            str(findings["false_negatives"]),
            str(findings["exact_finding_states"]),
            str(findings["finding_states_compared"]),
            str(plans["exact_plans"]),
            str(plans["plans_compared"]),
        )
        got = row.groups()
        if got != want:
            print("CLAIM FAIL: DEVPOST-SUMMARY reports %s but results/latest.json records %s"
                  % ("/".join(got), "/".join(want)))
            failed = 1
        else:
            print("benchmark summary agrees with the raw results "
                  "(timings excluded): precision/recall/FP/FN, sets, plans")

sys.exit(1 if failed else 0)
VERIFY_UNDECLARED
then
  fail=1
fi

# --- destructive-target guard: the clean recipe may not name a tracked file -
# `make clean` once deleted data/*.cypher and viewer.html, breaking a fresh
# clone: `make demo` / `report` / `check-claims` read data/demo_params.json,
# the README links viewer.html, and CI's clean-tree check went red. `make store`
# is the one deliberate replacement of a tracked file and carries its own
# "refuses to delete a store this repository did not commit" guard above, so it
# is excluded here rather than special-cased with an escape hatch.
if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  clean_recipe=$(awk '
    /^clean:/ { on = 1; next }
    on && /^[^ \t]/ { on = 0 }
    on && /^\t/ { print }
  ' Makefile)
  while IFS= read -r tracked; do
    [ -n "$tracked" ] || continue
    case "$clean_recipe" in
      *"$tracked"*)
        echo "CLAIM FAIL: 'make clean' names tracked file '$tracked' (destructive-target guard)"
        fail=1
        continue
        ;;
    esac
    # A glob names no path literally, yet it still deletes one:
    # `rm -rf data/*.cypher` used to pass this guard and then remove
    # data/load.cypher. Compare each wildcard token as a pattern too.
    # `set -f` is essential: without it the shell expands `data/*.cypher` to
    # `data/load.cypher` during word-splitting, and the token that reaches the
    # wildcard test no longer contains a wildcard.
    set -f
    for token in $clean_recipe; do
      case "$token" in
        *'*'*|*'?'*|*'['*)
          case "$tracked" in
            $token)
              echo "CLAIM FAIL: 'make clean' globs over tracked file '$tracked' (destructive-target guard)"
              fail=1
              set +f
              continue 2
              ;;
          esac
          ;;
      esac
    done
    set +f
  done < <(git ls-files)
fi

# --- committed artifacts must be what this generator and store actually are --
# Two of these drifted once: data/ carried no constraint block and a stale
# generator fingerprint, so the UI reported `generator_matches_current_source:
# false`, `docs/limitations.md` claimed constraints the store did not have, and
# `make store` silently replaced the submitted store with different bytes.
# Gate 11 only ever compared two freshly generated temp files, so it could not
# see any of that. Regenerate here and compare against the committed files.
# The generator is byte-identical under CPython 3.12 (CI) and 3.14 (local),
# so this holds on both runners.
if CASCADE_OUT="$regen/load.cypher" CASCADE_PARAMS_OUT="$regen/demo_params.json" \
   ${PYTHON:-python3} scripts/generate_data.py >/dev/null 2>&1; then
  for name in load.cypher demo_params.json; do
    if cmp -s "$regen/$name" "data/$name"; then
      echo "artifact parity: data/$name matches scripts/generate_data.py"
    else
      echo "CLAIM FAIL: data/$name is stale — run 'make data' (the committed artifact does not match the generator)"
      fail=1
    fi
  done
  if "$RELATE" query --database "$regen/store.rl" --write \
       < "$regen/load.cypher" >/dev/null 2>&1 &&
     ${PYTHON:-python3} scripts/normalize_store.py "$regen/store.rl" >/dev/null 2>&1; then
    rebuilt=$(sha256sum "$regen/store.rl" | cut -d' ' -f1)
    committed=$(sha256sum "$STORE" | cut -d' ' -f1)
    if [ "$rebuilt" = "$committed" ]; then
      echo "artifact parity: store is reproducible from data/load.cypher"
    else
      echo "CLAIM FAIL: $STORE is not what 'make store' produces ($committed != $rebuilt)"
      fail=1
    fi
  else
    echo "CLAIM FAIL: could not rebuild a reference store from data/load.cypher"
    fail=1
  fi
else
  echo "CLAIM FAIL: scripts/generate_data.py could not be run"
  fail=1
fi

# --- summary ---------------------------------------------------------------
if [ "$fail" -ne 0 ]; then
  echo "== check-claims: FAILED =="
  exit 1
fi
echo "== check-claims: OK (docs match the code) =="
