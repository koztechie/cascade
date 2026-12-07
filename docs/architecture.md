# Architecture — Cascade

What this document locks down: **where each responsibility lives**, so future
changes go to the right file instead of wherever convenience put them last
time. Companion document: `docs/conventions.md` (placement rules for Cypher,
honesty rules, naming).

Counts referenced here are contracts asserted by `make verify`: **7 numbered
query files (6 Cypher views plus legacy query 01), 12 verify gates, 6 MCP
tools, 3 golden fixtures**.

---

## 1. Component map

```text
ENTRY SURFACES (public API — stable)
├── make targets            verify / demo / report / viewer / simulate-ui /
│                           import-sample / golden / golden-update / store /
│                           check-committed / setup / venv / data / clean
├── bin/relate              stable command backed by the pinned embedded
│                           Python client; no global CLI lookup
├── .mcp.json               Claude-style MCP client config (repo root)
├── opencode.json           OpenCode MCP client config (repo root)
├── .github/workflows/ci.yml CI on push to main and on pull requests:
│                           make verify → benchmark → make golden →
│                           make check-claims, then a clean-tree assertion
└── .agents/skills/cascade/ drop-in agent skill (tools + honesty rules)

CORE RUNTIME
├── scripts/relate_compat.py   Cascade CLI entry point (stable API, exec'd by
│   │                           bin/relate) — thin main(), impl in relate_lib:
│   ├── scripts/relate_lib/     internal package (pass R4)
│   │   ├── render.py           table/json/markdown/csv rendering
│   │   ├── graph_walk.py       deterministic BFS for optional context;
│   │   │                       4 hops / 2,000 nodes / 6,000 edges / 4 sec
│   │   ├── schema.py           shared key constraints and backing indexes
│   │   ├── query.py            flag parsing, split_statements, run_query,
│   │   │                       usage/version (exit codes 0/2/6)
│   │   ├── simulation.py       versioned ChangeProposal, isolated copy,
│   │   │                       invariant diff, two-option comparison,
│   │   │                       Markdown/JSON reports and repair plan
│   │   ├── import_csv.py       strict CSV validation, provenance and atomic
│   │   │                       creation of a separate imported store
│   │   ├── web.py              optional loopback-only simulation UI
│   │   ├── tools.py            tool impls + TOOLS registry; file-backed via
│   │   │                       _load_query (queries/parts/, queries/02, 07)
│   │   ├── mcp.py              bounded stdio JSON-RPC + strict serve args
│   │   └── mcp_worker.py       isolated read-only query/traversal worker
│   └── query path              parse flags → split_statements → execute
│                               → render; serve path: mcp_loop → TOOLS:
│       ├── read_cypher         one statement / 16 KiB / 200 returned rows /
│       │                       4-hop variable paths / 20-second worker
│       ├── get_schema          labels / properties / patterns
│       ├── blast_radius(sku)   typed modeled findings + bounded BFS context
│       ├── rejection_causes    file-backed → queries/02
│       ├── remediation         file-backed → queries/07
│       └── simulate_change     shared simulation.py; disposable copy only —
│                               six tools total, source connection read-only
└── CLI-only workflows
    ├── import-csv              CSVs → store/imported/*.rl; never demo store
    └── compare-changes         exactly two proposals → shared simulation.py

DATA GENERATION
├── scripts/generate_data.py   seed 42; emits shared integrity constraints
│   ├── data/load.cypher       byte-stable (verify gate 11 re-runs it under
│   │                          PYTHONHASHSEED=1)
│   └── data/demo_params.json  demo SKU + merge pair (PU-1004, Sneakers→Boots)
└── examples/import/           CC0-derived catalog sample + synthetic context

CANONICAL QUERIES — queries/01..07 (the contract)
├── 01 legacy direct-Cypher neighbourhood  02 marketplace-scoped match
├── 03 invisible inventory
├── 04 merge impact inventory  05 rejection risk      06 promo standing
└── 07 remediation
    Query 01 remains a direct-Cypher path query for small-store exploration;
    the main demo/report/viewer use graph_walk.py instead. Queries 02–07 are
    consumed by verify.sh, report.sh, demo.sh and MCP tools (via _load_query).
    User-facing traversals need an explicit exception when path enumeration
    cannot enforce result bounds.
    Shared report/MCP projections: queries/parts/direct_counts,
    category_machinery, required_field_assessment.

VERIFICATION STACK (in execution order)
├── check-committed.sh       opens the committed store read-only
├── with_test_store.sh       generates an isolated disposable test store
├── verify.sh                gates 01–12 (queries, MCP surface + CLI/MCP
│                            parity, BFS bounds, protocol/input checks,
│                            baseline + negative control, temporal,
│                            simulation rollback/recovery, CSV constraints
│                            and HTML text-sink checks)
└── golden.sh check|update   byte-diff of demo/report/verify outputs against
                             tests/golden/; runs on a disposable test store

PRESENTATION
├── scripts/report.sh        markdown report + one-line verdict + direct
│                            evidence paths (queries from queries/parts/)
├── scripts/demo.sh          seven demo checks: BFS context + six Cypher views
├── scripts/build_viewer.py  BFS context → viewer.html
│   ├── templates/viewer.template.html
│   └── vendor/cytoscape.min.js (MIT, vendored)
├── make simulate-ui         optional browser UI on 127.0.0.1
├── make import-sample        explicit separate-store CSV example
└── Makefile                 orchestration only; failed checks are not retried

DOCUMENTATION
├── README.md                the pitch + judging-criteria mapping
├── CHECKLIST.md             process artifact (historical, kept as record)
└── docs/                    agent-session, importing-csv, limitations, this file,
                             competitor-analysis, submissions-gallery,
                             devpost-* (submission inventory)
```

