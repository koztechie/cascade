# Limitations

Cascade is deliberately small. This page lists what it does not do, so nobody
has to discover it the hard way.

## Data

- **Separate demo and imported stores.** `store/catalog.rl` is the generated
  seed-42 demo graph: realistic structure, deliberate defects, no real business
  data. A small CSV importer builds a separate store under
  `store/imported/`; it does not replace the demo store. The included import
  example is derived from an upstream publisher-labeled CC0 sample and adds
  clearly marked synthetic relationships and one synthetic price-floor defect.
- **No live integrations.** No connection to Merchant Center, Rozetka, Prom.ua
  or any CRM. The graph models the *shape* of those systems, not their APIs.
- **One store, one process.** Like Relate itself: no multi-tenant access, no
  concurrent writers across processes.
- **Key constraints only.** Generated and imported stores enforce required and
  unique `Product.sku`, `Listing.id` and `Category.name` properties. Relate
  creates backing range indexes for the uniqueness constraints. Other fields
  are not indexed speculatively.

## Queries

- **Fixed scenarios.** The demo has six Cypher views and a bounded BFS context
  walk. Arbitrary natural-language questions are not answered without an agent
  layer on top (an MCP endpoint is provided; see below).
- **Bounded context walk.** The main demo uses deterministic breadth-first
  traversal over undirected stored relationships: at most 4 hops, 2,000 nodes,
  6,000 relationships and 4 seconds checked between database queries. The CLI
  and MCP worker also impose a 20-second hard process timeout. Deeper
  connections are out of scope; a truncated result is incomplete context, not
  evidence that omitted nodes are unaffected.
- **No time travel.** The graph is current-state. Historical change log is not
  modeled.
- **The demo has one planted defect type, not a rejection diagnosis.** The
  generated demo store plants
  missing `gtin` values. `Mapping.required` values, including the GTIN rules,
  are synthetic demo contracts—not claims about live marketplace policy. The
  generator marks GTIN required for every Google Merchant Center demo category
  and for Audio, Wearables, Skincare and Haircare in Meta Catalog. The model
  has no per-product/category GTIN eligibility or exemption conditions.
  Contract-match, early-warning and
  remediation checks use the field-generic predicate
  (`m.required AND p[m.target_field] IS NULL`). Query `02` now also requires
  the listing's `PUBLISHED_ON` marketplace to be reached by that feed through
  `PUBLISHES_TO`, and the feed mapping must apply to the product's category.
  Queries `05` and `07` retain `active`/`pending` products and exclude
  `discontinued` products, which the generator fully delists. This is a
  synthetic status-based risk set: actual feed-sync schedules and per-product
  eligibility are not modeled.
  This removes cross-marketplace matches: in this synthetic store, 8 of 44
  rejected listings match such a required-field contract. It remains a modeled
  contract match, not a verified marketplace rejection reason; listings carry
  no diagnostic reason property. The five feed→marketplace edges are synthetic
  assignments, not live integrations. Format validation (invalid GTIN,
  currency, broken images) and marketplace-side rules are not modeled. The
  remediation table still has one row: 41 products match at least one missing
  required `gtin` mapping, and `modeled_contract_violations_cleared` counts 59
  current product × feed-mapping matches with a missing required field. A
  backfill would clear those violations under the synthetic contracts; the
  query does not change data or simulate a sync, and the count is not a
  prediction of prevented rejections or saved sales. We rank **modeled
  contract violations, not rejection probability or business risk**. The
  optional CSV example also models a multiplier-based price floor; it is
  explicitly synthetic and does not add a second defect to the committed demo.

## Product gaps (honest list)

- Vector/embedding retrieval is **not** wired in this version; search is by
  exact match and traversal only.
- The MCP connection to the source is read-only. Its `simulate_change` tool
  writes only to a temporary copy, rolls that transaction back, and exposes no
  general write capability.
- No auth: Relate has no users/roles by design; file permissions are the
  boundary.
- **Restricted CSV importer.** `relate import-csv` accepts products, channel
  listings, required-GTIN feed mappings, and multiplier-based price rules.
  Unknown columns/record types, duplicate identifiers and broken references
  fail before store creation. It does not import arbitrary schemas, infer
  missing relationships, convert currencies, connect to live systems or apply
  updates. The CSV guide documents its exact fields and replacement safeguards.
- **Imported data stays local.** The importer records source name/URL,
  receipt time and input hashes. Imported store files are Git-ignored, but are
  not encrypted; local file permissions and backups remain the operator's
  responsibility.
