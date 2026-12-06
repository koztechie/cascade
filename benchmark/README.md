# Independent benchmark

## Purpose and scope

This benchmark checks whether Cascade's current change-review model returns
the complete expected findings and ordered action dependencies on data separate
from the seed-42 demo. It compares three ways to inspect the same fixture:

1. **Cascade / Relate** — CSV import to a temporary `.rl` store, followed by the
   existing isolated change simulation.
2. **SQLite SQL** — a small normalized schema, direct parameterized joins, and
   a transaction rolled back after each proposed change.
3. **CSV table lookups** — Python's standard-library CSV reader, in-memory
   product/listing/mapping/rule tables, and a copied product row for the
   proposed state. This is a transparent spreadsheet-style lookup baseline,
   not a benchmark of Excel or Google Sheets.

The shared input is `data/catalog.csv` and `data/relationships.csv`. These are
hand-authored synthetic rows, not generated from Cascade queries, test
assertions, or the seed-42 demo generator. They cover 20 task scenarios across
required-GTIN mappings, category price floors, and listing lifecycle. Negative
controls include an optional mapping, a mapping for a different category, an
exact price-floor boundary, a category without a price rule, inactive/pending
listings, and a live listing attached to a similar but different SKU. The
fixture contains two decoy products, for 22 products total.

`expected.json` records the baseline finding set, proposed-state finding set,
and action-plan dependencies for every case. It was manually authored from the
tasks, CSV facts, and declared model rules **before the benchmark runner was
first executed**. It is not generated or updated by the runner. Finding
identity includes the invariant and the complete ordered typed entities with
all their attributes. Metrics compare these complete identities, not stdout
keywords or counts alone.

The fixture deliberately stays within Cascade's currently modeled rules:

- a missing `gtin` for a stored required mapping on an active/pending product;
- a price below one or more stored category `cost × multiplier` floors for an
  active/pending product;
- each live listing still attached to a discontinued product.

The benchmark does not claim to test marketplace policy, live feed results,
identifier validity, stale inventory, images, page HTTP state, or other
unmodeled failure classes. Scenarios are independently authored, not
independently validated by a practitioner.

### What the pass condition means — and what it does not

The pass condition is **correctness parity**: every method must return the
exact expected finding sets and the exact action plans, or the run fails. All
three methods reaching 100% precision and recall is therefore the *expected*
result on this fixture, not evidence that Cascade is faster or slower than
the others, and no ranking is drawn from the timing columns.

The timings are deliberately not used as an argument. They are one machine,
three repetitions, and they move between runs; this is a reproducibility
check, not a performance study, and the runner records the environment it
used. Read the columns as "these are the numbers this run printed", nothing
more.

What the benchmark does **not** compare is the rest of the job: the bounded
four-hop context walk, the typed evidence paths `blast_radius` returns, the
CLI/MCP parity, and the transactional copy-and-rollback isolation are features
the two flat baselines are not asked to implement. A reviewer deciding
whether a graph is the right tool for this use case should judge those on
their own terms in [`docs/architecture.md`](../docs/architecture.md) and
[`docs/limitations.md`](../docs/limitations.md) — not on this table. If a
future benchmark wants to claim an advantage for the graph, it has to measure
the same work both ways first; this one does not, and says so.

## Run it

```bash
make benchmark
```

This uses the pinned `.venv` and writes:

- `results/latest.json` — raw per-case and per-repetition findings, action
  plans, errors, timing samples, false positives, and false negatives;
- `results/attempts/initial-plan-order-mismatch.json` — the first recorded run,
  retained as a failed harness result. It found no finding false positives or
  false negatives; it marked the two independent L-02 deactivation actions as
  a plan mismatch because the initial evaluator treated dependency-list order
  as significant. The evaluator now compares those independent dependencies
  as a set and still checks that each dependency precedes the final action.
- `DEVPOST-SUMMARY.md` — generated copy-ready summary using those results.

The runner writes raw results even when a method fails or returns an incorrect
answer, and exits non-zero unless all expected findings and plans match. Use
`--repeat N` only when deliberately changing the measurement count; the
committed result records the number of repetitions. The raw file also records
the source fingerprint, Git HEAD/dirty status, local environment, and failures.

## Metrics and timing

- **Precision** = TP / (TP + FP); **recall** = TP / (TP + FN), micro-aggregated
  over every baseline and proposed-state result in every repetition.
- **False positives** and **false negatives** are counted separately and their
  exact typed findings are retained in the raw output.
- **Finding-state exactness** counts the before/after sets that match exactly.
- **Action-plan exactness** requires every expected step and dependency. Steps
  without dependencies may appear in either order; every dependency must
  precede its dependent action.
- **Cold start** measures reading the two CSV inputs and preparing the local
  store/schema/indexed table representation. It is reported separately from
  scenario execution; Python process startup is excluded.
- **Machine task-to-plan time** covers the baseline evaluation, the supplied
  typed operation, proposed-state evaluation, and preparation of an action
  plan. Each case includes natural-language task text, but also supplies the
  structured operation. The benchmark therefore does **not** measure a human
  interpreting the task, typing a proposal, or executing work in a source
  system.

Each scenario is run three times by default. This is a single-machine
reproducibility check, not a statistically powered performance study. The
adapters share the explicit action-plan rules so the plan comparison tests
completeness and dependency order, not competing plan-generation algorithms.
SQLite uses ordinary joins; no ORM, recursive query, or artificial SQL work is
added. All three methods use the same source rows, task, and oracle.

## Evidence status and remaining outside validation

| Item | Status |
| --- | --- |
| 20+ separate scenario definitions and independent CSV fixture | Complete: 20 scenarios; 22 synthetic products including two decoys |
| Expected answers recorded before running the tested queries | Complete: `expected.json` |
| Similar but irrelevant relationship controls | Complete: cases G-03, G-04, P-07, L-03, L-04, and L-05 |
| Full finding-set checks; precision/recall; separate FP/FN | Complete in `run.py` and raw output |
| Same-data table and fair direct-SQL baselines | Complete; see method definitions above |
| Cold start and task-to-plan measurements | Complete with the stated machine-only limits |
| Raw results, methodology, and failure records | Recorded in `results/latest.json` plus preserved failed runs under `results/attempts/`; publication to GitHub is still pending |
| E-commerce practitioner review | **Pending.** No reviewer is claimed or invented. |
| Three real, anonymized operational-error stories | **Pending / not obtained.** The fixture contains no real business or customer data. |

Use [`EXTERNAL-VALIDATION.md`](EXTERNAL-VALIDATION.md) for a step-by-step,
privacy-safe practitioner review and real-incident collection protocol.

## Devpost-ready copy

The current result-specific copy is generated in
[`DEVPOST-SUMMARY.md`](DEVPOST-SUMMARY.md). It reports all three methods and
the benchmark's synthetic-data, timing, and external-review limitations.
