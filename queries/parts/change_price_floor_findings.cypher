// Price below a stored synthetic multiplier-based category floor.
MATCH (p:Product {sku: $sku})-[:IN_CATEGORY]->(c:Category)
MATCH (r:Rule {type: 'price'})-[:APPLIES_TO]->(c)
WHERE p.status IN ['active', 'pending']
  AND p.cost IS NOT NULL
  AND p.price IS NOT NULL
  AND r.minimum_multiplier IS NOT NULL
  AND p.price < p.cost * r.minimum_multiplier
RETURN 'price_below_rule' AS invariant_id,
       p.sku AS product_sku,
       r.id AS rule_id,
       r.name AS rule_name,
       c.name AS category_name,
       p.price AS observed_price,
       p.cost * r.minimum_multiplier AS required_price
ORDER BY rule_name, category_name;