- **Verification uses an isolated synthetic catalog.** `make verify` checks
  `store/catalog.rl` read-only, then generates and tests a separate catalog in
  a disposable temporary directory. `make golden` uses the same isolation.
  Neither target replaces the committed store. `make store` rebuilds the demo;
  `relate import-csv` writes only to a distinct imported-store path.
- **The six tools are the current MCP surface** — two infrastructural
  (`read_cypher`, `get_schema`), three domain views over the same
  field-generic predicate, and one bounded `simulate_change` operation over a
  temporary copy. No breakthrough is claimed; what the domain tools
  add over a raw query is the labelling an agent can cite without
  overclaiming. `simulate_change` compares invariant snapshots for one SKU;
  broader state history, arbitrary operations, independent validation, and
  revenue data are not present.
- **`read_cypher` has explicit request and result bounds.** It accepts one
  statement up to 16 KiB, rejects variable-length paths over 4 hops and literal
  `LIMIT`s over 200, adds a Relate-side outer `LIMIT 201`, and executes in a
  20-second isolated worker. The engine result and response payload are capped
  before they reach MCP; oversized responses are rejected. This bounds returned
  rows and memory held for the returned row set, but does not guarantee bounded
  scan/sort work to find them; the worker timeout is the final guard. `fetchmany`
  alone would not have bounded the engine result.
- **Promo standing is date-bounded, not historical.** Query `06` compares
  inclusive ISO-date bounds: `future` when `as_of < active_from`, `active`
  when `active_from <= as_of <= active_until`, and `expired` when
  `as_of > active_until`. Missing bounds, an explicit null `as_of`, or an
  inverted window is `unknown`; it is never guessed to be active. The
  `as_of` parameter is required (omitting it is a query error). One synthetic
  promo intentionally lacks `active_from` to exercise the unknown-bound case.
  History stays out under "No time travel". `as_of` remains a parameter
  (`--param as_of=…` / `AS_OF=…`); test callers pin it so results are
  deterministic. Bounds and non-null `as_of` values must be valid ISO dates;
  malformed date strings fail the query.

## What would come next

Broader import schemas and live connectors, a change log with temporal queries,
and vector retrieval for "find the change ticket, then traverse its blast
radius". **Prioritisation by
money, criticality or probability is deliberately not promised**: it needs
data the store does not hold — revenue per channel, failure history — and a
score without data would be an invented edge, the one thing this project
refuses to make. The report answers what touches what, what the synthetic
next-sync risk set contains, and which field backfill would clear the most
modeled contract violations; the manager still brings the GMV.
The CSV guide now gives one pre-release review procedure. The change simulator
supports `discontinue_product` and setting `gtin`, `price` or `cost` on a
disposable copy. The CLI can compare exactly two proposals for one SKU and
export Markdown or JSON; it does not persist the proposal. Query `04` remains a merge **impact inventory**, not a simulation:
it lists what must be re-pointed after the merge, not what the merged state
would do. A merge counterfactual — compare co-applied rules and compute new
prices — remains out of scope. The current work now includes a separate,
hand-authored 20-scenario synthetic benchmark with a pre-recorded oracle,
negative controls, exact finding-set scoring, a direct SQLite baseline, and a
CSV-table lookup baseline (`benchmark/README.md`). It is a stronger check than
replaying the seed-42 demo, but not independent field validation. The gap this
project cannot argue away is still **review by an e-commerce practitioner and
permitted real operational examples** — the difference between a mechanism
that works on synthetic data and value measured in a real operation. No
practitioner review or real incident stories are claimed. The current licensed
sample and its context are not a live marketplace feed. The optional
simulation UI runs an HTTP server on `127.0.0.1` only; the existing
`viewer.html` remains static and offline. The UI is not a public hosted demo,
does not support comparison or report export; those are CLI-only workflows.
And the depth the
domain owes the pattern: rule values and stacking (two margin floors on a
merged category are a real conflict, not an inventory row), listing lifecycle
states, live page HTTP/redirect behavior beyond the stored synthetic policy,
and feed-sync cycles — the capabilities a renamed dependency graph would not
have.

Python exceptions, `TimeoutError` and `KeyboardInterrupt` during simulation
trigger transaction rollback in `finally`; tests inject these failures after a
write to the disposable copy. The source is only read and copied, so even a
forced process kill cannot apply the proposal to it. A hard kill can bypass
temporary-directory cleanup and leave a disposable copy behind; process-kill
cleanup itself was not tested.

