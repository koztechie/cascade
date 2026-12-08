# Cascade

[![CI](https://github.com/koztechie/cascade/actions/workflows/ci.yml/badge.svg)](https://github.com/koztechie/cascade/actions/workflows/ci.yml)

**Review an e-commerce catalog change before release with graph context and model-scoped findings.**

**What it is for:** an **e-commerce catalog manager** reviewing a planned catalog change. Its context — feeds, listings, rules, campaigns and product pages — lives in spreadsheets and tribal knowledge. Cascade reads one committed graph file and returns **typed, model-scoped findings with evidence paths**, plus the connected context around them.

```bash
git clone https://github.com/koztechie/cascade.git && cd cascade && make verify
```

**At a glance:**

**First result:** once `make verify` above is green, run `make simulate-ui`, search for `PU-1004`, keep **Discontinue product**, and press **Analyze change**. The model adds **2 live-listing findings** on a temporary copy; the linked page remains `CONTEXT` under its stored retain policy. The source store is unchanged, and nothing is sent to a marketplace.

**Try the graph:** open [`viewer.html`](viewer.html) — offline, no install, no server, no network. GitHub displays an HTML file as source rather than rendering it, so open it from the clone above (or run `make viewer` to rebuild it from the current store), or use the **[hosted viewer](https://koztechie.github.io/cascade/)** — one static page plus its vendored library, no account and nothing else published from this repository. For a change review, `make simulate-ui` opens a local-only interface; it is not reachable from the public internet. `make verify` runs twelve gates.

**Judge path:** **Watch** the [110-second demo](https://youtu.be/v94j70F7m9k) — two real simulations with rollback and narration, then the viewer, six MCP tools, the twelve-gate check and how to reproduce it → **Try** the change review above → **Verify** with `make verify` → **Explore** the [benchmark](benchmark/README.md) and [architecture map](docs/architecture.md). The earlier [90-second video](https://youtu.be/EuO9WT4_lPc) stays up as an **archived prototype** *(27 Nov — its numbers have since changed; every correction is listed in the [corrections register](docs/updates.md))*. The [39-second local candidate](video/cascade-review-candidate.mp4) remains in the repository.

**Why Relate:** the whole graph is one **1.1 MB** file (**1,667 nodes**, **3,735 relationships**) — no signup, standard Cypher, MCP for agents; a deterministic bounded breadth-first walk makes stored context inspectable, and `simulate_change` compares before/after model findings on a temporary copy.

**Independent check:** `make benchmark` runs 20 hand-authored scenarios three times against Cascade, direct SQLite joins and CSV-table lookups on a separate fixture. All three methods return the same answer — **100% precision and recall, 0 false positives and negatives, 120/120 finding sets, 60/60 action plans** — which establishes correctness parity, not a speed advantage. `make check-claims` re-runs it and compares those metrics against the committed snapshot on every run. Raw results and method under [`benchmark/`](benchmark/README.md).

[![The offline viewer: one click highlights connected nodes and stored relationships](video/viewer.gif)](https://koztechie.github.io/cascade/)

**Read the [write-up](https://dev.to/koztechie/i-stopped-guessing-what-a-product-change-breaks-and-answered-it-with-one-cypher-question-1j5i).** The GIF is [`viewer.html`](viewer.html) — offline; **the result stays in `make report`**: the graph explains, it is not the verdict.

## The case: one discontinued SKU, end to end

**The change: discontinue `PU-1004`.** A bounded neighbourhood command shows nearby stored objects; six Cypher checks cover:

Which rejected listings match a required-field contract on their modeled marketplace route · what is invisible or unlinked · what a merge touches (an inventory, not a simulation) · which active/pending products have a modeled missing-field risk in the synthetic next-sync set · promo standing (`unknown`, `future`, `active`, or `expired`) on an explicit `as_of` date · which field backfill would clear the most modeled contract violations. The direct “what changes under the model?” verdict is computed separately by `make report`.

**Two layers.** `make report` gives the modeled direct-impact verdict; `./bin/relate neighbourhood` shows connected context using a deterministic breadth-first walk. It returns entity identities and relationships, not an impact count.

The repository retains **seven numbered query files**. `queries/01_neighbourhood.cypher` is the legacy direct-Cypher path version for small stores; the demo, report and viewer use the bounded BFS command instead. Avoid the legacy path query on wide catalogs.

For `PU-1004` in the committed 600-product store, the default traversal returns **655 distinct nodes and 806 distinct relationships** within four hops, without hitting its 2,000-node or 6,000-edge caps.

**What the walk includes** — measured over all 600 roots, not a sample: it follows the product's own relationships and deliberately does not continue *out of* another product, because a product is a boundary of the change rather than a conduit to other changes. Without that rule the store's 15 brands, 8 suppliers and 5 category roots collapse every root into the whole catalog. With it, 0 of 600 roots contain the entire catalog, 593 of 600 return a distinct node-set, and median pairwise overlap is 0.21 (mean 532 nodes, 306 of them sibling products reported but never expanded through). `neighbourhood` prints exactly what it returned. Reachability stays context rather than causality, the caps only start to matter on a wider catalog, and the discriminative result is the typed one: `PU-1004` goes from 0 to 2 model findings with evidence paths, which is what `make report` returns.**

**The walk-through, no Cypher:** run `make simulate-ui`, open its local URL, choose any SKU by search, select a discontinuation or a `gtin`, `price` or `cost` change, and press **Analyze change**. Review the model verdict, before/after finding diff, one stored evidence path, and suggested actions; copy the summary into a ticket. The local interface applies nothing to a live system — proposals run on a temporary copy and roll back, as above.

**In business words:** a **product** belongs to a **category**, with **listings** on marketplaces; a **feed** carries a required-field contract — any `gtin` `required` flag is a demo fixture, not a statement of live marketplace rules; **rules/campaigns** point at categories; **pages** link products. GTIN eligibility exceptions, and what a missing field does or does not prove about a rejection, are in [limitations](docs/limitations.md). The same graph reads through six MCP tools, `viewer.html`, `make report` and the optional local simulation UI.

**Independent check:** `make benchmark` compares exact modeled findings and action plans on a separate hand-authored 20-scenario fixture against Cascade, straightforward SQLite SQL, and CSV-table lookups. The fixture, pre-recorded expected answers, methodology, raw results, and Devpost-ready summary are under [`benchmark/`](benchmark/README.md). The synthetic benchmark is not practitioner or production validation.

## Scope and limits

The committed demo graph is **synthetic**; CSV import is deliberately narrow and does not connect to live systems. Findings are candidates for review, not verdicts — **an empty result is not proof of safety** (query `03` prints what the graph is missing). The pattern is a known dependency graph; the domain is what decides what *counts* as a consequence. Restricted import schema, live page HTTP behaviour and live integrations are listed in [limitations](docs/limitations.md) and the [scenario matrix](docs/scenarios.md).

To use your own catalog: `make import-sample` builds a separate, ignored store from the included publisher-labeled CC0 example; see the [CSV import guide](docs/importing-csv.md). Imports never replace `store/catalog.rl`.

## Run it

```bash
git clone https://github.com/koztechie/cascade.git && cd cascade
make verify          # twelve gates; the first run also creates .venv from PyPI
make simulate-ui     # then: the local change review it prints a URL for
make report          # then: the paste-into-a-ticket verdict
```

This is the same order the judge path above promises — verify, then try, then
read the verdict. `make report` prints and exits; `make simulate-ui` serves
until you stop it with Ctrl-C.

Requires Python 3.9+, GNU Make and Bash; on some Linux distributions, install
the `python3-venv` package as well. `make verify` creates `.venv` and installs
the pinned `relate_db` client from PyPI on first run. No separately installed
Relate CLI, server or signup is required. It checks the committed store
read-only, then runs twelve gates against a generated store in a disposable
temporary directory.

Then: `make report` (the verdict) · `make demo` (seven demo checks: BFS context plus six Cypher views) · `make simulate-ui` (local browser change review at the printed URL) · an agent
via [`.mcp.json`](.mcp.json) · the transcript in
[`docs/agent-session.md`](docs/agent-session.md). GNU Make 4.4.1 and Bash 5.3.9
were used for the local Linux verification; CI runs on Ubuntu with Python 3.12.
See [`docs/versions.md`](docs/versions.md) for tested versions and platform
limits; **Windows: WSL or Git Bash**.

## For your agent

The agent promise ships as committed files: [`.mcp.json`](.mcp.json), [`opencode.json`](opencode.json), [`.agents/skills/cascade/SKILL.md`](.agents/skills/cascade/SKILL.md) — **works with what you already use**: no new IDE, no new account.

The MCP surface has **six tools** over stdio via `./bin/relate`: five observational tools — `read_cypher`, `get_schema`, **`blast_radius(sku)`** (typed modeled findings with evidence paths, separately labeled category context and bounded 4-hop BFS neighbourhood), **`rejection_causes`** (a legacy tool name; it returns modeled contract matches, not marketplace diagnoses), **`remediation`** (ranks modeled contract violations a field backfill would clear) — and **`simulate_change`**, which compares a typed proposal on a temporary copy and never writes the source store.

`blast_radius` returns top-level status `FOUND` or `NOT_FOUND` for the exact SKU. For `FOUND` SKUs, missing evidence means only “no evidence,” not that the SKU is missing.

Its `required_field_assessment` separates `NO_DATA` (no matching Product),
`MISSING_LINK` (no Product→Category relationship), `NOT_ASSESSED` (outside
scope or incomplete required-rule coverage), `MODELED_RISK` (a checked required
field is absent), and `CLEAR_WITHIN_MODEL` (every linked category has applicable
stored required-field mappings, all of which were checked and their fields are
present). The last status is limited to those synthetic mappings; it is not
proof that the graph is complete or that external risk is absent. This is a
current-state check, not an impact of discontinuing the product.

`./bin/relate serve --mcp stdio --database store/catalog.rl --read-only`

The MCP connection to the source is read-only by default, whether or not
`--read-only` is passed; the flag remains accepted for compatibility.
`simulate_change` uses its own disposable copy and rolls back before returning.
`make verify` checks source preservation and write refusal. Results carry their
own honesty: `read_cypher` accepts one statement up to 16 KiB, limits variable
paths to four hops and responses to 200 rows, and runs in a twenty-second worker;
larger result payloads are rejected. The row limit bounds returned rows, not
all scan/sort work. Ask: *"What findings would appear if we discontinue PU-1004?"*

The version-1 `ChangeProposal` contract is JSON. To run it from the CLI:

```bash
printf '%s\n' '{"version":1,"sku":"PU-1004","operation":{"type":"discontinue_product"}}' \
  | ./bin/relate simulate-change --database store/catalog.rl
```

The field operation can set `gtin`, `price` or `cost`, for example
`{"type":"set_product_field","field":"price","value":120}`. Both operation
types return baseline and proposed findings, stable finding IDs, a three-way
added/removed/unchanged diff, a dependency-ordered review plan, and explicit
rollback/source-unchanged status. The proposed operation is never applied to
the real store.

## How it uses Relate

- **Mode:** single file (`store/catalog.rl`) — one file *is* the whole database; the interface is `relate query` on it.
- **Why this mode:** a judge can inspect, commit, move or open that one file with no server, no signup and no directory to reconcile — and CSV imports deliberately build a separate, Git-ignored file rather than touching it.
- **Portability:** the file carries the graph — **1,667 nodes and 3,735 relationships** in **1.1 MB**; nothing to stand up, nothing to sign up for.
- **What the graph models:** `Product/Brand/Category/Supplier` — the catalog · `Listing/Marketplace/Feed/Mapping` — field contracts and feed destinations (`IN_CATEGORY`, `OFFERS`, `PUBLISHED_ON`, `PUBLISHES_TO`, `HAS_MAPPING`, `APPLIES_TO`) · `Rule/Campaign/Segment` — commercial machinery (`TARGETS`, `FILTERS_BY`) · `Page` — what the site shows (`FEATURES`, `COVERS`, `LINKS_TO`).

A path proves the link exists, not that the far end breaks: `03`/`05` report objects, `02` returns a modeled missing-field contract match only when the listing's marketplace has a connected feed with a required mapping for that category, and the bounded breadth-first traversal returns distinct stored nodes and relationships — **context, not breakage**, as the MCP tool labels it. The synthetic store has no marketplace rejection diagnostics, so query `02` does not establish why any listing was rejected.

## The store in numbers

| Metric | Value |
| --- | --- |
| Nodes | **1,667** — 600 products, 769 listings, 175 pages, 34 feed mappings, 38 rules/campaigns/segments, 51 catalog entities |
| Relationships | **3,735** |
| Store file | `store/catalog.rl` — **1.1 MB**, single file, committed |

| Query | Rows |
| --- | --- |
| Legacy direct-Cypher query 01 neighbourhood | 478 |
| 02 marketplace-scoped contract matches | 8 |
| 03 invisible inventory | 151 |
| 04 merge impact inventory | 15 |

`make check-claims` re-reads all four row counts from the committed store, so this table cannot drift from the code. No timing column: the earlier per-query medians had no command that reproduces them through this project's `relate query` shim, and an unrepeatable number is worse than no number. The 478 grouped rows come from the legacy direct-Cypher path query on a 2013 AMD A4-4020; those rows are not distinct entity or consequence counts. The current demo uses bounded BFS instead. Current traversal scale results and limits are documented in [limitations](docs/limitations.md).

A separate scale run on temporary 10,000- and 100,000-product stores found the walk stopping at its 2,000-node cap in both cases, because the budget is checked between engine queries rather than during one. That run's harness does not ship with this repository, so its wall-clock numbers are recorded only as observations in [the scale notes](docs/limitations.md#scale-check-bounded-bfs), never as reproducible measurements — the same reason the timing column above was removed.

## Evidence and engineering proof

Every number here comes from a run, not from typing: `make check-claims` opens
the committed store and re-reads the headline figures
(**1,667 · 3,735 · 600 products · 553**, the four query row counts above, the
gate and tool counts), so a store rebuilt with different counts fails the gate
instead of contradicting this README. Green alone does not prove the gates look
at the right things, so the [mutation registry](docs/mutation-testing.md)
records 32 injected defects and whether a gate rejected each one — 27 caught;
of the five rows that passed, one is behaviour-preserving, two are caught by a
different gate of the same suite, and one (gutting a test body) no gate can
see, which that file states outright. `make verify` — twelve gates over query
outputs, MCP/CLI parity, baselines, read-only mutation probes, CLI result
semantics and determinism — ends `== verify: OK ==`; `make golden` checks demo,
report and verify output byte for byte; and the engine pin is reconciled with
[`docs/versions.md`](docs/versions.md). The committed store is opened
read-only — `relate query` defaults to read-only, `make store` is the one
explicit writer — verification data is disposable, and CI asserts a clean tree.

## When not to use Cascade

[The full list](docs/limitations.md). Condensed: synthetic catalog, no live integrations, six Cypher checks plus a bounded four-hop neighbourhood, current-state graph, no semantic search, one writer per store. Two matter most: **no evidence means no rows**, and **absence of impact is not proof of safety** (query `03` prints what's missing).

## How this maps to the judging criteria

- **Creativity** — the same change is answered in two deliberately separate ways: a typed, model-scoped verdict with evidence paths (`make report`, `simulate_change`) and a bounded graph-context walk (`neighbourhood`), over one committed `.rl` file. The separation is the idea — the walk explains what is connected, the invariants decide what is affected.
- **Relate and connected context** — single-file store, six Cypher checks plus a bounded deterministic BFS neighbourhood, six MCP tools; context stays separate from typed modeled findings.
- **Functionality and completeness** — twelve gates from a fresh clone; `make verify` installs its pinned client on first run, then report, demo, viewer and optional simulation UI work locally.
- **Usefulness** — the weekly spreadsheet conversation becomes one command whose output is built to be pasted into a ticket: `make report` opens with the modeled verdict, names the next step, and never changes the source store.
- **Documentation and reproducibility** — this README; `docs/` (agent transcript, form inventory, the step-by-step [publication actions](docs/PUBLISH-ACTIONS.md) for the pages that cannot be fixed from git, [competitor snapshot](docs/competitor-analysis.md) — internal, Ukrainian, dated 21 Nov — limitations); seed-42 generator; synthetic-data disclosure.

## Where the data lives

`store/catalog.rl` (committed store) · `data/load.cypher` (generated, seed 42) · `data/demo_params.json` (demo SKU and category pair). The dataset is **synthetic** — realistic structure, deliberate defects, no real business data (see [limitations](docs/limitations.md)) — and the generator ships here so every row can be audited. Defects are planted and asserted: 47 products lack `gtin`; the generator marks 6 of them discontinued and fully delists them, so queries `05`/`07` exclude those and retain 41 active/pending products with missing-field contract matches (59 product × feed matches). This status-based set is not an actual feed-sync schedule or eligibility signal. The 553 products carrying `gtin` remain the negative control; orphans and invisible stock (`03`), overlapping price rules (`04`), and an expired promo (`06`) are also planted.

## Use this template, add your case

For your own data, start with the [CSV templates and importer](docs/importing-csv.md), which build a distinct user store and include validation, provenance and a context-coverage assessment. The committed `store/catalog.rl` remains the synthetic demo.

To change the synthetic demonstration itself, update `scripts/generate_data.py` and `data/demo_params.json`, then adjust the six Cypher checks and the bounded neighbourhood command; `make report` lands the model-scoped review in a ticket as Markdown.

`make report`, `make demo`, `make viewer` and `make check-claims` read
`store/catalog.rl`; the trailing `normalize --check` cannot modify it.
`make verify` and `make golden` generate their test catalog in a disposable
temporary directory and leave the committed store untouched. `make store` is
the explicit target that replaces `store/catalog.rl` with the synthetic
catalog; do not use it when that file contains your own data.

## Architecture

The [architecture map](docs/architecture.md) describes component boundaries and data flow; [limitations](docs/limitations.md) records what the current model does not establish. The submission uses Relate's single-file mode; no remote migration path is claimed or tested.

**Licenses.** [MIT](LICENSE) here. The upstream product rows in [`examples/import/upstream-products-100.csv`](examples/import/upstream-products-100.csv) are publisher-labeled **CC0**; their source, hash and transformations are documented alongside the import example. **cytoscape.js** (MIT) is vendored; **Relate** and **`relate_db`** are **Apache-2.0**, installed by you, not vendored; the viewer embeds no fonts. The [review-video candidate](video/cascade-review-candidate.mp4) linked above is a separate artifact of this repository — on-screen captions and a score generated by [`video/build_review_candidate.py`](video/build_review_candidate.py) through this repository's own `video/build_video.py::build_score`, with no voice-over; its [cover](video/thumbnail-review-candidate.png) is built by the same script. Rebuilding either asset is optional and needs `playwright` + a chromium download, `ffmpeg`/`ffprobe` and `numpy`, all declared in [`requirements-assets.txt`](requirements-assets.txt); no judged command depends on them. The [submitted video](https://youtu.be/EuO9WT4_lPc) is a separate historical snapshot; this checkout does not include source material that verifies its narration provenance.

*Neo4j and Cypher are trademarks or registered trademarks of Neo4j, Inc. or its subsidiaries in the United States and/or other countries. Used here only to identify the product this project runs on.*

Built with AI assistance under the owner's direction — design, code, tests and docs — while **no AI runs inside the product**: typed model checks and deterministic bounded BFS read the store through the embedded Relate engine; connected context stays separate from modeled findings (`docs/limitations.md`).
