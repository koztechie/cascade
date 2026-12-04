"""MCP tool implementations and the TOOLS registry (moved verbatim)."""
import json
from pathlib import Path

from .query import split_statements

MAX_ROWS = 200
READ_KEYWORDS = {"MATCH", "OPTIONAL", "WITH", "RETURN", "UNWIND", "CALL",
                 "SHOW", "EXPLAIN", "PROFILE"}


class ToolError(Exception):
    pass


def first_keyword(stmt):
    """First significant word of a statement, comments stripped."""
    out = []
    i, n = 0, len(stmt)
    while i < n:
        if stmt.startswith("//", i):
            j = stmt.find("\n", i)
            i = n if j < 0 else j + 1
        elif stmt.startswith("/*", i):
            j = stmt.find("*/", i)
            i = n if j < 0 else j + 2
        elif stmt[i].isspace():
            i += 1
        else:
            j = i
            while j < n and not stmt[j].isspace():
                j += 1
            out.append(stmt[i:j])
            i = j
    return out[0].upper() if out else ""


def tool_read_cypher(conn, args, read_only=True):
    q = args.get("query")
    if not isinstance(q, str) or not q.strip():
        raise ToolError("missing 'query' (a Cypher statement)")
    kw = first_keyword(q)
    if read_only and kw not in READ_KEYWORDS:
        raise ToolError("Only read queries are allowed for read_cypher "
                        "(got: %s). No write tool is exposed by this MCP "
                        "server." % (kw or "?"))
    params = args.get("params")
    if params is not None and not isinstance(params, dict):
        raise ToolError("'params' must be an object")
    cur = conn.execute(q, params)
    rows = cur.fetchall()
    payload = {"row_count": len(rows), "rows": rows[:MAX_ROWS]}
    if len(rows) > MAX_ROWS:
        payload["truncated"] = True
        payload["note"] = ("truncated at %d rows — narrow the query "
                           "(add a WHERE or LIMIT)" % MAX_ROWS)
    return json.dumps(payload, ensure_ascii=False, default=str)


def tool_get_schema(conn, args):
    counts = conn.execute(
        "MATCH (n) UNWIND labels(n) AS l "
        "RETURN l, count(*) AS c ORDER BY c DESC").fetchall()
    props = conn.execute(
        "MATCH (n) UNWIND labels(n) AS l UNWIND keys(n) AS k "
        "RETURN DISTINCT l, k").fetchall()
    pats = conn.execute(
        "MATCH (a)-[r]->(b) "
        "RETURN DISTINCT labels(a)[0] AS from, type(r) AS type, "
        "labels(b)[0] AS to ORDER BY type").fetchall()

    by_label = {}
    for row in props:
        by_label.setdefault(row["l"], []).append(row["k"])

    node_types = [
        {"label": row["l"], "node_count": row["c"],
         "properties": sorted(by_label.get(row["l"], []))}
        for row in counts
    ]
    rel_types = []
    for row in pats:
        entry = next((e for e in rel_types if e["type"] == row["type"]), None)
        if entry is None:
            entry = {"type": row["type"], "patterns": []}
            rel_types.append(entry)
        entry["patterns"].append({"from": row["from"], "to": row["to"]})

    return json.dumps({"node_types": node_types,
                       "relationship_types": rel_types},
                      ensure_ascii=False, default=str)


def tool_blast_radius(conn, args):
    """Domain tool: modeled direct impacts + category machinery + the bounded
    4-hop neighbourhood, with an honest label on each layer. Lookup status
    distinguishes a missing SKU from a found SKU with no matching evidence."""
    sku = args.get("sku")
    if not isinstance(sku, str) or not sku.strip():
        raise ToolError("missing 'sku' (e.g. 'PU-1004')")
    direct = conn.execute(_load_query("parts/direct_counts.cypher"),
                          {"sku": sku}).fetchall()
    if not direct:
        return json.dumps({
            "status": "NOT_FOUND",
            "sku": sku,
            "message": "No Product matches this SKU in the current store.",
        }, ensure_ascii=False)
    evidence = conn.execute(_load_query("parts/direct_evidence.cypher"),
                            {"sku": sku}).fetchall()
    direct_evidence = [row for row in evidence
                       if row["evidence_scope"] == "modeled_direct"]
    category_evidence = [row for row in evidence
                         if row["evidence_scope"] == "category_context"]
    category = conn.execute(_load_query("parts/category_machinery.cypher"),
                            {"sku": sku}).fetchall()
    ball = conn.execute(_load_query("parts/impact_ball.cypher"),
                        {"sku": sku}).fetchall()
    payload = {
        "status": "FOUND",
        "sku": sku,
        "modeled_direct_counts": direct[0],
        "direct_evidence": direct_evidence,
        "category_evidence": category_evidence,
        "category_machinery": category,
        "neighbourhood_4hops": ball,
        "label": "direct = modeled impacts; neighbourhood = context, not breakage",
        "impact_status_legend": {
            "CONFIRMED": ("An explicit model rule matches; this confirms the "
                          "model classification, not an external outcome."),
            "CONDITIONAL": ("The classification depends on an explicitly "
                            "named condition in status_reason."),
            "REVIEW": ("Relevant evidence exists, but incomplete semantics "
                       "require human validation."),
            "CONTEXT": "Related graph evidence; not classified as an impact.",
            "UNKNOWN": ("Evidence is insufficient to classify; this does not "
                        "mean there is no impact."),
        },
        "evidence_note": ("Direct paths expose stored connectivity and entity "
                          "identities; they do not by themselves establish "
                          "causality. Category evidence is attached context, "
                          "not a modeled contract violation. For a FOUND SKU, "
                          "no matching evidence rows mean no evidence for this "
                          "query, not zero impact or safety. Product-page "
                          "outcomes follow the stored lifecycle_policy: "
                          "unpublish is CONFIRMED within the model, retain is "
                          "CONTEXT, and a missing or unsupported policy is REVIEW."),
    }
    return json.dumps(payload, ensure_ascii=False, default=str)


