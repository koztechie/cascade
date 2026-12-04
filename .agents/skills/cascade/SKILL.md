---
name: cascade
description: Query the Cascade e-commerce change-impact graph (Relate by Neo4j). Use when asked what changes may affect connected catalog objects, which rejected listings match a modeled required-field contract on their marketplace route, which products have a modeled missing-field risk at the next sync, or which field backfill would clear the most modeled contract violations. Do not present a missing field as the actual marketplace rejection reason or claim that a remediation prevents rejections; the graph has no marketplace diagnostics or sync simulation.
---

# Cascade — change-impact graph

Single-file Relate store: `store/catalog.rl` (relative to the repository root).

## Tools (read-only MCP, server: `./bin/relate serve --mcp stdio --database store/catalog.rl --read-only`)

1. `blast_radius(sku)` — top-level `FOUND`/`NOT_FOUND` SKU lookup status, then modeled direct impacts + category machinery + bounded 4-hop neighbourhood, each layer labelled honestly.
2. `rejection_causes` — legacy tool name; returns modeled missing-required-field contract matches, not diagnosed rejection causes.
3. `remediation` — ranks modeled required-field contract violations that a
   backfill would clear in the synthetic status-based set. It changes no data
   and does not predict or prevent marketplace rejections.
4. `read_cypher` — generic read-only Cypher (200-row cap).
5. `get_schema` — labels, properties, relationship patterns.

## Rules (non-negotiable)

1. Call `get_schema` before writing any Cypher; never guess labels or relationship types.
2. Prefer the domain tools over raw `read_cypher`.
3. **If a query returns no rows, the answer is "no evidence in the graph" — never invent a result.** Absence of impact is not proof of safety.
   For `blast_radius`, top-level `status: NOT_FOUND` means no exact `Product.sku` match; `status: FOUND` with no evidence means only that this query found no matching evidence.
4. A path shows stored connectivity; it does not by itself prove downstream impact.
5. Modeled direct impacts and the 4-hop neighbourhood are different things: the neighbourhood is context, not breakage.
6. Interpret `impact_status` within the model: `CONFIRMED` is a model-rule match, `CONDITIONAL` depends on the named condition, `REVIEW` needs validation, `CONTEXT` is not an impact, and `UNKNOWN` is insufficient evidence—not proof of no impact. Product-page outcomes follow `lifecycle_policy`: `unpublish_on_discontinuation` is modeled as `CONFIRMED`, `retain_after_discontinuation` as `CONTEXT`, and a missing or unsupported policy as `REVIEW`; none verifies live HTTP behavior.
7. Required-field mappings, including `gtin`, are synthetic demo contracts, not live marketplace policy; conditional GTIN eligibility is not modeled. For rejected listings, describe results as modeled contract matches only. Do not say a missing field caused an actual rejection without the marketplace's diagnostic record; this graph has none.
8. Queries `05` and `07` retain `active`/`pending` products and exclude
   `discontinued` products fully delisted by the generator. Actual feed-sync
   schedules and per-product eligibility are not modeled.
9. One writer per store: never run `make store`, `make demo` or `make report` while an MCP server holds the file.

## Key patterns

- Neighbourhood: `(p:Product {sku:$sku})-[*1..4]-(x)` returns reachable objects; reachability alone is not proof of breakage.
- A modeled contract match: the rejected listing's `PUBLISHED_ON` marketplace must be reached by the feed through `PUBLISHES_TO`; that feed must map a required field for the product's category, and the product must lack that field. The synthetic store has no marketplace rejection diagnostics, so this match does not prove why the listing was rejected.
- The fix: run `remediation` — a `gtin` backfill would clear the matched
  product/feed contract violations in the synthetic active/pending set. This
  ranks current matches; it does not simulate the backfill, predict or prevent
  rejections, or re-submit already-rejected listings.

## Verification

`make verify` (eleven gates) asserts every query's expected output; `make report` prints a paste-into-a-ticket impact report with a one-line verdict.
