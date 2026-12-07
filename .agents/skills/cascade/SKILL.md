---
name: cascade
description: Query the Cascade e-commerce change-impact graph (Relate by Neo4j). Use when asked what changes may affect connected catalog objects, which rejected listings match a modeled required-field contract on their marketplace route, which products have a modeled missing-field or price-floor finding, which field backfill would clear the most modeled contract violations, or what findings a typed catalog change would add or remove. Do not present a missing field as the actual marketplace rejection reason or claim that a remediation prevents rejections; the graph has no marketplace diagnostics or feed-sync simulation.
---

# Cascade — change-impact graph

Generated demo store: `store/catalog.rl` (relative to the repository root).
Imported CSV stores are separate files under `store/imported/`.

## Tools (MCP source connection is read-only; `simulate_change` uses a disposable copy)

1. `blast_radius(sku)` — top-level `FOUND`/`NOT_FOUND` SKU lookup status, a scoped `required_field_assessment`, then modeled direct impacts + category machinery + bounded 4-hop neighbourhood, each layer labelled honestly.
2. `rejection_causes` — legacy tool name; returns modeled missing-required-field contract matches, not diagnosed rejection causes.
3. `remediation` — ranks modeled required-field contract violations that a
   backfill would clear in the synthetic status-based set. It changes no data
   and does not predict or prevent marketplace rejections.
4. `read_cypher` — one read-only statement up to 16 KiB; variable paths are
   capped at four hops, returned rows at 200, and each request runs in a
   twenty-second isolated worker. The row cap does not bound all scan/sort work.
5. `get_schema` — labels, properties, relationship patterns.
6. `simulate_change` — compares required-field, multiplier price-floor and discontinued/live-listing findings for a versioned `ChangeProposal` on a temporary store copy, rolls the transaction back, and returns added/removed/unchanged findings plus a dependency-ordered review plan. It never writes the source store or runs a feed sync.

## Rules (non-negotiable)

1. Call `get_schema` before writing any Cypher; never guess labels or relationship types.
2. Prefer the domain tools over raw `read_cypher`.
3. **If a query returns no rows, the answer is "no evidence in the graph" — never invent a result.** Absence of impact is not proof of safety.
   For `blast_radius`, top-level `status: NOT_FOUND` means no exact `Product.sku` match; `status: FOUND` with no evidence means only that this query found no matching evidence.
   Its `required_field_assessment` distinguishes `NO_DATA`, `MISSING_LINK`, `NOT_ASSESSED`, `MODELED_RISK` and `CLEAR_WITHIN_MODEL`. This is a current-state check, not an impact of discontinuation. The last status means each linked category has a complete stored synthetic required-field rule and all stored targets are present; it does not prove graph completeness or external safety. `NOT_ASSESSED` is not a clear result.
4. A path shows stored connectivity; it does not by itself prove downstream impact.
5. Modeled direct impacts and the 4-hop neighbourhood are different things: the neighbourhood is context, not breakage.
6. Interpret `impact_status` within the model: `CONFIRMED` is a model-rule match, `CONDITIONAL` depends on the named condition, `REVIEW` needs validation, `CONTEXT` is not an impact, and `UNKNOWN` is insufficient evidence—not proof of no impact. Product-page outcomes follow `lifecycle_policy`: `unpublish_on_discontinuation` is modeled as `CONFIRMED`, `retain_after_discontinuation` as `CONTEXT`, and a missing or unsupported policy as `REVIEW`; none verifies live HTTP behavior.
7. Required-field mappings, including `gtin`, are synthetic demo contracts, not live marketplace policy; conditional GTIN eligibility is not modeled. For rejected listings, describe results as modeled contract matches only. Do not say a missing field caused an actual rejection without the marketplace's diagnostic record; this graph has none.
8. Queries `05` and `07` retain `active`/`pending` products and exclude
   `discontinued` products fully delisted by the generator. Actual feed-sync
   schedules and per-product eligibility are not modeled.
9. One writer per store: stop readers before rebuilding with `make store` or replacing an imported store with `relate import-csv --replace`. Reports and demo queries are read-only.
10. A simulation is counterfactual, not an applied change or marketplace outcome. It checks stored required-field mappings, imported multiplier price rules and the discontinued/live-listing rule; it does not validate GTIN format, actual cost, feed schedules, marketplace acceptance or graph completeness.

## CSV import and comparison (CLI only)

- `./bin/relate import-csv --catalog CATALOG.csv --relationships LINKS.csv` builds the separate `store/imported/catalog.rl`; it never targets `store/catalog.rl`. See [`docs/importing-csv.md`](../../../docs/importing-csv.md) for exact fields, supported relationship rows, validation and provenance.
- `./bin/relate compare-changes --database STORE.rl --proposals-file OPTIONS.json` compares exactly two proposals for one SKU. Use `--format markdown|json` and `--output PATH` to export a report; an existing report needs `--overwrite`.
- Context coverage is a structural score, not feed readiness. A finding that no longer matches is not proof that underlying source data was corrected.

## Key patterns

- Neighbourhood: the CLI and `blast_radius` use deterministic BFS over stored relationships, capped at 4 hops, 2,000 nodes, 6,000 relationships and 10 seconds between database queries, with a separate five-second worker timeout; reachability alone is not proof of breakage. A truncated result is incomplete context, not evidence that omitted nodes are unaffected.
- A modeled contract match: the rejected listing's `PUBLISHED_ON` marketplace must be reached by the feed through `PUBLISHES_TO`; that feed must map a required field for the product's category, and the product must lack that field. The synthetic store has no marketplace rejection diagnostics, so this match does not prove why the listing was rejected.
- The fix: run `remediation` — a `gtin` backfill would clear the matched
  product/feed contract violations in the synthetic active/pending set. This
  ranks current matches; it does not simulate the backfill, predict or prevent
  rejections, or re-submit already-rejected listings.

## Verification

`make verify` (twelve gates) asserts query outputs, simulation rollback and CSV-import checks; `make report` prints a paste-into-a-ticket impact report with a one-line verdict.
