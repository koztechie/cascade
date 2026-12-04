// 02 — Modeled rejection condition
// Which rejected listings lack a field required by their category's feed
// contract? This synthetic store plants that condition (all 44 rejected
// listings lack gtin). It has no rejection-reason property, so real-world
// photo, price or policy causes are out of scope (docs/scenarios.md).
// Usage:
//   relate query --database store/catalog.rl --mode table \
//     < queries/02_rejected_root_cause.cypher
MATCH (l:Listing {status: 'rejected'})-[:OFFERS]->(p:Product)-[:IN_CATEGORY]->(c:Category)
MATCH (f:Feed)-[:HAS_MAPPING]->(m:Mapping)-[:APPLIES_TO]->(c)
WHERE m.required AND p[m.target_field] IS NULL
RETURN l.id AS listing,
       p.sku AS sku,
       c.name AS category,
       f.name AS feed,
       m.target_field AS missing_field
ORDER BY feed, sku;
