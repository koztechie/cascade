# Cascade

[![CI](https://github.com/koztechie/cascade/actions/workflows/ci.yml/badge.svg)](https://github.com/koztechie/cascade/actions/workflows/ci.yml)

**One Cypher query shows connected context; a separate report identifies modeled direct impacts.**

**In 20 seconds:**

**The problem:** an e-commerce change can involve feeds, listings, rules, campaigns and pages. The relevant context is scattered across spreadsheets and tribal knowledge, so teams have to piece it together by hand.

**The button:** open [`viewer.html`](viewer.html) — no install, no server; or `git clone` + `make verify` → `== verify: OK ==` in **12–17 s**.

**The report:** for `PU-1004`, the model classifies **2 live listings** as offline and classifies its linked product page as `CONTEXT`: the synthetic stored lifecycle policy retains it after discontinuation. The attached category feed is also context, not a proven contract violation. Each evidence record carries a model-scoped status, path, relationship types and entity identities; paths show stored connectivity, not downstream effects. `CONFIRMED` means the model rule matched—not external proof; `CONDITIONAL` depends on a named condition; `REVIEW` needs validation; `CONTEXT` is not an impact; `UNKNOWN` means insufficient evidence, not safety. The four-hop neighbourhood remains *context, not breakage*.

**Why Relate:** the whole graph is one **1.1 MB** file (**1,667 nodes**, **3,735 relationships**) — no signup, standard Cypher, MCP for agents; queries make stored relationships inspectable, and `make report` separately computes modeled direct impacts.

**Limits:** synthetic data, no causality claims — [limitations](docs/limitations.md), [scenarios](docs/scenarios.md).

[![The offline viewer: one click highlights connected nodes and stored relationships](video/viewer.gif)](viewer.html)

**Watch** the [demo](https://youtu.be/EuO9WT4_lPc) · **read** the [write-up](https://dev.to/koztechie/i-stopped-guessing-what-a-product-change-breaks-and-answered-it-with-one-cypher-question-1j5i). The GIF is [`viewer.html`](viewer.html) — offline; **the result stays in `make report`**: the graph explains, it is not the verdict.

## The case: one discontinued SKU, end to end

**The change: discontinue `PU-1004`.** Seven questions, one Cypher statement each (swap `$sku` / `$from` / `$to`):

Which objects are reachable within four hops · which rejected listings match a required-field contract on their modeled marketplace route · what is invisible or unlinked · what a merge touches (an inventory, not a simulation) · which active/pending products have a modeled missing-field risk in the synthetic next-sync set · promo standing (`unknown`, `future`, `active`, or `expired`) on an explicit `as_of` date · which field backfill would clear the most modeled contract violations — seven one-statement files in `queries/`, swap `$sku` / `$from` / `$to`. The direct “what breaks?” verdict is computed separately by `make report`.

**Two layers.** `make report` gives the modeled direct-impact verdict; query `01` shows connected context within four hops. The row count is not an impact count.

For this example, query `01` returns **476 rows**. That is the query's result-row count, not a verified count of unique nodes or consequences.

**The walk-through, no Cypher:** open [`viewer.html`](viewer.html) → paste `make report`'s verdict into the ticket (markdown) → the tables show *why* → section 4: **41 active/pending products** with a missing `gtin` under synthetic feed contracts (**59 product × feed-mapping violations**; actual sync eligibility is not modeled) → section 7: a `gtin` backfill would clear those **59 modeled contract violations**. This ranks current model matches; it does not predict or prevent marketplace rejections.

**In business words:** a **product** in a **category**, with **listings** on marketplaces; a **feed** has a synthetic required-field contract (any `gtin` `required` flag is a demo fixture, not a statement of live marketplace rules; product/category GTIN eligibility exceptions are not modeled; a match does not prove why a listing was rejected); **rules/campaigns** point at categories; **pages** link products. Three audiences, one store: **agent** (five read-only MCP tools), **app** (`viewer.html` + `make report`), **person** (reads the sentence).

**Honest edges:** findings are candidates for review, not verdicts; an empty blast radius is not proof of safety (query `03` prints what the graph is missing); the pattern is a known dependency graph — the domain adds what *counts* as a consequence, and missing depth (rule values, live page HTTP behavior, import) is named in [limitations](docs/limitations.md) and the [scenario matrix](docs/scenarios.md); none of the gallery's 96 entries works on catalog/feed operations (28 Nov 2026).

## Run it in 60 seconds

```bash
curl -sSfL https://relatedb.ai/install.sh | bash   # one binary
git clone https://github.com/koztechie/cascade.git && cd cascade
make verify                                          # == verify: OK ==
```

**Eleven gates in 12–17 s** on a 2013 floor machine; CI re-runs `verify`, `golden` and `check-claims` on every push. Then: `make report` (the verdict) · `make demo` (all seven queries) · an agent via [`.mcp.json`](.mcp.json) · the transcript in [`docs/agent-session.md`](docs/agent-session.md). Pre-AVX2 CPUs fall back to the pinned embedded client through `bin/relate` ([`docs/versions.md`](docs/versions.md)); **Windows: WSL or Git Bash**.

## For your agent

The agent promise ships as committed files: [`.mcp.json`](.mcp.json), [`opencode.json`](opencode.json), [`.agents/skills/cascade/SKILL.md`](.agents/skills/cascade/SKILL.md) — **works with what you already use**: no new IDE, no new account.

The MCP surface is **five read-only tools** over stdio via `./bin/relate`: `read_cypher`, `get_schema`, plus **`blast_radius(sku)`** (modeled direct impacts with evidence paths, separately labeled category context and the bounded 4-hop neighbourhood), **`rejection_causes`** (a legacy tool name; it returns modeled contract matches, not marketplace diagnoses), **`remediation`** (ranks modeled contract violations a field backfill would clear; it does not claim to predict or prevent marketplace rejections).

`blast_radius` returns top-level status `FOUND` or `NOT_FOUND` for the exact SKU. For `FOUND` SKUs, missing evidence means only “no evidence,” not that the SKU is missing.

`./bin/relate serve --mcp stdio --database store/catalog.rl --read-only`

`--read-only` refuses every write — it cannot delete anyone's graph — and `make verify` smoke-tests that. Results carry their own honesty: `row_count`, a `truncated` note instead of omission, writes refused in words. Ask: *"We are discontinuing PU-1004 — what breaks?"*

## How it uses Relate

- **Mode:** single file (`store/catalog.rl`) — one file *is* the whole database; the interface is `relate query` on it.
- **Portability:** the file carries the graph — **1,667 nodes and 3,735 relationships** in **1.1 MB**; nothing to stand up, nothing to sign up for.
- **What the graph models:** `Product/Brand/Category/Supplier` — the catalog · `Listing/Marketplace/Feed/Mapping` — field contracts and feed destinations (`IN_CATEGORY`, `OFFERS`, `PUBLISHED_ON`, `PUBLISHES_TO`, `HAS_MAPPING`, `APPLIES_TO`) · `Rule/Campaign/Segment` — commercial machinery (`TARGETS`, `FILTERS_BY`) · `Page` — what the site shows (`FEATURES`, `COVERS`, `LINKS_TO`).

A path proves the link exists, not that the far end breaks: `03`/`05` report objects, `02` returns a modeled missing-field contract match only when the listing's marketplace has a connected feed with a required mapping for that category, and `01` returns the bounded neighbourhood with distances — **context, not breakage**, as the MCP tool labels it. The synthetic store has no marketplace rejection diagnostics, so query `02` does not establish why any listing was rejected.

## The store in numbers

| Metric | Value |
| --- | --- |
| Nodes | **1,667** — 600 products, 769 listings, 175 pages, 34 feed mappings, 38 rules/campaigns/segments, 51 catalog entities |
| Relationships | **3,735** |
| Store file | `store/catalog.rl` — **1.1 MB**, single file, committed |

| Query | Rows | Median |
| --- | --- | --- |
| 01 neighbourhood | 476 | 206 ms |
| 02 marketplace-scoped contract matches | 8 | 7.1 ms |
| 03 invisible inventory | 151 | 9.1 ms |
| 04 merge impact inventory | 15 | 1.2 ms |

Timings from a 2013 AMD A4-4020 — the floor, not the ceiling; scaling measured separately ([limitations](docs/limitations.md)).

## Evidence and engineering proof

Every number here comes from a run, not from typing. `make verify` — eleven gates over query outputs, MCP/CLI parity, baselines, injection safety, determinism — ends `== verify: OK ==`; `make golden` freezes outputs byte for byte; `check-claims` reconciles README against the live server (**1,667 · 3,735 · 600 products · 553** · gate and tool counts) and the engine pin ([`docs/versions.md`](docs/versions.md)); `check-committed` opens the committed store **before** any rebuild; CI asserts a clean tree.

## When not to use Cascade

[The full list](docs/limitations.md). Condensed: synthetic catalog, no live integrations, the seven queries are the product, the undirected neighbourhood query stops at 4 hops, current-state graph, no semantic search, one writer per store. Two matter most: **no evidence means no rows**, and **absence of impact is not proof of safety** (query `03` prints what's missing).

## How this maps to the judging criteria

- **Creativity** — an e-commerce *operations* change-impact graph: none of the gallery's 96 entries works on catalog/feed operations.
- **Relate and connected context** — single-file store, seven Cypher checks, five read-only MCP tools; neighbourhood queries show stored connections, while `make report` separately computes the modeled direct-impact verdict.
- **Functionality and completeness** — eleven gates from a fresh clone; report, demo, viewer and the store work with no extra setup.
- **Usefulness** — the weekly spreadsheet conversation moved into a graph; the verdict pastes into a ticket.
- **Documentation and reproducibility** — this README; `docs/` (agent transcript, form inventory, competitor analysis, limitations); seed-42 generator; synthetic-data disclosure.

## Where the data lives

`store/catalog.rl` (committed store) · `data/load.cypher` (generated, seed 42) · `data/demo_params.json` (demo SKU and category pair). The dataset is **synthetic** — realistic structure, deliberate defects, no real business data (see [limitations](docs/limitations.md)) — and the generator ships here so every row can be audited. Defects are planted and asserted: 47 products lack `gtin`; the generator marks 6 of them discontinued and fully delists them, so queries `05`/`07` exclude those and retain 41 active/pending products with missing-field contract matches (59 product × feed matches). This status-based set is not an actual feed-sync schedule or eligibility signal. The 553 products carrying `gtin` remain the negative control; orphans and invisible stock (`03`), overlapping price rules (`04`), and an expired promo (`06`) are also planted.

## Use this template, add your case

Point the shape at your own catalog: change the generator (`scripts/generate_data.py`, seed 42) and `data/demo_params.json`, adjust the seven questions — each one copyable statement — and the report lands in a ticket as markdown.

`make report`, `make demo`, `make viewer` and `make check-claims` only read `store/catalog.rl` — the trailing `normalize --check` cannot modify anything. The writers are explicit: `make store` rebuilds the synthetic catalog and says so; `make verify` and `make golden` rebuild it **on purpose** — regenerability is the test — so never point them at a store holding your own data; CI turns store-versus-generator drift red.

Not my pattern alone — [`jexp/relate-ideas`](https://github.com/jexp/relate-ideas) collects it as **Code Graph**; Cascade applies it to **e-commerce catalog and feed operations**. Growing past one file is a change of address, not a rewrite: the same Cypher runs on Neo4j / Neo4j Aura over **MCP, Bolt or HTTP**.

**Licenses.** [MIT](LICENSE) here. **cytoscape.js** (MIT) is vendored; **Relate** and **`relate_db`** are **Apache-2.0**, installed by you, not vendored; the demo's voice is **Kokoro-82M** (Apache-2.0); the viewer embeds no fonts. The demo video, music and screenshots are this project's own work.

*Neo4j and Cypher are trademarks or registered trademarks of Neo4j, Inc. or its subsidiaries in the United States and/or other countries. Used here only to identify the product this project runs on.*

Built with AI assistance under the owner's direction — design, code, tests and docs — while **no AI runs inside the product**: every runtime answer is deterministic Cypher against the store, and where a model and the graph disagree, the graph wins (`docs/limitations.md`).
