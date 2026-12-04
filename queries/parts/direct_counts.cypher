// Shared summary counts for one SKU; these count graph evidence, not verified
// external outcomes. Live listings match the model's discontinuation rule;
// Product-page outcomes depend on lifecycle_policy:
// unpublish_on_discontinuation, retain_after_discontinuation, or review when
// the policy is absent/unsupported.
// Consumers: scripts/report.sh (verdict) AND the blast_radius MCP tool
// (scripts/relate_lib/tools.py) — this file is the single source for both.
MATCH (p:Product {sku: $sku})
OPTIONAL MATCH (l:Listing)-[:OFFERS]->(p)
WHERE l.status = 'live'
WITH p, count(DISTINCT l) AS live_listings
OPTIONAL MATCH (pg:Page)-[:FEATURES]->(p)
RETURN live_listings,
       count(DISTINCT pg) AS linked_product_pages,
       count(DISTINCT CASE
         WHEN pg.lifecycle_policy = 'unpublish_on_discontinuation' THEN pg.url
       END) AS pages_to_unpublish,
       count(DISTINCT CASE
         WHEN pg.lifecycle_policy = 'retain_after_discontinuation' THEN pg.url
       END) AS pages_retained,
       count(DISTINCT pg.url)
         - count(DISTINCT CASE
             WHEN pg.lifecycle_policy = 'unpublish_on_discontinuation' THEN pg.url
           END)
         - count(DISTINCT CASE
             WHEN pg.lifecycle_policy = 'retain_after_discontinuation' THEN pg.url
           END) AS pages_for_review;
