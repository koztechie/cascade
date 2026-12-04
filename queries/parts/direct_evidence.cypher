// Evidence records for the impact report used by report.sh and MCP.
// Direct outcomes and attached category context have separate scopes.
// Mapping has no stored id, so its identity is a composite of stored properties.
// Paths show stored connectivity; they do not prove downstream effects.
//
// Consumers: scripts/report.sh and scripts/relate_lib/tools.py.
MATCH (l:Listing)-[r:OFFERS]->(p:Product {sku: $sku})
WHERE l.status = 'live'
RETURN 'modeled_direct' AS evidence_scope,
       'listing' AS evidence_type,
       'CONFIRMED' AS impact_status,
       'The live listing offers this SKU under the model rule; this is not an independently verified marketplace outcome.' AS status_reason,
       l.id AS entity_id,
       'stored_property' AS entity_id_kind,
       null AS lifecycle_policy,
       'Listing[id=' + l.id + '] -[' + type(r) + ']-> Product[sku=' + p.sku + ']' AS path,
       [{label: 'Listing', id_field: 'id', id: l.id, id_kind: 'stored_property'},
        {label: 'Product', id_field: 'sku', id: p.sku, id_kind: 'natural_key'}] AS path_nodes,
       [{type: type(r),
         from: {label: 'Listing', id_field: 'id', id: l.id, id_kind: 'stored_property'},
         to: {label: 'Product', id_field: 'sku', id: p.sku, id_kind: 'natural_key'}}] AS path_relationships
UNION ALL
MATCH (pg:Page)-[r:FEATURES]->(p:Product {sku: $sku})
RETURN 'modeled_direct' AS evidence_scope,
       'product_page' AS evidence_type,
       CASE
         WHEN pg.lifecycle_policy = 'unpublish_on_discontinuation'
           THEN 'CONFIRMED'
         WHEN pg.lifecycle_policy = 'retain_after_discontinuation'
           THEN 'CONTEXT'
         ELSE 'REVIEW'
       END AS impact_status,
       CASE
         WHEN pg.lifecycle_policy = 'unpublish_on_discontinuation'
           THEN 'The stored lifecycle policy specifies unpublishing this page when the product is discontinued; this is a modeled outcome, not an external observation.'
         WHEN pg.lifecycle_policy = 'retain_after_discontinuation'
           THEN 'The stored lifecycle policy retains this page when the product is discontinued; no page shutdown is modeled.'
         ELSE 'The page has no supported lifecycle policy; whether it stops working needs review.'
       END AS status_reason,
       pg.url AS entity_id,
       'natural_key' AS entity_id_kind,
       pg.lifecycle_policy AS lifecycle_policy,
       'Page[url=' + pg.url + '] -[' + type(r) + ']-> Product[sku=' + p.sku + ']' AS path,
        [{label: 'Page', id_field: 'url', id: pg.url, id_kind: 'natural_key'},
        {label: 'Product', id_field: 'sku', id: p.sku, id_kind: 'natural_key'}] AS path_nodes,
       [{type: type(r),
         from: {label: 'Page', id_field: 'url', id: pg.url, id_kind: 'natural_key'},
         to: {label: 'Product', id_field: 'sku', id: p.sku, id_kind: 'natural_key'}}] AS path_relationships
UNION ALL
MATCH (p:Product {sku: $sku})-[r1:IN_CATEGORY]->(c:Category)
             <-[r2:APPLIES_TO]-(m:Mapping)<-[r3:HAS_MAPPING]-(f:Feed)
WITH p, c, m, f, r1, r2, r3,
     {name: c.name, level: c.level} AS category_id,
     {name: f.name, platform: f.platform} AS feed_id
WITH p, c, m, f, r1, r2, r3, category_id, feed_id,
     {feed: feed_id, category: category_id,
      source_field: m.source_field, target_field: m.target_field,
      required: m.required} AS mapping_id
RETURN 'category_context' AS evidence_scope,
       'attached_feed_contract' AS evidence_type,
       'CONTEXT' AS impact_status,
       'The category feed mapping is attached; contract violations are not assessed.' AS status_reason,
        mapping_id AS entity_id,
        'composite_key' AS entity_id_kind,
        null AS lifecycle_policy,
        'Product[sku=' + p.sku + '] -[' + type(r1) + ']-> Category[name=' + c.name
         + ', level=' + c.level + '] <-[' + type(r2) + ']- Mapping[source='
         + m.source_field + ', target=' + m.target_field + '] <-[' + type(r3)
         + ']- Feed[name=' + f.name + ', platform=' + f.platform + ']' AS path,
       [{label: 'Product', id_field: 'sku', id: p.sku, id_kind: 'natural_key'},
        {label: 'Category', id_field: 'name,level', id: category_id, id_kind: 'composite_key'},
        {label: 'Mapping', id_field: 'composite', id: mapping_id, id_kind: 'composite_key'},
        {label: 'Feed', id_field: 'name,platform', id: feed_id, id_kind: 'composite_key'}] AS path_nodes,
       [{type: type(r1),
         from: {label: 'Product', id_field: 'sku', id: p.sku, id_kind: 'natural_key'},
         to: {label: 'Category', id_field: 'name,level', id: category_id, id_kind: 'composite_key'}},
        {type: type(r2),
         from: {label: 'Mapping', id_field: 'composite', id: mapping_id, id_kind: 'composite_key'},
         to: {label: 'Category', id_field: 'name,level', id: category_id, id_kind: 'composite_key'}},
        {type: type(r3),
         from: {label: 'Feed', id_field: 'name,platform', id: feed_id, id_kind: 'composite_key'},
         to: {label: 'Mapping', id_field: 'composite', id: mapping_id, id_kind: 'composite_key'}}] AS path_relationships
ORDER BY evidence_scope, evidence_type, path;
