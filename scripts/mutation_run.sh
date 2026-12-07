#!/usr/bin/env bash
# Re-run the mutation registry in docs/mutation-testing.md.
#
# For each row: copy the tracked files into a scratch directory, apply exactly
# one defect, VERIFY the defect is present (otherwise the row is SKIPPED and
# counts for nothing), run the single named gate, record CAUGHT or ESCAPED.
# The repository you are reading is never modified; only the scratch directory
# is. `git ls-files` is the source of the copy, so intentionally untracked
# files can never leak into a run.
#
#   bash scripts/mutation_run.sh                 # scratch dir under $TMPDIR
#   WORK=/some/dir bash scripts/mutation_run.sh
#
# ~20 minutes on 2 cores. The last line must read
# TOTAL=23 CAUGHT=22 ESCAPED=1 SKIPPED=0, and CONTROL=PASS.
set -u
ROOT=$(cd "$(dirname "$0")/.." && pwd)
WORK=${WORK:-"${TMPDIR:-/tmp}/cascade-mutations"}
ONLY=${ONLY:-}          # space-separated subset of row IDs; empty = all rows
mkdir -p "$WORK"
caught=0; escaped=0; skipped=0

fresh() {
  local d="$1"
  rm -rf "$d"; mkdir -p "$d"
  ( cd "$ROOT" && git ls-files -z | rsync -a --files-from=- --from0 ./ "$d/" ) \
    || { echo "could not copy tracked files" >&2; return 1; }
  ( cd "$d" && git init -q && git add -A >/dev/null \
      && git -c user.email=m@l -c user.name=m commit -q -m base ) \
    || { echo "could not snapshot scratch clone" >&2; return 1; }
}

# ONLY="A1 H1b" re-runs a subset; every other row is left out of the counts.
selected() {
  [ -z "$ONLY" ] && return 0
  case " $ONLY " in *" $1 "*) return 0 ;; *) return 1 ;; esac
}

# apply ID FILE HOW OLD NEW   — HOW is first | all | last
apply() {
  local id="$1" file="$2" how="$3" old="$4" new="$5"
  HOW="$how" OLD="$old" NEW="$new" TARGET="$file" python3 -c "
import os, pathlib
p = pathlib.Path(os.environ['TARGET'])
s = p.read_text()
old, new, how = os.environ['OLD'], os.environ['NEW'], os.environ['HOW']
assert old in s, 'anchor not found'
if how == 'first':
    out = s.replace(old, new, 1)
elif how == 'all':
    out = s.replace(old, new)
else:
    i = s.rindex(old)
    out = s[:i] + new + s[i + len(old):]
assert out != s, 'no change produced'
p.write_text(out)
"
}

# step ID GATE DESCRIPTION FILE HOW OLD NEW
step() {
  local id="$1" gate="$2" desc="$3" file="$4" how="$5" old="$6" new="$7"
  selected "$id" || return 0
  local d="$WORK/$id"
  fresh "$d" || { printf '%-4s %-13s %-9s %s\n' "$id" "$gate" ERROR "$desc"; skipped=$((skipped+1)); return; }
  if ! apply "$id" "$d/$file" "$how" "$old" "$new" 2>"$WORK/$id.inject"; then
    printf '%-4s %-13s %-9s %s\n' "$id" "$gate" SKIPPED "$desc (injection did not apply)"
    skipped=$((skipped+1)); return
  fi
  if ! grep -qF -- "$new" "$d/$file" 2>/dev/null; then
    printf '%-4s %-13s %-9s %s\n' "$id" "$gate" SKIPPED "$desc (marker not found)"
    skipped=$((skipped+1)); return
  fi
  if ( cd "$d" && make "$gate" >"$WORK/$id.log" 2>&1 ); then
    printf '%-4s %-13s %-9s %s\n' "$id" "$gate" ESCAPED "$desc"; escaped=$((escaped+1))
  else
    printf '%-4s %-13s %-9s %s\n' "$id" "$gate" CAUGHT "$desc"; caught=$((caught+1))
  fi
}

# The committed store is not valid UTF-8, so it cannot go through the editor.
append_store() {
  local id="$1" gate="$2" desc="$3"
  selected "$id" || return 0
  local d="$WORK/$1"
  fresh "$d" || { printf '%-4s %-13s %-9s %s\n' "$id" "$gate" ERROR "$desc"; skipped=$((skipped+1)); return; }
  printf '\n# injected corruption\n' >> "$d/store/catalog.rl"
  if ! tail -c 24 "$d/store/catalog.rl" | grep -q "injected corruption"; then
    printf '%-4s %-13s %-9s %s\n' "$id" "$gate" SKIPPED "$desc"; skipped=$((skipped+1)); return
  fi
  if ( cd "$d" && make "$gate" >"$WORK/$id.log" 2>&1 ); then
    printf '%-4s %-13s %-9s %s\n' "$id" "$gate" ESCAPED "$desc"; escaped=$((escaped+1))
  else
    printf '%-4s %-13s %-9s %s\n' "$id" "$gate" CAUGHT "$desc"; caught=$((caught+1))
  fi
}

