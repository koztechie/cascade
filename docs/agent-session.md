# Agent session transcript — Cascade × Relate MCP

**Recorded:** 21 November 2026, live (not simulated) through the MCP server
configured in `opencode.json`:

> This is a historical transcript of the submitted model and early agent
> session, not a current-state report. Dated corrections below supersede its
> original summary where the model or evidence changed.

```text
./bin/relate serve --mcp stdio --database store/catalog.rl --read-only
```

**Tools the agent has:** `get_schema`, `read_cypher` (read-only; rows capped at
200 with a truncation marker). The agent reads the schema itself and writes its
own Cypher — no queries are pre-baked into a prompt.

---

## Scene 1 — "What breaks if we stop selling PU-1004?"

**Human:** What breaks if we stop selling PU-1004?

**Agent → `get_schema`** (excerpt of the result):

```text
12 node types: Listing(769), Product(600), Page(175), Mapping(34), Category(17),
Brand(15), Rule(15), Campaign(15), Supplier(8), Segment(8), Marketplace(6), Feed(5)
13 relationship types: OFFERS, PUBLISHED_ON, IN_CATEGORY, HAS_BRAND, SUPPLIED_BY,
HAS_MAPPING, APPLIES_TO, TARGETS, FILTERS_BY, FEATURES, COVERS, LINKS_TO,
HAS_SUBCATEGORY
```

**Agent → `read_cypher` #1 — impact summary (own query):**

```cypher
MATCH (p:Product {sku: $sku})-[*1..4]-(x)
WHERE x:Listing OR x:Feed OR x:Rule OR x:Campaign OR x:Page OR x:Segment
RETURN labels(x)[0] AS impact_type, count(DISTINCT x) AS nodes
ORDER BY nodes DESC
```

```text
Listing 381 · Page 56 · Rule 15 · Campaign 15 · Segment 8 · Feed 1
```

> Honest note: the first draft of this query counted *paths*, not distinct
> nodes, which inflated the numbers. The agent corrected itself to
> `count(DISTINCT x)` before answering. The 381 reachable listing nodes include
> two direct offers of PU-1004; the remaining listings are neighbouring
> context. `make report` separately models the two direct listings as offline.

**Agent → `read_cypher` #2 — direct listings (own query):**

```cypher
MATCH (l:Listing)-[:OFFERS]->(p:Product {sku: $sku})
RETURN l.id AS listing, l.platform AS platform, l.status AS status
ORDER BY l.platform
```

```text
L-0004-0 | Google Shopping | live
L-0004-1 | Rozetka         | live
```

**Agent → `read_cypher` #3 — pages and price rules (own query):**

```cypher
MATCH (p:Product {sku: $sku})-[:IN_CATEGORY]->(c:Category)
OPTIONAL MATCH (pg:Page)-[:FEATURES]->(p)
OPTIONAL MATCH (cp:Page)-[:COVERS]->(c)
OPTIONAL MATCH (r:Rule)-[:APPLIES_TO]->(c)
RETURN DISTINCT c.name AS category, pg.url AS product_page,
       cp.url AS category_page, r.name AS rule
```

```text
Sneakers | /p/pu-1004 | /c/sneakers | Sneakers margin floor
Sneakers | /p/pu-1004 | /c/sneakers | Sneakers winter promo -15%
```

**Agent → `read_cypher` #4 — feed contract (own query):**

```cypher
MATCH (p:Product {sku: $sku})-[:IN_CATEGORY]->(c:Category)
      <-[:APPLIES_TO]-(m:Mapping)<-[:HAS_MAPPING]-(f:Feed)
RETURN f.name AS feed, m.target_field AS contract_field, m.required AS required
```

```text
Google Merchant Center | gtin | true
```

**Agent → `read_cypher` #5 — campaigns and segments (own query):**

```cypher
MATCH (p:Product {sku: $sku})-[:IN_CATEGORY]->(c:Category)
OPTIONAL MATCH (ca:Campaign)-[:TARGETS]->(c)
OPTIONAL MATCH (sg:Segment)-[:FILTERS_BY]->(c)
OPTIONAL MATCH (p)-[:HAS_BRAND]->(b:Brand)
OPTIONAL MATCH (ca2:Campaign)-[:TARGETS]->(b)
OPTIONAL MATCH (sg2:Segment)-[:FILTERS_BY]->(b)
RETURN collect(DISTINCT ca.name) AS category_campaigns,
       collect(DISTINCT sg.name) AS category_segments,
       collect(DISTINCT ca2.name) AS brand_campaigns,
       collect(DISTINCT sg2.name) AS brand_segments
```

