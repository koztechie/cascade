// Discontinued products must not have live listings in the synthetic model.
MATCH (l:Listing {status: 'live'})-[:OFFERS]->(p:Product {
  sku: $sku, status: 'discontinued'
})
RETURN 'discontinued_product_has_live_listing' AS invariant_id,
       p.sku AS product_sku,
       l.id AS listing_id
ORDER BY listing_id;
