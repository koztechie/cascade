//06 — Temporal standing: is this promo still in force?
// Precedent-style question in Cascade's domain: a rule exists in the graph,
// but is it active? The as-of date is a PARAMETER: the product takes any
// date, while the test callers pin the submission date (AS_OF) so
// `make verify` stays deterministic — determinism lives in the harness,
// not in a crippled query.
// Usage:
//   relate query --database store/catalog.rl --param as_of=2026-12-09 --mode table \
//     < queries/06_active_vs_expired.cypher
MATCH (r:Rule {type: 'promo'})-[:APPLIES_TO]->(c:Category)
RETURN r.name AS promo,
       c.name AS category,
       r.active_until AS valid_until,
       CASE WHEN r.active_until < $as_of THEN 'expired' ELSE 'active' END AS status
ORDER BY status, promo;
