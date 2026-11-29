// Shared projection: direct breakage counts for one SKU.
// Consumers: scripts/report.sh (verdict) AND the blast_radius MCP tool
// (scripts/relate_lib/tools.py) — this file is the single source for both.
// Breakage semantics (critique, 29.11): only LIVE listings go offline —
// pending and rejected ones were never selling — and only the product's own
// page dies with it. The store's pages are product-dedicated today (measured:
// zero shared); out-of-stock pages, alternatives and feed auto-removal belong
// to the state builder (docs/limitations.md).
MATCH (p:Product {sku: $sku})
OPTIONAL MATCH (l:Listing)-[:OFFERS]->(p)
WHERE l.status = 'live'
OPTIONAL MATCH (pg:Page)-[:FEATURES]->(p)
RETURN count(DISTINCT l) AS listings, count(DISTINCT pg) AS pages;
