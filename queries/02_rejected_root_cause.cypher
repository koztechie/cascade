// 02 — Modeled required-field contract matches, not rejection diagnoses
// The filename is a legacy label; this query returns only model matches.
// Which rejected listings lack a field required by a feed routed to the
// listing's marketplace? Missing gtin is planted in synthetic data. The store
// has no marketplace rejection diagnostics, so a match does not establish why
// the marketplace rejected the listing. `Mapping.required` is a synthetic
// demo contract flag, not live marketplace policy; conditional GTIN eligibility
// is not modeled. Other causes are out of scope.
// Usage:
//   relate query --database store/catalog.rl --mode table \
//     < queries/02_rejected_root_cause.cypher
MATCH (l:Listing {status: 'rejected'})-[:OFFERS]->(p:Product)-[:IN_CATEGORY]->(c:Category)
MATCH (l)-[:PUBLISHED_ON]->(mp:Marketplace)<-[:PUBLISHES_TO]-(f:Feed)
MATCH (f)-[:HAS_MAPPING]->(m:Mapping)-[:APPLIES_TO]->(c)
WHERE m.required AND p[m.target_field] IS NULL
RETURN l.id AS listing,
       p.sku AS sku,
       c.name AS category,
       mp.name AS marketplace,
       f.name AS feed,
       m.target_field AS missing_field
ORDER BY marketplace, feed, sku, listing;
