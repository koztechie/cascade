//07 — Which field backfill would clear the most modeled contract violations?
// Counts current missing-required-field product × feed-mapping matches that a
// backfill would clear under synthetic contracts; this query changes nothing.
// It includes active/pending products and excludes discontinued products,
// which the generator fully delists. Actual feed-sync eligibility and
// schedules are not represented. Required GTIN mappings are synthetic demo
// fixtures, not live marketplace policy. One row = one field choice.
// Usage:
//   relate query --database store/catalog.rl --mode table \
//     < queries/07_remediation.cypher
MATCH (p:Product)-[:IN_CATEGORY]->(c:Category)
MATCH (f:Feed)-[:HAS_MAPPING]->(m:Mapping)-[:APPLIES_TO]->(c)
WHERE p.status IN ['active', 'pending']
  AND m.required AND p[m.target_field] IS NULL
RETURN m.target_field AS missing_field,
       count(DISTINCT p) AS products_to_fix,
       count(*) AS modeled_contract_violations_cleared
ORDER BY modeled_contract_violations_cleared DESC;
