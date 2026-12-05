//06 — Temporal standing: what state is this promo in on the as-of date?
// Precedent-style question in Cascade's domain: a rule exists in the graph,
// but is it unknown, future, active, or expired? Promo bounds and `$as_of`
// are ISO dates. Bounds are inclusive: active_from <= as_of <= active_until.
// Missing bounds, an inverted window, or an explicit null `$as_of` are
// unknown. `$as_of` must be supplied; omitting the parameter is a query error.
// Test callers pin it so `make verify` stays deterministic.
// Usage:
//   relate query --database store/catalog.rl --param as_of=2026-12-09 --mode table \
//     < queries/06_active_vs_expired.cypher
MATCH (r:Rule {type: 'promo'})-[:APPLIES_TO]->(c:Category)
WITH r, c,
     date(r.active_from) AS starts_on,
     date(r.active_until) AS ends_on,
     date($as_of) AS as_of
RETURN r.name AS promo,
       c.name AS category,
       r.active_from AS active_from,
       r.active_until AS active_until,
       CASE
         WHEN as_of IS NULL OR starts_on IS NULL OR ends_on IS NULL
           THEN 'unknown'
         WHEN starts_on > ends_on THEN 'unknown'
         WHEN as_of < starts_on THEN 'future'
         WHEN as_of <= ends_on THEN 'active'
         ELSE 'expired'
       END AS status
ORDER BY status, promo;
