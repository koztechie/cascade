"""MCP tool implementations and the TOOLS registry (moved verbatim)."""
import json
import re
from pathlib import Path

from .graph_walk import bounded_neighbourhood
from .query import split_statements
from .simulation import SimulationError, simulate_change

MAX_ROWS = 200
MAX_QUERY_BYTES = 16_384
READ_KEYWORDS = {
    "MATCH", "OPTIONAL", "WITH", "RETURN", "UNWIND", "CALL", "SHOW",
}
_RELATIONSHIP = re.compile(r"\[([^\[\]]*)\]")
_PATH_LENGTH = re.compile(
    r"^\s*(?:(?P<exact>\d+)|(?:(?P<minimum>\d+)\s*)?\.\.\s*(?P<maximum>\d+))"
    r"\s*(?:\{.*\})?\s*$",
    re.IGNORECASE,
)
_LIMIT = re.compile(r"(?<![\w.])LIMIT\s+([^\s,;]+)", re.IGNORECASE)


class ToolError(Exception):
    pass


def _query_code(query):
    """Blank literals and comments while preserving syntax and line breaks."""
    result = list(query)
    index = 0
    state = "code"
    while index < len(query):
        current = query[index]
        following = query[index + 1] if index + 1 < len(query) else ""
        if state == "code":
            if query.startswith("//", index):
                result[index:index + 2] = "  "
                index += 2
                state = "line"
                continue
            if query.startswith("/*", index):
                result[index:index + 2] = "  "
                index += 2
                state = "block"
                continue
            if current in ("'", '"', "`"):
                state = current
                result[index] = " "
        elif state == "line":
            if current == "\n":
                state = "code"
            else:
                result[index] = " "
        elif state == "block":
            if query.startswith("*/", index):
                result[index:index + 2] = "  "
                index += 2
                state = "code"
                continue
            if current != "\n":
                result[index] = " "
        else:
            if current == "\\" and following:
                result[index:index + 2] = "  "
                index += 2
                continue
            if current == state:
                if following == state:
                    result[index:index + 2] = "  "
                    index += 2
                    continue
                state = "code"
            if current != "\n":
                result[index] = " "
        index += 1
    return "".join(result)