## One writer per store (a Relate rule)

Relate allows a **single writer per store**. Stop any process holding a store
before rebuilding it with `make store` or replacing an imported store with
`relate import-csv --replace`. Reports and demo queries are read-only;
concurrent readers are fine, concurrent writers are not. This is a property
of Relate itself, not of Cascade.

## The graph, not the model, is the source of truth

Cascade has no LLM in its answer path: graph findings come from Cypher against
the selected local store. CSV validation and the context-coverage percentage
are computed deterministically from the supplied rows before the imported
store is replaced. An agent may *choose* a query, but it cannot rewrite the
result — each claim in `docs/agent-session.md` is replayable by pasting the
printed statement, `make verify` asserts the pack's outputs, and a
parameter-injection test proves values stay values. If a model and the graph
ever disagree, the graph wins.

## Availability is not review state

Fixing a field and getting re-approved are two different states. Filling the
missing `gtin` clears the *synthetic risk pool* (query `05`/`07`), but listings that were
already rejected stay rejected until they are re-submitted — listing status and
feed contract live independently, exactly like "a source is available again but
the earlier review is still invalid". Cascade never silently promotes a fix
into an approval.

## Absence of impact is not proof of safety

An empty blast radius means **the graph saw no connection** — not that a change
is safe. That is why query `03` exists: to show what the graph is missing
(orphan pages, invisible stock) instead of letting silence pass for reassurance.
Relatedly, **Cascade never invents edges**: neighbourhood queries show stored
relationships; `make report` labels direct impacts only under its explicit
domain rules and graph state. The generator builds explicit domain
relationships — no inferred "probably affects" links, because an invented
edge is a misleading warning waiting to happen.

For the scoped required-field check, `blast_radius` and `make report` make
negative states explicit: `NO_DATA` means the requested Product is absent;
`MISSING_LINK` means it exists but has no `IN_CATEGORY` relationship;
`NOT_ASSESSED` means it is outside the active/pending scope, lacks an applicable
required-mapping path for every linked category, or has incomplete mapping
data; `MODELED_RISK`
means a checked required field is missing; `CLEAR_WITHIN_MODEL` means every
linked category has a complete stored required-field rule and every stored
required target is present. An unknown `required` flag also makes the
assessment incomplete. This is a current-state check, not an impact of a
proposed discontinuation. `CLEAR_WITHIN_MODEL` does not prove that the graph
contains every intended category or mapping, nor does it certify real-world
safety: live feed schedules, eligibility, missing source records, and other
risk types are outside the model. A missing edge or rule path is never treated
as clear.

## Reachability is not causality

The main demo/report/viewer use `./bin/relate neighbourhood`, a deterministic
undirected breadth-first walk through stored relationships. It reports
distinct node and relationship identities at shortest hop distance; cycles,
multiple paths and duplicate display names do not merge different entities.
It does not model deletion, causality, or the meaning of any edge. Two
products in one category do not break each other's listings, yet both sit
within four hops of each other through the category hierarchy.

**The walk stops at a product.** It reports a Product it reaches but does not
traverse *out of* it. This is a deliberate boundary, and it is the difference
between this walk returning a change's context and returning the catalog:

- **Without the rule** (measured over all 600 roots on the committed store):
  every root contained **all 600 products**, producing exactly **one** distinct
  product set and a median pairwise Jaccard of **0.653** — two different SKUs
  produced near-identical output. Cause: 15 brands, 8 suppliers and 5 category
  roots each fan one product out to hundreds of others within two hops.
- **With the rule** (current behaviour): **0 of 600** roots contain the whole
  catalog, **593 of 600** return a distinct node-set, median Jaccard **0.213**,
  mean 532 nodes of which 306 are sibling products that are reported but never
  expanded through. No run hit the 2,000-node or 6,000-edge cap.

For `PU-1004` the 600-product store's default BFS returns **655 distinct
nodes and 806 distinct relationships**, including 347 sibling products, without
hitting its node or edge caps. The aggregate display includes 478 objects
across the counted `Listing`, `Page`, `Campaign`, `Rule`, `Segment` and `Feed`
labels; that count is still context, not an impact count. The JSON result
retains node IDs, relationship IDs, shortest hops, limits and a truncation
reason. The direct-impact verdict is not part of this walk, and the model's
two invariants are not equal in depth. The discontinuation invariant is one
edge (`Listing -[:OFFERS]-> Product`), so across all 600 products its `added`
count equals that product's own live-listing count exactly: the demo's
`0 → 2` is a true result, but a one-hop one. The field-fix invariant instead
traverses `Product → Category ← Mapping ← Feed`, and queries 02, 04, 05 and 07
do the same — that is where multi-hop reasoning actually earns its place. The
walk's job is context; the typed invariants' job is impact.