printf 'MUTATION RUN  %s  load=%s  nproc=%s  work=%s\n' \
  "$(date '+%F %T')" "$(cut -d' ' -f1 /proc/loadavg)" "$(nproc)" "$WORK"
printf '%-4s %-13s %-9s %s\n' ID GATE RESULT "WHAT WAS BROKEN"
printf '%s\n' "---------------------------------------------------------------------------"

### 1 — fabricated benchmark numbers
step A1 check-claims "committed precision falsified to 0 in results/latest.json" \
  benchmark/results/latest.json first '"precision": 1.0' '"precision": 0.0'
step A2 check-claims "one scenario removed from cases.json, expected.json untouched" \
  benchmark/cases.json first '"cases"' '"casesX"'
step A3 check-claims "DEVPOST-SUMMARY accuracy claim altered (100.0% -> 99.0%)" \
  benchmark/DEVPOST-SUMMARY.md first \
  '| Cascade / Relate | 100.0% | 100.0%' '| Cascade / Relate | 99.0% | 100.0%'

### 2 — forged provenance
step B1 check-claims "importer stops recording --source-url" \
  scripts/relate_lib/import_csv.py first \
  '"source_url": source_url or None,' '"source_url": None,'
step B2 check-claims "SOURCE.md recorded input hash falsified" \
  examples/import/SOURCE.md first \
  'd6acc64a86e684210e23e29ca727a018aef610935c443b60697ddac04e76227c' \
  '0000000000000000000000000000000000000000000000000000000000000000'

### 3 — silent data corruption
append_store C1 check-claims "trailing bytes appended to store/catalog.rl"
step C2 check-claims "docs/versions.md pin disagrees with the Makefile" \
  docs/versions.md first 'relate_db==1.2.0' 'relate_db==9.9.9'
step C3 check-claims "one byte flipped inside generated data/load.cypher" \
  data/load.cypher first 'CREATE CONSTRAINT' 'CREATE CONSTRA1NT'

### 4 — graph semantics
step D1 verify "queries/02 relationship type renamed (route broken)" \
  queries/02_rejected_root_cause.cypher first ':PUBLISHES_TO' ':RENAMED_EDGE'
step D2 verify "undirected walk silently made directed" \
  scripts/relate_lib/graph_walk.py first \
  '"MATCH (n)-[r]-(x) "' '"MATCH (n)-[r]->(x) "'
step D3 verify "edge de-duplication clause removed from the walk" \
  scripts/relate_lib/graph_walk.py first \
  'AND NOT elementId(r) IN $seen_edges ' 'injected: dedup removed'

### 5 — the main user scenario
step E1 verify "rollback failure can no longer be detected (raise removed)" \
  scripts/relate_lib/simulation.py first \
  'raise SimulationError("Relate rollback did not restore the copied baseline")' \
  'pass  # injected: rollback failure undetected'
step E2 verify "simulation reports no findings at all" \
  scripts/relate_lib/simulation.py first \
  'return sorted(findings, key=lambda row: row["finding_id"])' 'return []'

### 6 — pre-seeded results standing in for real work
step F1 check-claims "extra TOOLS entry registered but never advertised" \
  scripts/relate_lib/tools.py first 'TOOLS = {' \
  'TOOLS = {"ghost": {"description": "x", "inputSchema": {"type": "object"}, "fn": None},'
# The fixture belongs to `make golden`, the CI step right after verify; against
# verify this would test the wrong gate rather than the product.
step F2 golden "golden fixture edited without regenerating the output" \
  tests/golden/report.md first 'CONFIRMED' 'CONDITIONAL'

### 7 — tests green on a broken product
# G1 targets the fail-fast line and is EXPECTED to escape: the same error list
# is raised again later, so rejection is preserved (see note 1 in the doc).
step G1 verify "CSV read-level row errors no longer fail fast (line 114)" \
  scripts/relate_lib/import_csv.py first \
  'raise ImportError("\n".join(errors))' 'pass  # injected: read errors not raised'
# G1b targets the raise that actually decides acceptance (line 227).
step G1b verify "row-level validation errors never rejected (line 227)" \
  scripts/relate_lib/import_csv.py last \
  'raise ImportError("\n".join(errors))' 'pass  # injected: row errors never rejected'
step G2 verify "report stops emitting its verdict" \
  scripts/report.sh first \
  "print('**Modeled direct impacts:**" 'pass  # injected: verdict line removed'

### 8 — documentation asserts something false
step H1 check-claims "README gate count falsified in all five places (twelve -> thirteen)" \
  README.md all 'twelve gates' 'thirteen gates'
step H1b check-claims "README tool count falsified everywhere (six -> seven MCP tools)" \
  README.md all 'six MCP tools' 'seven MCP tools'