```text
category_campaigns: ["Sneakers / Viber", "Sneakers / Email (SendPulse)"]
category_segments:  ["Sneakers viewers 30d", "Win-back 180d"]
brand_campaigns:    []   brand_segments: []
```

### Answer (agent)

**Agent's connected-context analysis (paths show links, not proof of breakage):**

| Connected data | Concrete | Relationship path (connectivity evidence only) |
| --- | --- | --- |
| Listings offering PU-1004 | `L-0004-0` Google Shopping (live), `L-0004-1` Rozetka (live) | `(:Listing)-[:OFFERS]->(:Product {sku:'PU-1004'})-[:PUBLISHED_ON]->(:Marketplace)` |
| Product page linked to PU-1004 | `/p/pu-1004` | `(:Page)-[:FEATURES]->(:Product {sku:'PU-1004'})` |
| Category page linked to Sneakers | `/c/sneakers` | `(:Page)-[:COVERS]->(:Category)<-[:IN_CATEGORY]-(:Product)` |
| Synthetic feed contract for Sneakers | The Google Merchant Center demo mapping marks `gtin` required (`required: true`) | `(:Feed)-[:HAS_MAPPING]->(:Mapping {target_field:'gtin'})-[:APPLIES_TO]->(:Category)` |

**Attached commercial machinery (affected, not broken):** rules
`Sneakers margin floor`, `Sneakers winter promo -15%`; campaigns
`Sneakers / Viber`, `Sneakers / Email (SendPulse)`; segments
`Sneakers viewers 30d`, `Win-back 180d`.

**Neighbourhood (context, not uniformly breakage):** the separate distinct-node
query found 381 listing nodes, 56 pages, 15 rules, 15 campaigns, 8 segments and
1 feed. The two listings offering PU-1004 are direct modeled impacts; the other
reachable objects are context, not evidence of breakage.

**Original one-line version (superseded by the corrections below):** *"The
report models two listings offline, one deadened page and one broken feed
contract; the wider neighbourhood is context, not breakage."*

> **Correction, 4 December 2026:** This recorded summary overstated both the
> page and feed evidence. The two live listings are `CONFIRMED` only under the
> model rule, not externally verified outcomes. The linked product page is
> `REVIEW` because its lifecycle policy is not modeled. The category feed
> mapping is `CONTEXT`; whether delisting violates its contract is not assessed.
> The report and `blast_radius` return scoped evidence with typed paths and
> entity identities; those paths show stored connectivity, not downstream
> effects.
>
> **Lifecycle follow-up, 4 December 2026:** Product pages now carry a synthetic
> `lifecycle_policy`. `PU-1004` uses `retain_after_discontinuation`, so its page
> is `CONTEXT` and the report does not claim it stops working. An unpublish
> policy is modeled separately; missing or unsupported policy remains `REVIEW`.
>
> **Feed-contract follow-up, 4 December 2026:** `Mapping.required` (including
> the GTIN mappings) is synthetic fixture data, not a statement of current
> Google or Meta policy. The model has no product/category-specific GTIN
> eligibility or exemption conditions.

---

## Scene 2 — "Why was this listing rejected?"

**Human:** Why is this listing rejected?

> **Historical result and answer, superseded below:** this transcript used the
> older category-only join. It could pair an Amazon listing with a Google
> Merchant Center or Meta Catalog mapping. Neither those rows nor the former
> “Cause: missing `gtin`” answer were evidence about the listing's marketplace
> or the external rejection reason. The graph contained no marketplace
> diagnostics; the missing field was only a modeled contract condition.

**Agent → `get_schema`** first (fresh), then `read_cypher` contract match (own query):

```cypher
MATCH (l:Listing {status: 'rejected'})-[:OFFERS]->(p:Product)-[:IN_CATEGORY]->(c:Category)
MATCH (f:Feed)-[:HAS_MAPPING]->(m:Mapping)-[:APPLIES_TO]->(c)
WHERE m.required AND p.gtin IS NULL
RETURN l.id AS listing, l.platform AS platform, p.sku AS sku,
       c.name AS category, f.name AS feed, m.target_field AS missing_field
ORDER BY l.platform, l.id
LIMIT 10
```

```text
L-0012-0 | Amazon | QU-1012 | Fitness   | Google Merchant Center | gtin
L-0093-0 | Amazon | VE-1093 | Wearables | Meta Catalog           | gtin
L-0093-0 | Amazon | VE-1093 | Wearables | Google Merchant Center | gtin
L-0123-0 | Amazon | PU-1123 | Audio     | Meta Catalog           | gtin
L-0123-0 | Amazon | PU-1123 | Audio     | Google Merchant Center | gtin
... (10+ rows, every one: missing_field = gtin)
```

**Agent → `read_cypher` — historical contract path (own query):**