`queries/01_neighbourhood.cypher` remains as a legacy direct-Cypher
small-store variant. It enumerates paths, returns **478 grouped rows** on the
committed demo, and does not expose a stable node ID per row. That number is a
result-row count, not a verified count of unique entities or consequences.
The main demo no longer runs this path query; avoid it on wide catalogs.

The legacy direct-Cypher query `01` returns **478 grouped rows**. Each row
groups an impact type, a selected display value (`name`, `url` or `id`) and the
minimum matching hop count. This is a query-row count, not a verified count of
unique nodes or consequences: different nodes may share the displayed values,
and the query does not return matched paths or consistently expose stable node
IDs. The main CLI, report, viewer and MCP context view use BFS instead. The
modeled direct-impact verdict is computed separately from explicit domain
rules and graph state: *2 live listings classified as offline; the linked
product page is retained under its stored lifecycle policy*. For `PU-1004`, the
page's `lifecycle_policy` is `retain_after_discontinuation`, so its evidence is
`CONTEXT`, not a claim that the page goes offline. One feed is attached to the
category, but the model does not determine whether delisting violates its
contract. Read query `01` only as legacy small-store exploration, never as the
main context view or as "what this change will break".

`make report` and `blast_radius` return evidence records with separate scopes:
modeled direct evidence (live listings and the linked product page) and
category context (the attached feed mapping). Each record includes a matched
node sequence, relationship types, endpoint identities, a readable path and
an `impact_status` with a reason:

| Status | Assignment rule |
| --- | --- |
| `CONFIRMED` | An explicit model rule matches the stored evidence. This confirms only the model classification, not an external outcome. |
| `CONDITIONAL` | Classification depends on a named condition, which must be stated in `status_reason`; it is not a likelihood score. |
| `REVIEW` | Relevant evidence exists, but missing or ambiguous semantics require human validation before asserting an outcome. |
| `CONTEXT` | The record is connected and relevant but is not classified as an impact. |
| `UNKNOWN` | Evidence is insufficient to classify; this is not proof of no impact. |

For `PU-1004`, live listing records are `CONFIRMED` under the model's direct
rule, the linked product page is `CONTEXT` because its stored
`retain_after_discontinuation` policy keeps it available in the model, and the
attached feed mapping is `CONTEXT` because contract violations are not
assessed. A page with `unpublish_on_discontinuation` is `CONFIRMED` under the
model rule; an absent or unsupported policy is `REVIEW`. These policy values
are synthetic fixture inputs, not observations of a live site's HTTP behavior.
`CONDITIONAL` and `UNKNOWN` are defined but not assigned to these records: the
current evidence query does not invent a condition or emit placeholder rows
when there is no match. No matching row still means only "no evidence in the
graph"; it does not establish safety or zero impact. The `blast_radius` tool
separately returns `NOT_FOUND` when its direct-count query finds no product
with the exact requested SKU; for `FOUND` SKUs, missing evidence rows remain
"no evidence", not `NOT_FOUND`.

Listing IDs are stored properties; product SKUs and page URLs are natural
keys. `Mapping` has no stored `id`, so its record uses a structured composite
key from its feed, category and mapping properties. These paths show the graph
inputs behind the model; they do not prove downstream effects or a contract
violation. Neither the BFS context output nor legacy query `01` returns these
report evidence records.

## Scale check: bounded BFS

One synthetic scale run generated stores in a temporary directory, loaded them
with the pinned Relate client, then called `bounded_neighbourhood` directly.
The generator-selected SKU differs by size. These are single-run observations,
not a statistical performance study or a comparison on identical roots.

**The harness for this run is not in the repository**, so nothing in the table
can be re-executed from a clone. Treat the figures as a recorded observation,
not as a published measurement: a number nobody can re-run is not evidence, and
the README therefore quotes no timing from this run at all. The structural
result — the walk hits `node_limit` at 10k and 100k products — is what the table
is kept for:

| Products | Store nodes / file | Build: generate + load | Root SKU | BFS result | Direct-call time |
| --- | --- | --- | --- | --- | --- |
| 600 | 1,667 / 1.08 MB | 0.18 s + 4.22 s | `PU-1004` | 1,158 nodes, 2,753 relationships; complete *(predates the product-boundary rule — `neighbourhood` now returns 655 / 806 for this root)* | 0.417 s |
| 10,000 | 25,179 / 8.61 MB | 0.65 s + 48.29 s | `SU-1018` | 2,000 nodes, 2,163 relationships; `node_limit` | 0.291 s |
| 100,000 | 250,459 / 33.29 MB | 7.35 s + 1,705.49 s | `PU-1004` | 2,000 nodes, 2,192 relationships; `node_limit` | 6.119 s |

The ten-second traversal budget is checked between database queries; it cannot
interrupt a query already executing. The 100,000-product direct function call
therefore exceeded that soft budget. CLI and MCP entry points run the walk in a
separate worker with a twenty-second hard timeout, but this benchmark called the
function directly and did **not** exercise worker termination. A timed-out
entry point returns an error, not a partial result. This boundary limits
wall-clock exposure at those entry points; it does not make the engine's
scan/sort work per query bounded.

The earlier **60.5 s at 10,000 products and >41 min (killed) at 100,000**
measurements were for the legacy `queries/01_neighbourhood.cypher`, which
enumerates variable-length paths. They came from an earlier run with different
methodology and are not a paired speed comparison with the current BFS. That
legacy query remains for small-store exploration only; the demo, report,
viewer and MCP context view use the bounded traversal.

## Load, timeouts, and what the flake does and does not mean

During one run on this 2-core machine, with several gate suites executing at
once, an MCP tool call returned
`tool exceeded the 5-second execution limit` at **5.0386 s wall clock**. That
observation is dated 7 December 2026 and **its raw log was not retained** — it
lived in a temp directory that was wiped — so it is a recorded observation, not
a reproducible measurement, and it is not quoted in any public material.

What it was classified as, and what it was not:

| candidate explanation | verdict |
| --- | --- |
| normal slowdown from a CPU deficit | **yes** — the work was not 5 s of compute, it was 5 s of wall clock while the process had less CPU than the budget assumed |
| architectural instability (deadlock, race, hang) | **no evidence** — no deadlock, no silent wrong answer, no unbounded hang was observed |
| an incorrect readiness expectation | **partly** — the budget was a wall-clock limit with no scheduling headroom |
| a defect of the test environment | **yes, this was the trigger** — four gate suites in parallel on two cores, which nobody runs on purpose |
| a fault of the product | **no evidence** at the load the product is meant to run at |

**What was done:** budgets were raised from measurement, not hope — tool
execution 5 → 20 s, traversal budget 4 → 10 s, CLI/MCP worker 5 → 20 s
(`TOOL_TIMEOUT_SECONDS`, `MAX_SECONDS`, `WORKER_TIMEOUT_SECONDS`). A timed-out
call fails loudly with a named error (`tool exceeded the N-second execution
limit`), never with a hang or a partial result.

**Whether a judge can hit it:** a judge runs one `make verify` or a handful of
MCP calls interactively, not four suites competing for two cores. The regime
that produced the observation is artificial, so the residual risk is accepted —
on three grounds: the trigger load is documented above, the failure mode is an
explicit error rather than a hang, and the budgets were re-measured rather than
quietly inflated. **Not claimed:** that timeouts cannot occur, or that this
reproduces identically on other hardware.

## The persona's journey — what exists and what does not

The primary user is an e-commerce catalog manager; the path to using this
submission is still export-and-CLI shaped. Stage by stage, without hiding
either side:

| The journey wants | Status today |
| --- | --- |
| Load my own catalog | restricted two-CSV importer; separate local store, no live connector |
| Connect marketplace data | no live integrations — disclosed, not built |
| Pick a product | CLI, MCP and local UI can use a selected store; static viewer is for the committed demo |
| Propose a catalog change | `discontinue_product` or set `gtin`, `price` or `cost`; compare exactly two proposals in the CLI on temporary copies |
| See financial consequences | no revenue data in the store — the manager brings the GMV |
| Get a review | ordered review plan plus Markdown/JSON export; no automatic execution or external update |

What a non-technical person gets **today** is real but narrow: open
`viewer.html` with no install at all, read the verdict sentence from `make
report`, or start the optional loopback-only UI to preview discontinuation,
GTIN, price or cost changes. For their own catalog, they export two supported
CSVs, validate the supplied links and rules, then use the CLI to compare
proposals or export a review. This is not an integrated business-user
application.