## 2. Data flow

```text
scripts/generate_data.py  (seed 42; byte-stable under any PYTHONHASHSEED)
        │
        ├─► temp/load.cypher ──[relate query < file]──► temp/catalog.rl
        └─► temp/demo_params.json                  (verify / golden only)
        ┌───────────────────────────────────────────────────────────────┐
        │                                                               │
        └── committed store/catalog.rl ◄──── read-only precheck ────────┘
        │
        ├── verify.sh          gates 01–12  ──► "== verify: OK =="
        ├── golden.sh check    diff vs tests/golden/{demo,report,verify}
        ├── report.sh          markdown + verdict   (stdout)
        ├── demo.sh            seven checks: bounded BFS + six Cypher views
        ├── graph_walk.py      ──► bounded four-hop context
        ├── build_viewer.py    ──► viewer.html (offline, uses BFS output)
        ├── simulate-change    ──► shared simulation.py → temp copy → rollback
        ├── simulate-ui        ──► 127.0.0.1 → shared simulation.py
        └── relate_compat serve --mcp stdio --read-only
                                 ──►5 read tools + simulate_change
        CSV pair ──[import-csv]──► temporary imported store
                                 ──atomic replace──►store/imported/*.rl
```

Rules of the flow:

- **Shard ids are normalized after every build and after every read-write
  open** (`scripts/normalize_store.py`, pass M1): the engine re-randomizes
  them on a read-write checkpoint, so without this step `store/catalog.rl`
  would churn in git while staying graph-identical. Read-only opens
  (MCP serve, `check-committed`) never touch it.

- **Nothing hand-edits a generated artifact.** `store/catalog.rl`,
  `data/load.cypher`, `data/demo_params.json`, imported stores and
  `viewer.html` are all produced; change the generator, importer or template
  instead.
- **Simulation never edits the generated or user store.** `simulation.py`
  copies the requested file to a disposable temporary directory, runs the
  transaction there, confirms rollback against the copied baseline, and checks
  the source hash before returning.
- **Verification does not replace the committed store.** `make verify` opens
  it read-only, then builds and tests a disposable generated store;
  `make golden` uses the same isolation. `make store` rebuilds only the demo
  store; `import-csv` uses a distinct destination and refuses that demo path.
- **Reads can be concurrent; writes cannot** (one writer per store — stop
  readers before `make store` or `relate import-csv --replace`).
- **Context is not impact.** `graph_walk.py` walks stored edges with
  deterministic BFS and hard depth/node/edge/time limits. Typed direct findings
  remain separate, invariant-specific model checks; reachability never creates
  a finding by itself.

## 3. Responsibility boundaries

| Question | The answer lives in |
| --- | --- |
| Which Cypher answers a user/README question? | `queries/NN_*.cypher`; bounded context traversal is the explicit `graph_walk.py` exception |
| How do we talk to the engine as a library? | `scripts/relate_compat.py` only |
| Which Relate runtime is used? | `bin/relate` always invokes `relate_db` |
| Orchestration and target ordering? | `Makefile` only |
| What may never change silently? | `tests/golden/` + `verify.sh` gates |
| What do we promise (and not promise)? | `README.md` + `docs/limitations.md` |
| Process/history (steps, checklists, analyses)? | `CHECKLIST.md`, `docs/competitor-analysis.md` (the step-by-step plan lives outside this repository) |

## 4. Public API — must stay stable across refactors

- `make` target names and their observable outputs.
- `./bin/relate query|serve|version` and the supported flag subset
  (`--database`, `--param`, `--mode`, `--read-only`, `serve --mcp stdio`).
- CLI: `query`, `serve`, `simulate-change`, `compare-changes`, `import-csv`,
  `neighbourhood`, `simulate-ui`.
- MCP: server name `cascade`; six tool names and their input schemas;
  `read_cypher` accepts one statement up to 16 KiB, limits variable paths to
  four hops and returned rows to 200, and runs in a twenty-second isolated
  worker. Its row cap bounds returned/materialized rows, not all scan/sort
  work. JSON result shapes (`row_count`, `rows`, and tool payload keys). In
  `blast_radius`, `direct_breakage` is replaced by the factual
  `modeled_direct_counts` fields; `direct_evidence`, `category_evidence`,
  `impact_status_legend` and `evidence_note` carry scoped explanations.
  Product-page outcomes include the stored `lifecycle_policy`. Exit codes
  `0 / 2 / 6`; the 200-row cap.
- Filenames `queries/01..07`, `store/catalog.rl`, `data/*`, `viewer.html`,
  `.mcp.json`, `opencode.json`, `.agents/skills/cascade/SKILL.md`.
- README section anchors (external links may point at them).

Any change to the above is a **migration task**, not a refactor pass.

## 5. Known constraints (details in `docs/limitations.md`)

- The MCP source connection is read-only; `simulate_change` writes only to a
  disposable copy and rolls its transaction back.
- The context BFS stops at four hops, 2,000 nodes, 6,000 relationships or
  ten seconds between database queries; its CLI/MCP worker has a separate
  twenty-second hard timeout. The legacy `queries/01_neighbourhood.cypher`
  enumerates paths and is not used by the main demo on wide stores.
- Verification and golden checks fail on their first failed run; no automatic
  retry can turn a failure into a green result.
- A macOS ARM64 wheel is published for the pinned client, but that runtime was
  not available for execution testing during this pass.
- No LLM in the answer path; Cypher-backed model checks and bounded BFS read
  the graph, and typed model findings remain separate from connected context.
