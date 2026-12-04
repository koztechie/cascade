// 05 — Modeled missing-field risk for the next-sync product set
// The synthetic generator fully delists discontinued products. Keep active
// and pending products in the model's risk set; actual feed-sync eligibility
// and schedules are not represented. A contract match is not a verified
// marketplace outcome. Required GTIN mappings are synthetic demo fixtures;
// marketplace-specific eligibility conditions and exemptions are not modeled.
// Usage:
//   relate query --database store/catalog.rl --mode table \
//     < queries/05_rejection_risk.cypher
MATCH (p:Product)-[:IN_CATEGORY]->(c:Category)
MATCH (f:Feed)-[:HAS_MAPPING]->(m:Mapping)-[:APPLIES_TO]->(c)
WHERE p.status IN ['active', 'pending']
  AND m.required AND p[m.target_field] IS NULL
RETURN p.sku AS sku,
       p.status AS status,
       c.name AS category,
       f.name AS feed,
       m.target_field AS missing_field
ORDER BY p.status, sku;
