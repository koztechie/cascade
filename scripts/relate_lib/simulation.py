"""Counterfactual catalog changes on disposable Relate store copies."""
# Keep the contract, transaction lifecycle and result shape together so CLI,
# MCP and the local UI cannot drift into separate simulation implementations.
import argparse
import hashlib
import json
import math
import os
import shutil
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal, TypedDict, Union

from .query import split_statements

ROOT = Path(__file__).resolve().parents[2]
MAX_PROPOSAL_BYTES = 16_384
MODEL_NOTE = (
    "This is a counterfactual against a temporary copy of the stored graph. "
    "It checks modeled required-field violations, multiplier-based price "
    "floors, and the rule that a discontinued product has no live listing. "
    "A finding absent from the proposed state is not proof that source data "
    "was corrected. No findings do not prove graph completeness or safety. "
    "It does not validate GTIN format, feed schedules, marketplace "
    "acceptance, actual cost or price, or external state."
)


class DiscontinueProduct(TypedDict):
    type: Literal["discontinue_product"]


class SetProductField(TypedDict):
    type: Literal["set_product_field"]
    field: Literal["gtin", "price", "cost"]
    value: Union[str, int, float]


class ChangeProposal(TypedDict):
    version: Literal[1]
    sku: str
    operation: Union[DiscontinueProduct, SetProductField]


class SimulationError(ValueError):
    """A proposal or isolated simulation could not be completed safely."""


def _validate_proposal(value: object) -> ChangeProposal:
    if not isinstance(value, dict) or set(value) != {
            "version", "sku", "operation"}:
        raise SimulationError(
            "proposal must contain exactly version, sku and operation")
    if type(value["version"]) is not int or value["version"] != 1:
        raise SimulationError("proposal version must be 1")
    sku = value["sku"]
    if not isinstance(sku, str) or not sku.strip():
        raise SimulationError("proposal sku must be a non-empty string")

    operation = value["operation"]
    if not isinstance(operation, dict):
        raise SimulationError("proposal operation must be an object")
    kind = operation.get("type")
    if kind == "discontinue_product":
        if set(operation) != {"type"}:
            raise SimulationError(
                "discontinue_product accepts only the type field")
    elif kind == "set_product_field":
        if set(operation) != {"type", "field", "value"}:
            raise SimulationError(
                "set_product_field requires exactly type, field and value")
        field = operation["field"]
        if not isinstance(field, str) or field not in {
                "gtin", "price", "cost"}:
            raise SimulationError(
                "set_product_field supports gtin, price or cost")
        field_value = operation["value"]
        if field == "gtin":
            if not isinstance(field_value, str) or not field_value.strip():
                raise SimulationError("gtin value must be a non-empty string")
            if len(field_value) > 128 or "\x00" in field_value:
                raise SimulationError("gtin value is too long or contains NUL")
        else:
            try:
                numeric_value = float(field_value)
            except (OverflowError, TypeError, ValueError):
                numeric_value = float("nan")
            if (isinstance(field_value, bool)
                    or not isinstance(field_value, (int, float))
                    or not math.isfinite(numeric_value)
                    or numeric_value < 0):
                raise SimulationError(
                    "%s value must be a finite non-negative number" % field)
    else:
        raise SimulationError(
            "operation type must be discontinue_product or set_product_field")
    return value


def _sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _query_text(name):
    path = ROOT / "queries" / "parts" / name
    statements = list(split_statements(path.read_text(encoding="utf-8")))
    if len(statements) != 1:
        raise SimulationError("expected one statement in " + str(path))
    return statements[0]


def _product_state(conn, sku):
    rows = conn.execute(
        "MATCH (p:Product {sku: $sku}) "
        "RETURN p.status AS status, p.gtin AS gtin, "
        "p.cost AS cost, p.price AS price",
        {"sku": sku},
    ).fetchall()
    if not rows:
        raise SimulationError("no Product matches SKU " + sku)
    if len(rows) != 1:
        raise SimulationError("SKU does not identify exactly one Product")
    return rows[0]


