# Mutation registry — evidence that the gates reject false claims

A green `make verify` proves nothing on its own: it can be green because the
product is correct, or because the gates never look at the broken part. This
page records the only way found to tell those apart — inject a real defect into
a throwaway clone and see whether a gate still says `OK`.

Each row below was run on 2026-12-07 (2 cores) against a fresh copy of the
tracked files, in this order:

1. clone into a scratch directory (the working tree is never touched),
2. apply exactly one edit described in the row,
3. **verify the edit is actually present** — a mutation that did not apply is
   recorded as `SKIPPED`/`ERROR` and excluded from every count, because counting
   it would credit a gate for something that never broke,
4. run the single gate named in the row,
5. record `CAUGHT` (gate failed) or `ESCAPED` (gate passed on a broken tree).

## Result

| ID | Gate | Result | What was broken |
|----|------|--------|-----------------|
| A1 | `check-claims` | CAUGHT | committed `benchmark/results/latest.json` precision falsified `1.0 → 0.0` |
| A2 | `check-claims` | CAUGHT | one scenario removed from `benchmark/cases.json`, `expected.json` untouched |
| A3 | `check-claims` | CAUGHT | `benchmark/DEVPOST-SUMMARY.md` accuracy claim altered `100.0% → 99.0%` |
| B1 | `check-claims` | CAUGHT | importer stops recording `--source-url` into `ImportBatch` |
| B2 | `check-claims` | CAUGHT | `examples/import/SOURCE.md` recorded input SHA-256 falsified |
| C1 | `check-claims` | CAUGHT | trailing bytes appended to the committed `store/catalog.rl` |
| C2 | `check-claims` | CAUGHT | `docs/versions.md` engine pin disagrees with the Makefile |
| C3 | `check-claims` | CAUGHT | one byte flipped inside generated `data/load.cypher` |
| D1 | `verify` | CAUGHT | `queries/02` relationship type renamed — route broken |
| D2 | `verify` | CAUGHT | undirected graph walk silently made directed |
| D3 | `verify` | CAUGHT | edge de-duplication clause removed from the walk |
| E1 | `verify` | CAUGHT | rollback failure no longer detected (`raise SimulationError` removed) |
| E2 | `verify` | CAUGHT | simulation returns no findings at all |
| F1 | `check-claims` | CAUGHT | extra `TOOLS` entry registered but never advertised by `tools/list` |
| F2 | `golden` | CAUGHT | golden fixture edited without regenerating the output |
| G1 | `verify` | ESCAPED | CSV read-level row errors no longer fail fast (see note 1) |
| G1b | `verify` | CAUGHT | row-level validation errors never rejected (`import_csv.py` line 227) |
| G2 | `verify` | CAUGHT | report stops emitting its verdict line |
| H1 | `check-claims` | CAUGHT | README gate count falsified in all five places (`twelve → thirteen`) |
| H1b | `check-claims` | CAUGHT | README tool count falsified (`six MCP tools → seven MCP tools`) |
| H2 | `check-claims` | CAUGHT | README traversal figure altered (`655/806 → 666/999`) |
| H3 | `check-claims` | CAUGHT | `verify.sh` gate-02 assertion rewritten as a tautology |
| H4 | `check-claims` | CAUGHT | `CHECKLIST.md` claims a store sha the store does not have |
| S9 | `check-claims` | CAUGHT | tautology inserted **above** gate-02 with the pinned line kept byte-identical |
| E4 | `verify` | CAUGHT | `simulate-ui` port-range validation disabled |
| Y2 | `check-claims` | CAUGHT | `rejection_causes` returns no rows while the pinned string stays (caught by a live `tools/call`) |
| Y2b | `verify` | ESCAPED | the same mutation, second gate — see note 2 |
| Y3 | `verify` | ESCAPED | test body gutted with an early `return`, test name kept |
| Y3b | `check-claims` | ESCAPED | the same mutation, second gate — see note 3 |
| Y4 | `golden` | CAUGHT | report disclosure commented out of the rendered output |
| Y5 | `verify` | ESCAPED | vacuous `NOT_FOUND` assertion — see note 4 |
| Y5b | `check-claims` | CAUGHT | the same mutation, second gate |

**32 designed mutations · 27 CAUGHT · 5 ESCAPED · 0 SKIPPED · control run on an
unmutated copy: passes (no false positive).**

