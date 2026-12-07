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

**23 designed mutations · 22 CAUGHT · 1 ESCAPED · 0 SKIPPED · control run on an
unmutated clone: passes (no false positive).**

The control matters as much as the table: a gate that fails on a clean tree is
worse than one that never runs, because it trains everyone to ignore it.

## Notes on the one escape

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
  that runs in CI, with an error message naming the file.
- **Does not show:** that all 23 categories of possible defects are covered, or
  that a different mutation of the same line would be caught. Mutation testing
  samples; it does not prove absence of gaps. The honest statement is "these 23,
  run once, on this date", not "the suite is mutation-proof".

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

A full run must print `TOTAL=23 CAUGHT=22 ESCAPED=1 SKIPPED=0 CONTROL=PASS`.
Anything else means either a gate or a mutation changed, and this file is what
says which is which. A row that flips from `CAUGHT` to `ESCAPED` means a gate
was weakened — that regression is exactly what this registry is for.

## How to refute this page

Change any listed mutation, run its gate, and show the gate staying green on a
genuinely broken tree — or show a row whose "before" state was already broken.
Either outcome invalidates the corresponding claim, and this file should be
corrected rather than defended.
