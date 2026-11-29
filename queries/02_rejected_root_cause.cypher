// 02 — Root cause with proof
// Why is this listing rejected? Trace back from the listing to a required
// field the product is missing, through the feed contract — the cause this
// store plants (all 44 rejected listings lack gtin; the listing carries no
// rejection-reason property, so real-world photo/price/policy causes are out
// of scope — docs/scenarios.md).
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
ORDER BY feed, sku
LIMIT 25;
