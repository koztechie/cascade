// Missing required fields for one product under complete stored synthetic rules.
MATCH (p:Product {sku: $sku})-[:IN_CATEGORY]->(c:Category)
MATCH (f:Feed)-[:HAS_MAPPING]->(m:Mapping)-[:APPLIES_TO]->(c)
WHERE p.status IN ['active', 'pending']
  AND m.required
  AND m.target_field IS NOT NULL
  AND m.target_field <> ''
  AND p[m.target_field] IS NULL
RETURN 'required_field_missing' AS invariant_id,
       p.sku AS product_sku,
       f.name AS feed_name,
       f.platform AS feed_platform,
       c.name AS category_name,
       m.source_field AS source_field,
       m.target_field AS field
ORDER BY feed_name, category_name, field;
