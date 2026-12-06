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

TOOLS_LINE=$(printf '%s\n' \
  '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05"}}' \
  '{"jsonrpc":"2.0","id":2,"method":"tools/list"}' \
  | "$RELATE" serve --mcp stdio --database "$STORE" --read-only 2>/dev/null | tail -1)
NTOOLS=$(printf '%s' "$TOOLS_LINE" | ${PYTHON:-python3} -c 'import json,sys; print(len(json.load(sys.stdin)["result"]["tools"]))')

echo "ground truth: queries=$NQ gates=$NGATE tools=$NTOOLS"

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

# --- structural claims -----------------------------------------------------
[ "$NQ" = "7" ]   || { echo "CLAIM FAIL: expected7 queries, found $NQ"; fail=1; }
[ "$NGATE" = "12" ] || { echo "CLAIM FAIL: expected 12 verify gates, found $NGATE"; fail=1; }
[ "$NTOOLS" = "6" ] || { echo "CLAIM FAIL: expected 6 MCP tools, found $NTOOLS"; fail=1; }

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
need_in scripts/verify.sh "actual == expected" \
  "verify asserts the exact marketplace/feed contract-match result set"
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
need_in scale.html "3,735</b> relationships" \
  "current relationship count in the scale card"

# --- current BFS identity counts stay separate from the legacy path query ---
need_in README.md "1,158 distinct nodes and 2,753 distinct relationships" \
  "README reports BFS entity and relationship identities"
need_in README.md "those rows are not distinct entity or consequence counts" \
  "legacy query 01 rows are not unique entities or consequences"
need_in docs/limitations.md "not a verified count of unique entities or consequences" \
  "legacy query 01 row-count meaning in limitations"
need_in docs/devpost-description.md "1,158 distinct nodes and 2,753" \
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
        ;;
    esac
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
regen=$(mktemp -d "${TMPDIR:-/tmp}/cascade-regen.XXXXXX")
trap 'rm -rf "$regen"' EXIT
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
