# Cypher next to the SQL it replaces

Extracted from the README (the P2 cut): the relational idioms for query `01`, written out for structure — **shown, not executed**; no SQL engine ships in this repository, so nothing here is timed or result-checked against the graph (see [limitations.md](limitations.md)).

One variable-length pattern here, **ten tables** plus a recursive CTE there — both idioms written out, **shown, not executed**; no timing or equivalence claim ([limitations](docs/limitations.md)):

```sql
-- (1) fixed depth, unrolled: the chain the article names, as joins
SELECT DISTINCT l.id AS listing, p.sku, c.name AS category, f.name AS feed
FROM Listing l
JOIN Product  p ON p.id = l.product_id
JOIN Category c ON c.id = p.category_id
JOIN Mapping  m ON m.category_id = c.id
JOIN Feed     f ON f.id = m.feed_id
WHERE p.sku = 'PU-1004';

-- (2) variable depth, the four-hop walk: a recursive CTE. Over typed foreign
--     keys it pays one UNION ALL branch per relationship type (thirteen in
--     this schema) — or it reifies the edges into their own table:
WITH RECURSIVE hop(src, dst, depth) AS (
  SELECT p.id, p.id, 0 FROM Product p WHERE p.sku = 'PU-1004'
  UNION ALL
  SELECT h.dst, e.dst, h.depth + 1
  FROM hop h JOIN edge e ON e.src = h.dst
  WHERE h.depth < 4)
SELECT DISTINCT n.id FROM hop h JOIN node n ON n.id = h.dst
WHERE h.depth > 0
  AND n.kind IN ('Listing','Feed','Rule','Campaign','Page','Segment');
```

The relational form carries the plumbing per depth and per type; the graph reads the pattern.