def _finding(row):
    invariant = row["invariant_id"]
    if invariant == "required_field_missing":
        entities = [
            {"type": "Product", "sku": row["product_sku"]},
            {"type": "Feed", "name": row["feed_name"],
             "platform": row["feed_platform"]},
            {"type": "Category", "name": row["category_name"]},
            {"type": "ProductField", "name": row["field"]},
        ]
        summary = (
            "Product %s is missing required field %s for %s / %s." %
            (row["product_sku"], row["field"], row["feed_name"],
              row["category_name"])
        )
        evidence_path = [
            {"kind": "node", "label": "Product", "name": row["product_sku"]},
            {"kind": "edge", "relationship": "IN_CATEGORY",
             "direction": "forward"},
            {"kind": "node", "label": "Category",
             "name": row["category_name"]},
            {"kind": "edge", "relationship": "APPLIES_TO",
             "direction": "reverse"},
            {"kind": "node", "label": "Mapping",
             "name": "%s → %s (required)" %
                     (row["source_field"], row["field"])},
            {"kind": "edge", "relationship": "HAS_MAPPING",
             "direction": "reverse"},
            {"kind": "node", "label": "Feed",
             "name": "%s / %s" % (row["feed_name"], row["feed_platform"])},
        ]
    elif invariant == "discontinued_product_has_live_listing":
        entities = [
            {"type": "Product", "sku": row["product_sku"]},
            {"type": "Listing", "id": row["listing_id"]},
        ]
        summary = (
            "Discontinued product %s still has live listing %s." %
            (row["product_sku"], row["listing_id"])
        )
        evidence_path = [
            {"kind": "node", "label": "Listing", "name": row["listing_id"]},
            {"kind": "edge", "relationship": "OFFERS",
             "direction": "forward"},
            {"kind": "node", "label": "Product", "name": row["product_sku"]},
        ]
    elif invariant == "price_below_rule":
        entities = [
            {"type": "Product", "sku": row["product_sku"]},
            {"type": "Rule", "id": row["rule_id"],
             "name": row["rule_name"]},
            {"type": "Category", "name": row["category_name"]},
        ]
        summary = (
            "Product %s price %.15g is below the modeled %s floor %.15g." %
            (row["product_sku"], row["observed_price"], row["rule_name"],
             row["required_price"])
        )
        evidence_path = [
            {"kind": "node", "label": "Product", "name": row["product_sku"]},
            {"kind": "edge", "relationship": "IN_CATEGORY",
             "direction": "forward"},
            {"kind": "node", "label": "Category",
             "name": row["category_name"]},
            {"kind": "edge", "relationship": "APPLIES_TO",
             "direction": "reverse"},
            {"kind": "node", "label": "Rule", "name": row["rule_name"]},
        ]
    else:
        raise SimulationError("unknown invariant: " + str(invariant))
    identity_fields = {
        "Product": ("sku",),
        "Feed": ("name", "platform"),
        "Category": ("name",),
        "ProductField": ("name",),
        "Listing": ("id",),
        "Rule": ("id",),
    }
    identity_entities = [
        {
            "type": entity["type"],
            **{field: entity[field]
               for field in identity_fields[entity["type"]]},
        }
        for entity in entities
    ]
    identity = json.dumps(
        {"invariant_id": invariant, "entities": identity_entities},
        ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return {
        "finding_id": hashlib.sha256(identity.encode("utf-8")).hexdigest(),
        "invariant_id": invariant,
        "entities": entities,
        "summary": summary,
        "evidence_path": {
            "steps": evidence_path,
            "note": "Stored connectivity supports this model match; it does not prove causality or an external outcome.",
        },
    }


def _collect_findings(conn, sku):
    rows = []
    for query_name in (
            "change_required_field_findings.cypher",
            "change_discontinued_listing_findings.cypher",
            "change_price_floor_findings.cypher"):
        rows.extend(conn.execute(_query_text(query_name),
                                 {"sku": sku}).fetchall())
    findings = [_finding(row) for row in rows]
    return sorted(findings, key=lambda row: row["finding_id"])


def _collect_assessment(conn, sku):
    rows = conn.execute(
        _query_text("required_field_assessment.cypher"),
        {"sku": sku},
    ).fetchall()
    if len(rows) != 1:
        raise SimulationError("required-field assessment returned an invalid result")
    return rows[0]


def _collect_evidence(conn, sku):
    return conn.execute(
        _query_text("direct_evidence.cypher"),
        {"sku": sku},
    ).fetchall()


def _apply_operation(conn, proposal):
    operation = proposal["operation"]
    if operation["type"] == "discontinue_product":
        conn.execute(
            "MATCH (p:Product {sku: $sku}) "
            "SET p.status = 'discontinued' RETURN p.sku",
            {"sku": proposal["sku"]},
        ).fetchall()
        return
    conn.execute(
        "MATCH (p:Product {sku: $sku}) "
        "SET p[$field] = $value RETURN p.sku",
        {"sku": proposal["sku"], "field": operation["field"],
         "value": operation["value"]},
    ).fetchall()


def _compare(before, after):
    before_by_id = {finding["finding_id"]: finding for finding in before}
    after_by_id = {finding["finding_id"]: finding for finding in after}
    added = [after_by_id[key] for key in after_by_id.keys() - before_by_id.keys()]
    removed = [before_by_id[key] for key in before_by_id.keys() - after_by_id.keys()]
    unchanged = [before_by_id[key] for key in before_by_id.keys() & after_by_id.keys()]
    for rows in (added, removed, unchanged):
        rows.sort(key=lambda row: row["finding_id"])
    return {"added": added, "removed": removed, "unchanged": unchanged}


def _repair_plan(proposal, diff):
    # These two operations have different ordering dependencies: live listings
    # first for discontinuation; attribute update before checking feed sync.
    operation = proposal["operation"]
    steps = []
    if operation["type"] == "discontinue_product":
        dependencies = []
        for finding in diff["added"] + diff["unchanged"]:
            if finding["invariant_id"] != \
                    "discontinued_product_has_live_listing":
                continue
            listing_id = next(
                entity["id"] for entity in finding["entities"]
                if entity["type"] == "Listing")
            step_id = "deactivate-" + listing_id
            dependencies.append(step_id)
            steps.append({
                "id": step_id,
                "action": "deactivate_listing",
                "listing_id": listing_id,
                "depends_on": [],
                "reason": (
                    "Make the listing non-live before discontinuing its product."
                ),
            })
        steps.append({
            "id": "discontinue-" + proposal["sku"],
            "action": "discontinue_product",
            "sku": proposal["sku"],
            "depends_on": dependencies,
            "reason": "Apply the proposed status change after live listings are inactive.",
        })
    else:
        field = operation["field"]
        apply_id = "set-%s-%s" % (field, proposal["sku"])
        steps.append({
            "id": apply_id,
            "action": "set_product_field",
            "sku": proposal["sku"],
            "field": field,
            "value": operation["value"],
            "depends_on": [],
            "reason": (
                "Apply the proposed field value in the real source system "
                "only after checking it against an authoritative source."
            ),
        })
        steps.append({
            "id": "verify-%s-%s" % (field, proposal["sku"]),
            "action": (
                "verify_next_feed_sync" if field == "gtin"
                else "verify_price_rule"
            ),
            "sku": proposal["sku"],
            "depends_on": [apply_id],
            "reason": (
                "A GTIN change does not change already rejected listing status "
                "or prove marketplace acceptance."
                if field == "gtin" else
                "Recheck the stored price rule; Cascade does not verify actual "
                "cost, currency or marketplace price acceptance."
            ),
        })
    return steps


def _import_metadata(conn):
    rows = conn.execute(
        "MATCH (b:ImportBatch {tool: 'cascade_csv_import'}) "
        "RETURN b.source_name AS source_name, b.source_url AS source_url, "
        "b.received_at AS received_at, b.catalog_sha256 AS catalog_sha256, "
        "b.relationships_sha256 AS relationships_sha256, "
        "b.context_completeness_json AS context_completeness_json"
    ).fetchall()
    if not rows:
        return None
    if len(rows) != 1:
        raise SimulationError("import provenance contains multiple batches")
    row = rows[0]
    try:
        completeness = json.loads(row["context_completeness_json"])
    except (TypeError, json.JSONDecodeError) as error:
        raise SimulationError("import context completeness is malformed") from error
    return {
        "source_name": row["source_name"],
        "source_url": row["source_url"],
        "received_at": row["received_at"],
        "catalog_sha256": row["catalog_sha256"],
        "relationships_sha256": row["relationships_sha256"],
        "context_completeness": completeness,
    }


def _simulate_copy(database, proposal: ChangeProposal) -> dict:
    source = Path(database).expanduser().resolve(strict=True)
    if not source.is_file():
        raise SimulationError("database must be a regular store file")
    source_hash = _sha256(source)
    # Honour TMPDIR like every other temporary file in this project. This
    # used to prefer an unrelated hard-coded directory whenever it happened to
    # exist, which silently ignored TMPDIR and dropped the store copy into
    # whatever quota that directory lived under — a 1 MB+ copy per simulation.
    with tempfile.TemporaryDirectory(prefix="cascade-simulation-") as temp_dir:
        snapshot = Path(temp_dir) / "catalog.rl"
        shutil.copyfile(source, snapshot)
        if _sha256(snapshot) != source_hash:
            raise SimulationError("source changed while the simulation copy was made")

        try:
            import relate
        except ImportError as error:
            raise SimulationError(
                "embedded Relate client is missing; run make venv") from error

        conn = relate.connect(str(snapshot))
        rollback_complete = False
        try:
            conn.autocommit = False
            original_state = _product_state(conn, proposal["sku"])
            data_context = _import_metadata(conn)
            before_assessment = _collect_assessment(conn, proposal["sku"])
            before = _collect_findings(conn, proposal["sku"])
            before_evidence = _collect_evidence(conn, proposal["sku"])
            _apply_operation(conn, proposal)
            after_assessment = _collect_assessment(conn, proposal["sku"])
            after = _collect_findings(conn, proposal["sku"])
            after_evidence = _collect_evidence(conn, proposal["sku"])
            diff = _compare(before, after)

            conn.rollback()
            restored_state = _product_state(conn, proposal["sku"])
            restored_assessment = _collect_assessment(conn, proposal["sku"])
            restored_findings = _collect_findings(conn, proposal["sku"])
            if (restored_state != original_state
                    or restored_assessment != before_assessment
                    or restored_findings != before):
                raise SimulationError("Relate rollback did not restore the copied baseline")
            rollback_complete = True
        finally:
            try:
                conn.rollback()
            finally:
                conn.close()

    if _sha256(source) != source_hash:
        raise SimulationError("source store changed during simulation")
    return {
        "proposal": proposal,
        "scope": {"sku": proposal["sku"]},
        "baseline": {
            "assessment": before_assessment,
            "finding_count": len(before),
            "findings": before,
            "evidence": before_evidence,
        },
        "proposed_state": {
            "assessment": after_assessment,
            "finding_count": len(after),
            "findings": after,
            "evidence": after_evidence,
        },
        "diff": diff,
        "impact": {
            "pre_existing_before_change": before,
            "created_by_change": diff["added"],
            "no_longer_matched_after_change": diff["removed"],
            "still_matched_after_change": diff["unchanged"],
        },
        "repair_plan": _repair_plan(proposal, diff),
        "rollback": {
            "completed": rollback_complete,
            "source_unchanged": True,
        },
        "store_sha256": source_hash,
        "store_version": source_hash[:12],
        "data_context": data_context,
        "model_note": MODEL_NOTE,
    }


def describe_store(database):
    """Return local store identity and freshness metadata without writing."""
    try:
        source = Path(database).expanduser().resolve(strict=True)
    except OSError as error:
        raise SimulationError("database store is unavailable: %s" % error) from error
    if not source.is_file():
        raise SimulationError("database must be a regular store file")
    try:
        import relate
    except ImportError as error:
        raise SimulationError(
            "embedded Relate client is missing; run make venv") from error

    conn = relate.connect(str(source), read_only=True)
    try:
        rows = conn.execute(
            "MATCH (p:Product) RETURN count(p) AS product_count").fetchall()
        if len(rows) != 1:
            raise SimulationError("product count returned an invalid result")
        data_context = _import_metadata(conn)
        first_product = conn.execute(
            "MATCH (p:Product) "
            "RETURN p.sku AS sku, p.name AS name, p.status AS status "
            "ORDER BY p.sku LIMIT 1").fetchall()
    finally:
        conn.close()

    is_demo = source == (ROOT / "store" / "catalog.rl").resolve()
    params = {}
    if is_demo:
        try:
            params = json.loads(
                (ROOT / "data" / "demo_params.json").read_text(
                    encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            raise SimulationError("demo metadata is unavailable") from error
    recommended_sku = (
        params.get("sku") if is_demo else
        (first_product[0]["sku"] if first_product else None)
    )
    recommended_matches = []
    if recommended_sku:
        recommended_matches = search_products(source, recommended_sku)
        recommended_matches = [
            row for row in recommended_matches
            if row["sku"] == recommended_sku
        ]
    version_hash = _sha256(source)
    generator_hash = _sha256(ROOT / "scripts" / "generate_data.py")
    recorded_generator_hash = params.get("generator_sha256") if is_demo else None
    import_completeness = (
        data_context.get("context_completeness") if data_context else None)
    return {
        "product_count": rows[0]["product_count"],
        "store_sha256": version_hash,
        "store_version": version_hash[:12],
        "recommended_product": (
            recommended_matches[0] if recommended_matches else None),
        "store_kind": "generated demo" if is_demo else
                      ("CSV import" if data_context else "local store"),
        "received_at": (
            data_context.get("received_at") if data_context else None),
        "context_completeness": import_completeness,
        "generator_sha256": recorded_generator_hash,
        "current_generator_sha256": generator_hash if is_demo else None,
        "generator_matches_current_source": (
            recorded_generator_hash == generator_hash if is_demo else None),
        "freshness_note": (
            "CSV import receipt time is recorded; source-system freshness "
            "is not checked."
            if data_context else
            ("Synthetic seed-42 data; no external refresh time applies."
             if is_demo else
             "No source-refresh time is recorded for this store.")
        ),
    }


def search_products(database, query=""):
    """Search the current store by a case-insensitive SKU or product name."""
    if not isinstance(query, str) or len(query) > 128:
        raise SimulationError("search text must be at most 128 characters")
    try:
        source = Path(database).expanduser().resolve(strict=True)
    except OSError as error:
        raise SimulationError("database store is unavailable: %s" % error) from error
    if not source.is_file():
        raise SimulationError("database must be a regular store file")
    try:
        import relate
    except ImportError as error:
        raise SimulationError(
            "embedded Relate client is missing; run make venv") from error
    conn = relate.connect(str(source), read_only=True)
    try:
        return conn.execute(
            "MATCH (p:Product) "
            "WHERE $query = '' OR toLower(p.sku) CONTAINS toLower($query) "
            "OR toLower(p.name) CONTAINS toLower($query) "
            "RETURN p.sku AS sku, p.name AS name, p.status AS status "
            "ORDER BY CASE WHEN p.sku = $query THEN 0 ELSE 1 END, p.sku "
            "LIMIT 50",
            {"query": query.strip()},
        ).fetchall()
    finally:
        conn.close()


def simulate_change(database: str, proposal: ChangeProposal) -> dict:
    """Simulate a validated proposal without writing to the source store."""
    proposal = _validate_proposal(proposal)
    try:
        return _simulate_copy(database, proposal)
    except SimulationError:
        raise
    except Exception as error:
        raise SimulationError("simulation failed: %s" % error) from error


def compare_changes(database: str, alternatives: object) -> dict:
    """Compare exactly two named proposals from the same graph baseline."""
    if not isinstance(alternatives, list) or len(alternatives) != 2:
        raise SimulationError("comparison requires exactly two alternatives")
    names, proposals = [], []
    for index, alternative in enumerate(alternatives, start=1):
        if not isinstance(alternative, dict) or set(alternative) != {
                "name", "proposal"}:
            raise SimulationError(
                "alternative %d must contain exactly name and proposal" % index)
        name = alternative["name"]
        if not isinstance(name, str) or not name.strip() or len(name) > 100:
            raise SimulationError(
                "alternative %d name must be 1–100 characters" % index)
        names.append(name.strip())
        proposals.append(_validate_proposal(alternative["proposal"]))
    if names[0] == names[1]:
        raise SimulationError("comparison alternative names must be unique")
    if proposals[0]["sku"] != proposals[1]["sku"]:
        raise SimulationError("comparison alternatives must target the same SKU")

    source = Path(database).expanduser().resolve(strict=True)
    source_hash = _sha256(source)
    results = [
        simulate_change(str(source), proposal) for proposal in proposals
    ]
    if _sha256(source) != source_hash:
        raise SimulationError("source store changed during comparison")
    if (results[0]["baseline"] != results[1]["baseline"]
            or results[0]["data_context"] != results[1]["data_context"]):
        raise SimulationError("comparison alternatives did not share one baseline")
    return {
        "review_type": "comparison",
        "sku": proposals[0]["sku"],
        "baseline": results[0]["baseline"],
        "data_context": results[0]["data_context"],
        "alternatives": [
            {
                "name": names[index],
                "proposal": results[index]["proposal"],
                "proposed_state": results[index]["proposed_state"],
                "diff": results[index]["diff"],
                "impact": results[index]["impact"],
                "repair_plan": results[index]["repair_plan"],
                "rollback": results[index]["rollback"],
            }
            for index in range(2)
        ],
        "model_note": MODEL_NOTE,
    }


def _md(value):
    text = str(value).replace("\r", " ").replace("\n", " ")
    escaped = []
    for char in text:
        if char == "<":
            escaped.append("&lt;")
        elif char == "&":
            escaped.append("&amp;")
        elif char in "\\`*_{}[]()#+-.!|>":
            escaped.append("\\" + char)
        else:
            escaped.append(char)
    return "".join(escaped)


def _code(value):
    text = str(value).replace("\r", " ").replace("\n", " ")
    longest_run = current_run = 0
    for char in text:
        current_run = current_run + 1 if char == "`" else 0
        longest_run = max(longest_run, current_run)
    delimiter = "`" * (longest_run + 1)
    if text.startswith(" ") or text.endswith(" ") or text.startswith("`") \
            or text.endswith("`"):
        text = " " + text + " "
    return delimiter + text + delimiter


def _finding_list(findings):
    if not findings:
        return "- None identified within the modeled checks.\n"
    lines = []
    for finding in findings:
        entities = "; ".join(
            "%s (%s)" % (
                entity["type"],
                ", ".join("%s=%s" % (key, _md(value))
                          for key, value in entity.items() if key != "type"),
            )
            for entity in finding["entities"]
        )
        lines.extend([
            "- `%s` — %s\n" %
            (_code(finding["finding_id"][:12]), _md(finding["summary"])),
            "  - Entities: %s\n" % entities,
        ])
    return "".join(lines)


def _review_context(result):
    data = result.get("data_context")
    if not data:
        return "_No CSV import provenance is attached to this store._\n"
    completeness = data["context_completeness"]
    score = completeness["complete_context_percent"]
    score_text = "not available" if score is None else "%s%%" % score
    return (
        "- Source: %s%s\n"
        "- Received: %s\n"
        "- Structural context coverage: **%s** (%d of %d active/pending "
        "products meet the documented context definition).\n"
        "- Definition: %s\n"
        "- Source hashes: catalog %s; relationships %s.\n"
        % (
            _code(data["source_name"]),
            (" — " + _md(data["source_url"])) if data["source_url"] else "",
            _code(data["received_at"]), score_text,
            completeness["complete_active_products"],
            completeness["active_products"],
            _md(completeness["definition"]),
            _code(data["catalog_sha256"]),
            _code(data["relationships_sha256"]),
        )
    )


def _alternative_markdown(name, proposal, state, impact, plan, rollback):
    operation = proposal["operation"]
    if operation["type"] == "set_product_field":
        change = "%s = %s" % (
            _md(operation["field"]), _md(operation["value"]))
    else:
        change = "status = discontinued"
    lines = [
        "### %s\n\n" % _md(name),
        "- Proposal: %s for %s (%s).\n" %
        (_code(operation["type"]), _code(proposal["sku"]), change),
        "- Findings after proposal: **%d**.\n" % state["finding_count"],
        "- Created by this change: **%d**.\n" %
        len(impact["created_by_change"]),
        "- No longer matched after this change: **%d**.\n" %
        len(impact["no_longer_matched_after_change"]),
        "- Still matched after this change: **%d**.\n" %
        len(impact["still_matched_after_change"]),
        "- Temporary-copy rollback completed: **%s**; source unchanged: **%s**.\n"
        % (rollback["completed"], rollback["source_unchanged"]),
        "\n#### Findings created\n\n",
        _finding_list(impact["created_by_change"]),
        "\n#### Findings no longer matched after the proposal\n\n",
        _finding_list(impact["no_longer_matched_after_change"]),
        "\n#### Findings still matched after the proposal\n\n",
        _finding_list(impact["still_matched_after_change"]),
        "\n#### Ordered review plan\n\n",
    ]
    if not plan:
        lines.append("- No follow-up steps were generated.\n")
    else:
        for index, step in enumerate(plan, start=1):
            targets = "; ".join(
                "%s=%s" % (key, _md(step[key]))
                for key in ("sku", "listing_id", "field", "value")
                if key in step
            )
            lines.append(
                "%d. %s (%s) — %s%s (depends on: %s).\n" %
                (index, _code(step["action"]), _code(step["id"]),
                 ((targets + "; ") if targets else ""),
                 _md(step["reason"]),
                 ", ".join(_code(item)
                           for item in step["depends_on"]) or "none")
            )
    return "".join(lines) + "\n"


def render_change_review(result, output_format="markdown"):
    if output_format == "json":
        return json.dumps(result, ensure_ascii=False, indent=2,
                          sort_keys=True) + "\n"
    if output_format != "markdown":
        raise SimulationError("report format must be json or markdown")
    sku = result.get("sku") or result["proposal"]["sku"]
    lines = [
        "# Cascade change review\n\n",
        "- SKU: %s\n" % _code(sku),
        "- Generated: %s\n" %
        _code(datetime.now(timezone.utc).replace(microsecond=0).isoformat()
              .replace("+00:00", "Z")),
        "\n## Imported data context\n\n",
        _review_context(result),
        "\n## Findings before any proposal\n\n",
        _finding_list(result["baseline"]["findings"]),
    ]
    if result.get("review_type") == "comparison":
        for alternative in result["alternatives"]:
            lines.append(_alternative_markdown(
                alternative["name"], alternative["proposal"],
                alternative["proposed_state"], alternative["impact"],
                alternative["repair_plan"], alternative["rollback"]))
    else:
        lines.append("## Proposed change\n\n")
        lines.append(_alternative_markdown(
            result["proposal"]["operation"]["type"], result["proposal"],
            result["proposed_state"], result["impact"],
            result["repair_plan"], result["rollback"]))
    lines.extend([
        "## Model limits\n\n",
        _md(result["model_note"]) + "\n",
        "\nA finding that no longer matches may reflect a changed scope or status, "
        "not corrected source data. Check each proposed outcome and its "
        "operational consequences before applying anything.\n",
    ])
    return "".join(lines)


def _write_report(path, text, overwrite):
    raw_target = Path(path).expanduser()
    if raw_target.is_symlink():
        raise SimulationError("report destination must not be a symbolic link")
    target = raw_target.resolve()
    if target.exists() and not overwrite:
        raise SimulationError(
            "report already exists; pass --overwrite to replace it")
    target.parent.mkdir(parents=True, exist_ok=True)
    prior_hash = _sha256(target) if target.exists() else None
    with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", delete=False,
            dir=target.parent, prefix=".cascade-report-") as stream:
        temp_path = Path(stream.name)
        stream.write(text)
    try:
        if target.exists() and _sha256(target) != prior_hash:
            raise SimulationError(
                "report destination changed while writing; refusing to replace it")
        if not target.exists() and prior_hash is not None:
            raise SimulationError(
                "report destination disappeared while writing")
        os.replace(temp_path, target)
    finally:
        temp_path.unlink(missing_ok=True)


def _emit_report(result, output_format, output, overwrite):
    text = render_change_review(result, output_format)
    if output:
        _write_report(output, text, overwrite)
    else:
        sys.stdout.write(text)


def _check_report_destination(output, database, input_file=None):
    if not output:
        return
    destination = Path(output).expanduser().resolve()
    protected = {Path(database).expanduser().resolve()}
    if input_file:
        protected.add(Path(input_file).expanduser().resolve())
    if destination in protected:
        raise SimulationError(
            "report destination must not overwrite the store or proposal input")


def _read_json_input(path, label):
    if path:
        with Path(path).open("rb") as source:
            raw = source.read(MAX_PROPOSAL_BYTES + 1)
        if len(raw) > MAX_PROPOSAL_BYTES:
            raise SimulationError("%s JSON exceeds 16 KiB" % label)
        return json.loads(raw.decode("utf-8"))
    raw = sys.stdin.buffer.read(MAX_PROPOSAL_BYTES + 1)
    if len(raw) > MAX_PROPOSAL_BYTES:
        raise SimulationError("%s JSON exceeds 16 KiB" % label)
    return json.loads(raw.decode("utf-8"))


def run_simulate_cli(argv):
    parser = argparse.ArgumentParser(
        prog="relate simulate-change",
        description="Compare modeled findings before and after a safe proposal.")
    parser.add_argument("--database", "-d", required=True)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--proposal", help="ChangeProposal JSON")
    source.add_argument("--proposal-file", help="path to ChangeProposal JSON")
    parser.add_argument("--format", choices=("json", "markdown"),
                        default="json")
    parser.add_argument("--output", help="write report to a new file")
    parser.add_argument("--overwrite", action="store_true",
                        help="replace an existing report file")
    args = parser.parse_args(argv)
    try:
        _check_report_destination(args.output, args.database,
                                  args.proposal_file)
        if args.proposal is not None:
            raw = args.proposal
        else:
            raw = json.dumps(_read_json_input(args.proposal_file, "proposal"))
        if len(raw.encode("utf-8")) > MAX_PROPOSAL_BYTES:
            raise SimulationError("proposal JSON exceeds 16 KiB")
        proposal = json.loads(raw)
        result = simulate_change(args.database, proposal)
        _emit_report(result, args.format, args.output, args.overwrite)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError,
            SimulationError) as error:
        print(json.dumps({"error": {"message": str(error)}},
                         ensure_ascii=False))
        raise SystemExit(2)


def run_compare_cli(argv):
    parser = argparse.ArgumentParser(
        prog="relate compare-changes",
        description="Compare two proposals against one stored baseline.")
    parser.add_argument("--database", "-d", required=True)
    parser.add_argument("--proposals-file", help="JSON file; defaults to stdin")
    parser.add_argument("--format", choices=("json", "markdown"),
                        default="markdown")
    parser.add_argument("--output", help="write report to a new file")
    parser.add_argument("--overwrite", action="store_true",
                        help="replace an existing report file")
    args = parser.parse_args(argv)
    try:
        _check_report_destination(args.output, args.database,
                                  args.proposals_file)
        payload = _read_json_input(args.proposals_file, "comparison")
        if (not isinstance(payload, dict)
                or set(payload) != {"version", "alternatives"}
                or type(payload["version"]) is not int
                or payload["version"] != 1):
            raise SimulationError(
                "comparison JSON must contain version: 1 and alternatives")
        result = compare_changes(args.database, payload["alternatives"])
        _emit_report(result, args.format, args.output, args.overwrite)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError,
            SimulationError) as error:
        print(json.dumps({"error": {"message": str(error)}},
                         ensure_ascii=False))
        raise SystemExit(2)