The control matters as much as the table: a gate that fails on a clean tree is
worse than one that never runs, because it trains everyone to ignore it.

## Notes on the five escapes

**G1 — equivalent mutant, not a gate gap.** The edit removed the early
`raise ImportError("\n".join(errors)` in `_validate` (`import_csv.py:114`). That
list is the *same object* that `_validate` later raises at line 227, so the bad
input is still rejected. Probed directly, with and without the edit:

```
clean:  ImportError -> catalog:2: row has extra CSV fields
mutated: ImportError -> catalog:2: row has extra CSV fields
                            | catalog: at least one valid product row is required
```

Rejection behaviour is preserved; only the composition and timing of the message
differ. The gate is right not to flag it — flagging an equivalent mutant would
be a false positive. The path that actually decides acceptance is line 227, and
`G1b` shows it is guarded.

**Y2b and Y5 — one gate of four, not the suite.** These rows ask a single named
gate and record its answer; the suite asks all four. `Y2` and `Y5b` are the same
mutations against the gate that owns the claim, and both are `CAUGHT`: Y2 by a
live `tools/call` that compares `rejection_causes` with query 02's real row
count (added because a gutted tool kept its pinned string), Y5 by the ban on
vacuous assertions. Reporting Y2b/Y5 as escapes would be counting the harness's
question, not the product's exposure.

**Y3 / Y3b — the one true escape, and it is structural.** An early `return`
inserted at the top of a test body leaves every line of that body intact, so no
string pin can distinguish a real test from an empty one, and nothing about the
*product* changes — hence no behavioural gate fails either. What we did instead
of pretending to close it: the critical behaviour that test was guarding
(import idempotency) is now checked by `check-claims` itself against real
output (`import idempotence: re-importing the same files reports
idempotent_repeat=True`), so gutting the test no longer hides a broken
behaviour. What remains unprotected is *suite quality*, and the honest defence
for that is this row plus re-running it.

**Three earlier rows were harness errors, not results, and were redone:**

- an injection that never applied (reported `SKIPPED`, not counted),
- F2 first run against `make verify`, which does not own golden fixtures —
  re-run against `make golden`, the gate CI runs on the next line,
- H1 first run replaced only 1 of 5 occurrences of the claim; re-run replaced
  all five and was caught by the `need_in README.md "twelve gates"` check.

They are listed because a registry that quietly drops its own bad rows is the
same kind of unverifiable claim this page exists to prevent.

## What this does and does not show

- **Shows:** every fabricated number, forged hash, broken route, neutered
  validation and tautological assertion in the table above is rejected by a gate
  that runs in CI, with an error message naming the file — and where a row
  escaped the single gate it asked, a second row shows the suite catching it
  (`Y2b`→`Y2`, `Y5`→`Y5b`).
- **Does not show:** that all 32 categories of possible defects are covered, or
  that a different mutation of the same line would be caught. Mutation testing
  samples; it does not prove absence of gaps. The honest statement is "these 32,
  run once, on this date", not "the suite is mutation-proof".
- **Known gap:** no gate can see a deliberately gutted **test body** (Y3/Y3b),
  because the body's text survives an early `return`. Defended by moving the
  behaviour it guarded into a gate, not by pretending the gap is closed.

## Reproducing

The batch lives in this repository as `scripts/mutation_run.sh`. It copies the
tracked files (`git ls-files`) into a scratch directory — so an intentionally
untracked file can never leak into a run — applies one defect per row, checks
the defect is present before running anything, and never writes to the working
tree.

```
bash scripts/mutation_run.sh                      # ~20 min on 2 cores
WORK=/some/dir bash scripts/mutation_run.sh       # choose the scratch dir
ONLY="H1b G1" bash scripts/mutation_run.sh         # re-run a subset
```

A full run must print `TOTAL=32 CAUGHT=27 ESCAPED=5 SKIPPED=0 CONTROL=PASS`,
and the five `ESCAPED` rows must remain the five named above (G1 equivalent,
Y2b and Y5 superseded by their suite rows, Y3 structural). Anything else means
either a gate or a mutation changed, and this file is what says which is which.
A row that flips from `CAUGHT` to `ESCAPED` means a gate was weakened — that
regression is exactly what this registry is for.

## How to refute this page

Change any listed mutation, run its gate, and show the gate staying green on a
genuinely broken tree — or show a row whose "before" state was already broken.
Either outcome invalidates the corresponding claim, and this file should be
corrected rather than defended.