def _validate_bounded_query(query):
    raw = query.strip()
    if len(raw.encode("utf-8")) > MAX_QUERY_BYTES:
        raise ToolError("query exceeds the 16 KiB limit")
    code = _query_code(raw).rstrip()
    if code.endswith(";"):
        terminal_semicolon = len(code) - 1
        raw = (raw[:terminal_semicolon] + raw[terminal_semicolon + 1:]).strip()
        code = code[:-1].rstrip()
    if ";" in code:
        raise ToolError("read_cypher accepts one statement")

    # The caller wraps this text as `CALL {\n<query>\n}\nRETURN * LIMIT …`.
    # Banning `;` alone does not protect that wrapper: a `}` closes it early, so
    # `… } UNION CALL { …` parses as two subqueries and is accepted (verified).
    # Enforce the wrapper structurally — Cypher braces are balanced, so a negative
    # depth or a non-zero final depth can only come from an attempt to escape.
    depth = 0
    for character in code:
        if character == "{":
            depth += 1
        elif character == "}":
            depth -= 1
            if depth < 0:
                raise ToolError("read_cypher accepts one statement")
    if depth != 0:
        raise ToolError("read_cypher accepts one statement")

    for relationship in _RELATIONSHIP.finditer(code):
        body = relationship.group(1)
        before_properties = body.split("{", 1)[0]
        if "*" not in before_properties:
            continue
        path = _PATH_LENGTH.match(before_properties.split("*", 1)[1])
        if path is None:
            raise ToolError(
                "variable-length paths need a fixed maximum of 4 hops")
        if path.group("exact") is not None:
            maximum = int(path.group("exact"))
        else:
            maximum = int(path.group("maximum"))
            minimum = int(path.group("minimum") or 1)
            if minimum > maximum:
                raise ToolError("variable-length path minimum exceeds maximum")
        if maximum > 4:
            raise ToolError("variable-length paths are limited to 4 hops")

    for match in _LIMIT.finditer(code):
        token = match.group(1)
        if not token.isdigit() or int(token) > MAX_ROWS:
            raise ToolError("query LIMIT must be a literal integer at most 200")
        tail = code[match.end():].lstrip()
        if tail and not (
                tail.startswith("}")
                or re.match(r"UNION\b", tail, re.IGNORECASE)):
            raise ToolError("query LIMIT must be a standalone integer")
    return raw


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
    if params and any(not isinstance(key, str) or not key for key in params):
        raise ToolError("'params' keys must be non-empty strings")
    try:
        json.dumps(params or {})
    except (TypeError, ValueError):
        raise ToolError("'params' values must be JSON-compatible")

    bounded_query = _validate_bounded_query(q)
    wrapped_query = (
        "CALL {\n" + bounded_query + "\n}\nRETURN * LIMIT "
        + str(MAX_ROWS + 1)
    )
    rows = conn.execute(wrapped_query, params).fetchmany(MAX_ROWS + 1)
    truncated = len(rows) > MAX_ROWS
    payload = {
        "row_count": min(len(rows), MAX_ROWS),
        "rows": rows[:MAX_ROWS],
    }
    if truncated:
        payload["truncated"] = True
        payload["note"] = (
            "at least %d rows matched; response capped at %d. "
            "row_count is the number returned, not the total."
            % (MAX_ROWS + 1, MAX_ROWS))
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
    distinguishes a missing SKU from a found SKU with no matching evidence.
    Required-field assessment also distinguishes absent data, a missing category
    link, an unassessable scope, a modeled finding, and a model-scoped clear."""
    sku = args.get("sku")
    if not isinstance(sku, str) or not sku.strip():
        raise ToolError("missing 'sku' (e.g. 'PU-1004')")
    assessment_rows = conn.execute(
        _load_query("parts/required_field_assessment.cypher"),
        {"sku": sku},
    ).fetchall()
    if len(assessment_rows) != 1:
        raise ToolError("required-field assessment did not return one status")
    required_field_assessment = assessment_rows[0]
    direct = conn.execute(_load_query("parts/direct_counts.cypher"),
                          {"sku": sku}).fetchall()
    if not direct:
        return json.dumps({
            "status": "NOT_FOUND",
            "sku": sku,
            "message": "No Product matches this SKU in the current store.",
            "required_field_assessment": required_field_assessment,
        }, ensure_ascii=False)
    evidence = conn.execute(_load_query("parts/direct_evidence.cypher"),
                            {"sku": sku}).fetchall()
    direct_evidence = [row for row in evidence
                       if row["evidence_scope"] == "modeled_direct"]
    category_evidence = [row for row in evidence
                         if row["evidence_scope"] == "category_context"]
    category = conn.execute(_load_query("parts/category_machinery.cypher"),
                            {"sku": sku}).fetchall()
    neighbourhood = bounded_neighbourhood(conn, sku)
    payload = {
        "status": "FOUND",
        "sku": sku,
        "required_field_assessment": required_field_assessment,
        "modeled_direct_counts": direct[0],
        "direct_evidence": direct_evidence,
        "category_evidence": category_evidence,
        "category_machinery": category,
        "neighbourhood_4hops": neighbourhood["counts"],
        "neighbourhood_truncated": neighbourhood["truncated"],
        "neighbourhood_limits": {
            "depth": neighbourhood["depth_limit"],
            "nodes": neighbourhood["node_limit"],
            "edges": neighbourhood["edge_limit"],
            "reason": neighbourhood["truncation_reason"],
        },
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


def tool_simulate_change(database, args):
    proposal = args.get("proposal")
    try:
        result = simulate_change(database, proposal)
    except SimulationError as error:
        raise ToolError(str(error)) from error
    return json.dumps(result, ensure_ascii=False, default=str)


TOOLS = {
    "read_cypher": {
        "description": (
            "Run a read-only Cypher query against the Cascade catalog graph. "
            "Returns up to 200 rows, limited to one statement, a 16 KiB query, "
            "4-hop variable paths, and a 20-second execution budget. "
            "Variable-length patterns such as "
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
            "additionalProperties": False,
        },
        "fn": lambda conn, args: tool_read_cypher(conn, args, read_only=True),
    },
    "get_schema": {
        "description": (
            "Return this graph's node labels with counts and properties, and "
            "relationship types with the node patterns they connect. Call it "
            "before writing a query so labels and types are exact."),
        "inputSchema": {
            "type": "object", "properties": {}, "additionalProperties": False,
        },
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
            "violations. `required_field_assessment` distinguishes NO_DATA, "
            "MISSING_LINK, NOT_ASSESSED, MODELED_RISK and CLEAR_WITHIN_MODEL. "
            "This is a current-state check, not an impact of discontinuation. "
            "The last status means each linked category has a complete stored "
            "synthetic required mapping and all stored targets are present; "
            "it does not establish graph completeness or external safety. "
            "Each evidence row has a "
            "model-scoped impact_status: "
            "CONFIRMED, CONDITIONAL, REVIEW, CONTEXT or UNKNOWN. Paths show "
            "stored connectivity, not causality."),
        "inputSchema": {
            "type": "object",
            "properties": {
                "sku": {"type": "string",
                        "description": "product SKU, e.g. \"PU-1004\""},
            },
            "required": ["sku"],
            "additionalProperties": False,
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
        "inputSchema": {
            "type": "object", "properties": {}, "additionalProperties": False,
        },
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
        "inputSchema": {
            "type": "object", "properties": {}, "additionalProperties": False,
        },
        "fn": tool_remediation,
    },
    "simulate_change": {
        "description": (
            "Compare modeled findings before and after a typed change proposal "
            "for one SKU. The proposal runs on a temporary copy and is rolled "
            "back; the source store is never written. Returns added, removed "
            "and unchanged findings with stable IDs and entity identities, "
            "plus a dependency-ordered action plan. Supports discontinuation "
            "and setting gtin, price or cost. This is not a feed sync or a "
            "prediction of marketplace acceptance."),
        "inputSchema": {
            "type": "object",
            "properties": {
                "proposal": {
                    "type": "object",
                    "properties": {
                        "version": {"type": "integer", "enum": [1]},
                        "sku": {"type": "string"},
                        "operation": {
                            "oneOf": [
                                {
                                    "type": "object",
                                    "properties": {
                                        "type": {
                                            "type": "string",
                                            "enum": ["discontinue_product"],
                                        },
                                    },
                                    "required": ["type"],
                                    "additionalProperties": False,
                                },
                                {
                                    "type": "object",
                                    "properties": {
                                        "type": {
                                            "type": "string",
                                            "enum": ["set_product_field"],
                                        },
                                        "field": {
                                            "type": "string",
                                            "enum": ["gtin", "price", "cost"],
                                        },
                                        "value": {
                                            "oneOf": [
                                                {"type": "string"},
                                                {"type": "number"},
                                            ],
                                        },
                                    },
                                    "required": ["type", "field", "value"],
                                    "additionalProperties": False,
                                },
                            ],
                        }
                    },
                    "required": ["version", "sku", "operation"],
                    "additionalProperties": False,
                },
            },
            "required": ["proposal"],
            "additionalProperties": False,
        },
        "fn": tool_simulate_change,
    },
}