```cypher
MATCH path = (l:Listing {id: $id})-[:OFFERS]->(p:Product)-[:IN_CATEGORY]->(c:Category)
      <-[:APPLIES_TO]-(m:Mapping)<-[:HAS_MAPPING]-(f:Feed)
RETURN [n IN nodes(path) | labels(n)[0]] AS node_sequence,
       m.target_field AS missing_field, m.required AS required
```

```text
[Listing, Product, Category, Mapping, Feed] | gtin     | true   ← historical overclaim, not a diagnosis
[Listing, Product, Category, Mapping, Feed] | material | false  ← excluded
```

### Historical answer (agent; overclaim, superseded below)

> **Incorrectly stated as a diagnosis:** “Cause: missing `gtin`.” The stored
> path only showed a missing field beside a required mapping; it did not show
> that the marketplace cited this field as the rejection reason.

**Relationship and contract evidence (example `L-0012-0`, Amazon):**

```text
(:Listing 'L-0012-0')
  -[:OFFERS]->      (:Product 'QU-1012', no gtin)
  -[:IN_CATEGORY]-> (:Category 'Fitness')
  <-[:APPLIES_TO]-  (:Mapping {target_field:'gtin', required:true})
  <-[:HAS_MAPPING]- (:Feed 'Google Merchant Center')
```

**Historical filter behavior:** the same traversal also matches a `material`
mapping with `required: false`, so the agent filters on `required = true`.
That identifies a required-field contract match only; it does not establish
that `gtin` caused the marketplace rejection. The graph has no marketplace
diagnostic record.

---

### Feed-to-marketplace routing correction — 4 December 2026

`Feed` now points to its synthetic destination with `PUBLISHES_TO`. Query `02`
joins each rejected listing's `PUBLISHED_ON` marketplace to that destination,
then checks only that feed's required mapping for the product category. For
example, Amazon listing `L-0012-0` is no longer paired with Google Merchant
Center; no matching feed route is modeled for Amazon.

```cypher
MATCH (l:Listing {status: 'rejected'})-[:OFFERS]->(p:Product)-[:IN_CATEGORY]->(c:Category)
MATCH (l)-[:PUBLISHED_ON]->(mp:Marketplace)<-[:PUBLISHES_TO]-(f:Feed)
MATCH (f)-[:HAS_MAPPING]->(m:Mapping)-[:APPLIES_TO]->(c)
WHERE m.required AND p[m.target_field] IS NULL
RETURN l.id AS listing, p.sku AS sku, c.name AS category,
       mp.name AS marketplace, f.name AS feed,
       m.target_field AS missing_field
ORDER BY marketplace, feed, sku, listing
```

On the current synthetic data, the query returns eight modeled contract
matches:

```text
listing  | sku     | category  | marketplace     | feed                   | missing_field
---------+---------+-----------+-----------------+------------------------+--------------
L-0346-0 | NO-1346 | Wearables | Facebook Shop   | Meta Catalog           | gtin
L-0085-0 | PU-1085 | Audio     | Facebook Shop   | Meta Catalog           | gtin
L-0250-0 | PU-1250 | Audio     | Facebook Shop   | Meta Catalog           | gtin
L-0093-1 | VE-1093 | Wearables | Facebook Shop   | Meta Catalog           | gtin
L-0499-0 | AU-1499 | Sneakers  | Google Shopping | Google Merchant Center | gtin
L-0081-0 | BR-1081 | Haircare  | Google Shopping | Google Merchant Center | gtin
L-0256-0 | NO-1256 | Audio     | Google Shopping | Google Merchant Center | gtin
L-0417-1 | OR-1417 | Fitness   | Google Shopping | Google Merchant Center | gtin
```

This narrows the synthetic condition; it does not establish the marketplace's
actual rejection reason. The store has no diagnostic reason property, and its
missing `gtin` values are planted test data. To diagnose a real rejection,
inspect the relevant marketplace's diagnostic record; Cascade does not contain
or retrieve that evidence.

The `required: true` GTIN values on these mappings are also synthetic fixture
rules, not live marketplace policy. This graph does not model conditional
product-level GTIN eligibility or exemptions.

---

## Why this matters

- A path establishes that stored objects are connected; the separate report
  applies modeled rules to label direct impacts.
- The agent **reads the schema before writing** — labels and relationship types
  come from `get_schema`, not from guesses.
- Everything runs **read-only** through `relate serve --mcp stdio … --read-only`;
  write attempts are refused with `isError` (verified by `make verify`, check 05).
- The whole session ran on a 2013 AMD A4-4020 (no AVX2) through the embedded
  Python client. The repository now uses the pinned embedded client for every
  command; a separately installed official `relate` CLI is not required.