def _load_query(filename):
    """Single source of truth (Yokoten/Morrow/ToldOnce pattern): MCP tools run
    the very same .cypher files as the CLI, report and verify.

    NOTE (pass R4): this file now lives one level deeper than the shim did,
    so the repo root is three parents up (scripts/relate_lib/tools.py).
    """
    path = Path(__file__).resolve().parent.parent.parent / "queries" / filename
    stmts = list(split_statements(path.read_text(encoding="utf-8")))
    if not stmts:
        raise ToolError("query file is empty: " + filename)
    return stmts[0]


def tool_rejection_matches(conn, args):
    """Return model matches, not marketplace rejection diagnoses. Runs queries/02."""
    rows = conn.execute(_load_query("02_rejected_root_cause.cypher")).fetchall()
    return json.dumps({
        "modeled_matches": rows,
        "note": ("These rows match a synthetic required-field contract on a "
                 "modeled marketplace route. The store has no marketplace "
                 "rejection diagnostics, so they do not establish why a "
                 "listing was rejected."),
    }, ensure_ascii=False, default=str)


def tool_remediation(conn, args):
    """Rank modeled contract violations a field backfill would clear.

    The query ranks current matches only; it does not change data or claim that
    a backfill prevents rejections. Actual feed-sync eligibility and schedules
    are not represented. Runs queries/07.
    """
    rows = conn.execute(_load_query("07_remediation.cypher")).fetchall()
    return json.dumps({
        "fix": rows,
        "note": ("Counts are modeled missing-required-field product/feed-mapping "
                 "contract violations that a backfill of the named field would "
                 "clear under synthetic required-field mappings. The query ranks "
                 "current matches only. It does not change data or simulate a "
                 "sync, and makes no claim about predicted or prevented "
                 "marketplace rejections. It covers "
                 "active and pending products; discontinued products are "
                 "excluded. Actual feed-sync eligibility and schedules are not "
                 "modeled. Existing rejected listings still need re-submission."),
    }, ensure_ascii=False, default=str)


TOOLS = {
    "read_cypher": {
        "description": (
            "Run a read-only Cypher query against the Cascade catalog graph. "
            "Returns rows as JSON, capped at 200 rows with a truncation "
            "marker. Variable-length patterns such as "
            "(p:Product {sku:'...'})-[*1..4]-(x) show stored connectivity; "
            "reachability alone does not establish downstream impact. "
            "If a query returns no rows, the answer is 'no evidence in the "
            "graph' — say that and do not invent a result."),
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Cypher statement"},
                "params": {"type": "object",
                           "description": "optional parameters, e.g. {\"sku\": \"PU-1004\"}"},
            },
            "required": ["query"],
        },
        "fn": lambda conn, args: tool_read_cypher(conn, args, read_only=True),
    },
    "get_schema": {
        "description": (
            "Return this graph's node labels with counts and properties, and "
            "relationship types with the node patterns they connect. Call it "
            "before writing a query so labels and types are exact."),
        "inputSchema": {"type": "object", "properties": {}},
        "fn": tool_get_schema,
    },
    "blast_radius": {
        "description": (
            "Domain tool: modeled impacts of discontinuing a SKU. Its top-level "
            "status is FOUND for an exact Product SKU or NOT_FOUND if none "
            "exists; FOUND with no evidence is not NOT_FOUND. A found SKU "
            "returns counts of live listings and product-page outcomes by "
            "lifecycle_policy, "
            "plus evidence paths with relationship types and entity identities, "
            "attached category evidence, and the bounded 4-hop neighbourhood "
            "(context, not breakage). Unpublish is CONFIRMED within the model; "
            "retain is CONTEXT; a missing or unsupported page policy is REVIEW. "
            "Category feed contracts are attached context, not modeled "
            "violations. Each evidence row has a model-scoped impact_status: "
            "CONFIRMED, CONDITIONAL, REVIEW, CONTEXT or UNKNOWN. Paths show "
            "stored connectivity, not causality."),
        "inputSchema": {
            "type": "object",
            "properties": {
                "sku": {"type": "string",
                        "description": "product SKU, e.g. \"PU-1004\""},
            },
            "required": ["sku"],
        },
        "fn": tool_blast_radius,
    },
    "rejection_causes": {
        "description": (
            "Legacy tool name retained for MCP compatibility. Return rejected "
            "listings that match a synthetic required-field contract on their "
            "modeled marketplace route. This does not diagnose why a marketplace "
            "rejected a listing: the store contains no marketplace rejection "
            "diagnostics."),
        "inputSchema": {"type": "object", "properties": {}},
        "fn": tool_rejection_matches,
    },
    "remediation": {
        "description": (
            "Which missing field's backfill would clear the most modeled "
            "missing-required-field product/feed-mapping contract violations "
            "under synthetic mappings among active and pending products. This "
            "ranks current matches only; it does not simulate a backfill or "
            "claim that it will prevent marketplace rejections. "
            "Discontinued products are "
            "excluded; actual feed-sync eligibility and schedules are not "
            "modeled. Existing rejected listings still need re-submission."),
        "inputSchema": {"type": "object", "properties": {}},
        "fn": tool_remediation,
    },
}