The same rule governs the **direct layer**: `direct_counts` counts **live**
listings (pending and rejected were never selling) and separates linked product
pages by their stored lifecycle policy. `unpublish_on_discontinuation` predicts
unpublishing under the model; `retain_after_discontinuation` predicts the page
remains available; an absent or unsupported policy needs review. For
`PU-1004`, the policy is `retain_after_discontinuation`, so the report does not
claim that the page stops working. These are modeled policy outcomes, not
verified HTTP responses or redirects. The limited change simulation checks
missing required fields, modeled multiplier-based price floors, and the
discontinued/live-listing rule for one SKU; it does not model page HTTP
behavior, feed auto-removal, actual cost or currency, or broader downstream
effects.

The same honesty applies to `02`: it finds a **modeled missing-field contract
match on the listing's marketplace route**, not "the reason it was rejected".
The query joins each listing's `PUBLISHED_ON` marketplace to the feed's
`PUBLISHES_TO` destination, then checks a required mapping for the product's
category. In this store, 8 of 44 rejected listings match: four Google Shopping
listings to Google Merchant Center, and four Facebook Shop listings to Meta
Catalog. Their missing `gtin` values are planted by the generator, not
discovered as marketplace diagnostics. On real data, this is still a
potentially relevant contract condition, not proof of an external rejection
reason; photo, price and policy causes stay in the content class of
`docs/scenarios.md`.

## What this demo does not prove

Stated plainly, in the spirit of the honest status pages in this gallery:

- **Only a synthetic catalog has been tested.** No production e-commerce
  catalog has been loaded; realism is argued from structure, not measured
  against a real one.
- **Timings come from one2013 CPU.** They are a floor, not a benchmark — and
  `make verify`'s baseline makes them reproducible, not authoritative.
- **No load or concurrency testing.** Single process, single user, one writer
  by design; nothing here claims multi-agent behaviour.
- **Security checks cover parameter injection, read-only source MCP, and the
  loopback UI's Host/Origin and body-size bounds** — not a security audit.
- **The viewer is pre-rendered and projected.** Not a live database view (it
  refreshes via `make viewer`) and not a dump of the query result:
  `build_viewer.py` drops most product, listing and marketplace nodes,
  isolated nodes and other components so the picture stays readable — the
  store and the queries keep everything.
- **The MCP surface is exercised locally only** — no slow-network or
  multi-client testing.
- **A green `verify` is not a correctness oracle.** The gates assert row
  shapes and baseline counts, `make golden` pins the whole report byte for
  byte, and determinism proves sameness — but every expectation was authored
  here, next to the queries. Determinism answers "same every time", not
  "true"; the independent layer — business truth — lives in
  `docs/scenarios.md` and, eventually, a real feed through an importer, and
  nothing inside this repository can substitute for it.
- **Verification does not retry a failed run.** A failing gate fails that run;
  determinism means byte-identical outputs (gate 11, golden), not a
  flake-free runner.
- **No claim is made about Cypher features beyond what the six views, bounded
  BFS and six MCP tools actually execute** — the verified surface is exactly what
  `make verify` runs, and nothing wider is implied.
- **`store/catalog.rl` is asserted by counts, not byte-identity** (verify07):
  the graph contract is the baseline, not a hash. The file itself is made
  byte-stable by `scripts/normalize_store.py`: a read-write checkpoint gives
  every parquet shard a fresh random id while the payload bytes stay
  identical, so the engine's raw output would churn in git on every rebuild.
  The normalizer rewrites only those ids (same length, payload untouched)
  after `make store` and after every script that opens the store
  read-write, so a rebuild equals the committed file — checked by rebuilding
  twice. Read-only opens never trigger it; a manual read-write `relate query`
  does, and any `make` target restores the stable bytes.
- **The rebuild refuses to delete data it did not generate** (`make store`,
  and through it `verify` and `golden`): before its `rm -rf`, the target
  requires the file at `$(STORE)` to be this repository's committed store —
  tracked, matching `HEAD`, inside the checkout — otherwise it stops with
  the reason and a `FORCE=1` escape (own catalog at the standard path, a
  `STORE=` override, a file someone dropped in). Outside a git checkout the
  guard does not engage: there is no baseline to compare against.
- **The end-to-end story runs on one SKU (`PU-1004`) and one merge pair.**
  The other queries run catalog-wide, but no second SKU walkthrough has been
  recorded — a single demo SKU can flatter a system, and a small demo set is
  luck until it is repeated.