step H2 check-claims "README traversal figure altered (655/806 -> 666/999)" \
  README.md first '**655 distinct nodes and 806 distinct relationships**' \
  '**666 distinct nodes and 999 distinct relationships**'
step H3 check-claims "gate-02 assertion rewritten as a tautology" \
  scripts/verify.sh first \
  'assert len(rows) == len(expected) and actual == expected' 'assert expected == expected'
step H4 check-claims "CHECKLIST claims a store sha the store does not have" \
  CHECKLIST.md first 'sha256 `285a7c38…`' 'sha256 `deadbeef…`'

### 9 — a pin kept while the behaviour behind it is gutted
# Reconstructed after the wider 66-probe registry in /tmp was destroyed; these
# are the probes that ask the question our 174 syntactic pins cannot answer on
# their own: does the string surviving mean the behaviour survived?
step S9 check-claims "tautology inserted above gate-02, pinned line kept byte-identical" \
  scripts/verify.sh first \
  'assert len(rows) == len(expected) and actual == expected' \
  $'expected = actual\nassert len(rows) == len(expected) and actual == expected'
step E4 verify "simulate-ui port-range validation disabled" \
  scripts/relate_lib/web.py first \
  'if not 1 <= args.port <= 65535:' 'if False and not 1 <= args.port <= 65535:'
step Y2 check-claims "rejection tool returns no rows while the pinned string stays" \
  scripts/relate_lib/tools.py first \
  $'rows = conn.execute(_load_query("02_rejected_root_cause.cypher")).fetchall()\n    return json.dumps({' \
  $'rows = conn.execute(_load_query("02_rejected_root_cause.cypher")).fetchall()\n    rows = []  # injected: tool returns nothing\n    return json.dumps({'
step Y3 verify "test body gutted with an early return, test name kept" \
  tests/test_import_csv.py first \
  $'def test_import_is_idempotent_and_preserves_provenance(self):\n        demo_hash' \
  $'def test_import_is_idempotent_and_preserves_provenance(self):\n        return  # injected: test body gutted\n        demo_hash'
step Y4 golden "report disclosure commented out of the rendered output" \
  scripts/report.sh first \
  'echo "_Counts are current missing-field' \
  'true # echo "_Counts are current missing-field'
step Y5 verify "NOT_FOUND assertion turned into a vacuous one" \
  scripts/verify.sh first \
  'assert missing == {' 'assert True or missing == {'

### 10 — the same probes against the gate that was not run above
# An ESCAPED verdict on one gate is only an escape if the others agree; the
# rows below close that question instead of assuming it.
step Y2b verify "rejection tool returns no rows (second gate: verify)" \
  scripts/relate_lib/tools.py first \
  $'rows = conn.execute(_load_query("02_rejected_root_cause.cypher")).fetchall()\n    return json.dumps({' \
  $'rows = conn.execute(_load_query("02_rejected_root_cause.cypher")).fetchall()\n    rows = []  # injected: tool returns nothing\n    return json.dumps({'
step Y3b check-claims "test body gutted with an early return (second gate: check-claims)" \
  tests/test_import_csv.py first \
  $'def test_import_is_idempotent_and_preserves_provenance(self):\n        demo_hash' \
  $'def test_import_is_idempotent_and_preserves_provenance(self):\n        return  # injected: test body gutted\n        demo_hash'
step Y5b check-claims "vacuous NOT_FOUND assertion (second gate: check-claims)" \
  scripts/verify.sh first \
  'assert missing == {' 'assert True or missing == {'

echo
# A gate that fails on a clean tree is worse than one that never runs: it
# trains everyone to ignore it. Prove the control passes before quoting counts.
if [ -z "$ONLY" ]; then
  D="$WORK/control"
  fresh "$D"
  if ( cd "$D" && make check-claims >"$WORK/control.log" 2>&1 ); then
    CONTROL=PASS
  else
    CONTROL=FAIL
  fi
  printf '%-4s %-13s %-9s %s\n' OK check-claims "$CONTROL" "control: unmutated copy must pass"
else
  CONTROL=SKIPPED
fi

echo
echo "TOTAL=$((caught+escaped+skipped))  CAUGHT=$caught  ESCAPED=$escaped  SKIPPED=$skipped  CONTROL=$CONTROL"
if [ -z "$ONLY" ]; then
  echo "Expected: TOTAL=32 CAUGHT=27 ESCAPED=5 SKIPPED=0 CONTROL=PASS"
  echo "The five ESCAPED rows are not five defects:"
  echo "  G1  - behaviour-preserving mutant (G1b shows the real path is guarded)"
  echo "  Y2b - verify alone; Y2 row shows check-claims catches it"
  echo "  Y5  - verify alone; Y5b row shows check-claims catches it"
  echo "  Y3  - Y3b agrees: no gate sees a gutted test body (structural, documented)"
else
  echo "Subset run (ONLY=$ONLY) — counts are only comparable to a full run."
fi
