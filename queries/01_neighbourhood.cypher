// 01 — Neighbourhood
// Which matching objects are reachable within four undirected hops?
// Legacy direct-Cypher path query: path counts can grow combinatorially on
// wide stores. The bounded deterministic BFS used by the demo is:
//   relate neighbourhood --database STORE --sku SKU --mode json
// Usage:
//   relate query --database store/catalog.rl --param sku=NS-1000 --mode table \
//     < queries/01_neighbourhood.cypher
MATCH path = (p:Product {sku: $sku})-[*1..4]-(x)
WHERE x:Listing OR x:Feed OR x:Rule OR x:Campaign OR x:Page OR x:Segment
RETURN DISTINCT labels(x)[0] AS impact_type,
       coalesce(x.name, x.url, x.id) AS name,
       min(length(path)) AS hops
ORDER BY impact_type, hops, name;
