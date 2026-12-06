#!/usr/bin/env python3
"""Run the independent catalog-change benchmark against three local methods."""
import argparse
import csv
import hashlib
import json
import os
import platform
import sqlite3
import statistics
import subprocess
import sys
import tempfile
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from relate_lib import import_csv, simulation  # noqa: E402

BENCHMARK = ROOT / "benchmark"
DATA = BENCHMARK / "data"
CASES_PATH = BENCHMARK / "cases.json"
EXPECTED_PATH = BENCHMARK / "expected.json"
DEFAULT_OUTPUT = BENCHMARK / "results" / "latest.json"
REPEAT_COUNT = 3
METHODS = ("cascade", "sqlite", "csv_table")
MODEL_SCOPE = (
    "Stored required-GTIN mappings for active/pending products; stored "
    "multiplier-based category price floors for active/pending products; and "
    "live listings attached to discontinued products."
)


def _read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def _canonical(value):
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _project_findings(findings):
    projected = [
        {
            "invariant_id": finding["invariant_id"],
            "entities": finding["entities"],
        }
        for finding in findings
    ]
    return sorted(projected, key=_canonical)


def _project_plan(plan):
    keys = (
        "id", "action", "sku", "listing_id", "field", "value", "depends_on")
    return [
        {key: step[key] for key in keys if key in step}
        for step in plan
    ]


def _validate_inputs(cases_doc, expected_doc):
    cases = cases_doc.get("cases")
    expected = expected_doc.get("cases")
    if not isinstance(cases, list) or len(cases) < 20:
        raise ValueError("benchmark requires at least 20 task scenarios")
    if not expected_doc.get("authored_before_benchmark_execution"):
        raise ValueError("expected answers must be recorded before execution")
    if not isinstance(expected, list):
        raise ValueError("expected answers must be a list")
    case_ids = [case.get("id") for case in cases]
    expected_ids = [case.get("id") for case in expected]
    if len(case_ids) != len(set(case_ids)):
        raise ValueError("scenario IDs must be unique")
    if case_ids != expected_ids:
        raise ValueError("scenario and oracle IDs/order must match")
    for case, answer in zip(cases, expected):
        if not case.get("task") or not case.get("sku"):
            raise ValueError("each scenario needs task text and a SKU")
        if not isinstance(case.get("operation"), dict):
            raise ValueError("each scenario needs a typed proposed operation")
        if not all(isinstance(answer.get(key), list)
                   for key in ("before", "after", "plan")):
            raise ValueError("each oracle row needs before, after and plan lists")
        for finding in answer["before"] + answer["after"]:
            if set(finding) != {"invariant_id", "entities"}:
                raise ValueError("oracle findings need complete typed identities")
            if not finding["entities"] or any(
                    "type" not in entity
                    for entity in finding["entities"]):
                raise ValueError("oracle entities need a type and attributes")
        for step in answer["plan"]:
            if not {"id", "action", "depends_on"} <= set(step):
                raise ValueError("oracle plan steps need IDs and dependencies")
    return cases, expected


def _finding(invariant_id, entities):
    return {"invariant_id": invariant_id, "entities": entities}


def _required_finding(product, mapping):
    return _finding("required_field_missing", [
        {"type": "Product", "sku": product["sku"]},
        {
            "type": "Feed",
            "name": mapping["feed_name"],
            "platform": mapping["channel"],
        },
        {"type": "Category", "name": product["category"]},
        {"type": "ProductField", "name": mapping["field"]},
    ])


def _price_finding(product, rule):
    return _finding("price_below_rule", [
        {"type": "Product", "sku": product["sku"]},
        {"type": "Rule", "id": rule["rule_id"], "name": rule["rule_id"]},
        {"type": "Category", "name": product["category"]},
    ])


def _listing_finding(product, listing_id):
    return _finding("discontinued_product_has_live_listing", [
        {"type": "Product", "sku": product["sku"]},
        {"type": "Listing", "id": listing_id},
    ])


def _read_table_data():
    catalog = _read_csv(DATA / "catalog.csv")
    relationships = _read_csv(DATA / "relationships.csv")
    return catalog, relationships


def _table_index():
    catalog, relationships = _read_table_data()
    products = {}
    listings = defaultdict(list)
    mappings = defaultdict(list)
    rules = defaultdict(list)
    for row in catalog:
        products[row["sku"]] = {
            "sku": row["sku"],
            "category": row["category"],
            "cost": float(row["cost"]),
            "price": float(row["price"]),
            "status": row["status"],
            "gtin": row["gtin"] or None,
        }
    for row in relationships:
        if row["record_type"] == "listing":
            listings[row["product_sku"]].append({
                "listing_id": row["listing_id"],
                "status": row["listing_status"],
            })
        elif row["record_type"] == "mapping":
            mappings[row["category"]].append({
                "channel": row["channel"],
                "feed_name": row["feed_name"],
                "field": row["field"],
                "required": row["required"].lower() == "true",
            })
        elif row["record_type"] == "rule":
            rules[row["category"]].append({
                "rule_id": row["rule_id"],
                "multiplier": float(row["rule_value"]),
            })
    return {
        "products": products,
        "listings": listings,
        "mappings": mappings,
        "rules": rules,
    }


def _table_findings(data, product):
    findings = []
    if product["status"] in {"active", "pending"}:
        for mapping in data["mappings"][product["category"]]:
            if (mapping["required"] and mapping["field"] == "gtin"
                    and product["gtin"] is None):
                findings.append(_required_finding(product, mapping))
        for rule in data["rules"][product["category"]]:
            if product["price"] < product["cost"] * rule["multiplier"]:
                findings.append(_price_finding(product, rule))
    elif product["status"] == "discontinued":
        for listing in data["listings"][product["sku"]]:
            if listing["status"] == "live":
                findings.append(
                    _listing_finding(product, listing["listing_id"]))
    return _project_findings(findings)


def _create_sqlite():
    catalog, relationships = _read_table_data()
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript("""
        CREATE TABLE products (
            sku TEXT PRIMARY KEY,
            category TEXT NOT NULL,
            cost REAL NOT NULL,
            price REAL NOT NULL,
            status TEXT NOT NULL,
            gtin TEXT
        );
        CREATE TABLE listings (
            listing_id TEXT PRIMARY KEY,
            product_sku TEXT NOT NULL,
            status TEXT NOT NULL,
            channel TEXT NOT NULL
        );
        CREATE TABLE mappings (
            feed_name TEXT NOT NULL,
            channel TEXT NOT NULL,
            category TEXT NOT NULL,
            field TEXT NOT NULL,
            required INTEGER NOT NULL,
            UNIQUE (feed_name, category, field)
        );
        CREATE TABLE rules (
            rule_id TEXT PRIMARY KEY,
            category TEXT NOT NULL,
            multiplier REAL NOT NULL
        );
    """)
    conn.executemany(
        "INSERT INTO products VALUES (?, ?, ?, ?, ?, ?)",
        [(row["sku"], row["category"], float(row["cost"]),
          float(row["price"]), row["status"], row["gtin"] or None)
         for row in catalog],
    )
    for row in relationships:
        if row["record_type"] == "listing":
            conn.execute(
                "INSERT INTO listings VALUES (?, ?, ?, ?)",
                (row["listing_id"], row["product_sku"],
                 row["listing_status"], row["channel"]),
            )
        elif row["record_type"] == "mapping":
            conn.execute(
                "INSERT INTO mappings VALUES (?, ?, ?, ?, ?)",
                (row["feed_name"], row["channel"], row["category"],
                 row["field"], row["required"].lower() == "true"),
            )
        elif row["record_type"] == "rule":
            conn.execute(
                "INSERT INTO rules VALUES (?, ?, ?)",
                (row["rule_id"], row["category"], float(row["rule_value"])),
            )
    conn.commit()
    return conn


def _sql_findings(conn, sku):
    findings = []
    missing = conn.execute(
        "SELECT p.sku, p.category, m.feed_name, m.channel, m.field "
        "FROM products AS p "
        "JOIN mappings AS m ON m.category = p.category "
        "WHERE p.sku = ? AND p.status IN ('active', 'pending') "
        "AND m.required = 1 AND m.field = 'gtin' "
        "AND p.gtin IS NULL",
        (sku,),
    ).fetchall()
    findings.extend(
        _required_finding(
            {"sku": row["sku"], "category": row["category"]},
            {
                "feed_name": row["feed_name"],
                "channel": row["channel"],
                "field": row["field"],
            },
        )
        for row in missing
    )
    below_floor = conn.execute(
        "SELECT p.sku, p.category, r.rule_id "
        "FROM products AS p "
        "JOIN rules AS r ON r.category = p.category "
        "WHERE p.sku = ? AND p.status IN ('active', 'pending') "
        "AND p.price < p.cost * r.multiplier",
        (sku,),
    ).fetchall()
    findings.extend(
        _price_finding(
            {"sku": row["sku"], "category": row["category"]},
            {"rule_id": row["rule_id"]},
        )
        for row in below_floor
    )
    live_listings = conn.execute(
        "SELECT p.sku, l.listing_id FROM products AS p "
        "JOIN listings AS l ON l.product_sku = p.sku "
        "WHERE p.sku = ? AND p.status = 'discontinued' "
        "AND l.status = 'live'",
        (sku,),
    ).fetchall()
    findings.extend(
        _listing_finding({"sku": row["sku"]}, row["listing_id"])
        for row in live_listings
    )
    return _project_findings(findings)


def _proposal(case):
    return {
        "version": 1,
        "sku": case["sku"],
        "operation": case["operation"],
    }


def _apply_product_operation(product, operation):
    if operation["type"] == "discontinue_product":
        product["status"] = "discontinued"
    else:
        product[operation["field"]] = operation["value"]


def _table_evaluate(data, case):
    sku = case["sku"]
    product = data["products"][sku]
    before = _table_findings(data, product)
    proposed = dict(product)
    _apply_product_operation(proposed, case["operation"])
    after = _table_findings(data, proposed)
    return {"before": before, "after": after,
            "plan": _table_plan(case, after)}


def _sqlite_evaluate(conn, case):
    sku = case["sku"]
    operation = case["operation"]
    before = _sql_findings(conn, sku)
    conn.execute("BEGIN")
    try:
        if operation["type"] == "discontinue_product":
            conn.execute(
                "UPDATE products SET status = 'discontinued' WHERE sku = ?",
                (sku,),
            )
        else:
            field = operation["field"]
            if field not in {"gtin", "price", "cost"}:
                raise ValueError("unsupported benchmark operation field")
            conn.execute(
                "UPDATE products SET %s = ? WHERE sku = ?" % field,
                (operation["value"], sku),
            )
        after = _sql_findings(conn, sku)
    finally:
        conn.rollback()
    return {"before": before, "after": after,
            "plan": _table_plan(case, after)}


def _table_plan(case, after):
    operation = case["operation"]
    steps = []
    if operation["type"] == "discontinue_product":
        listing_ids = sorted(
            entity["id"]
            for finding in after
            if finding["invariant_id"] ==
            "discontinued_product_has_live_listing"
            for entity in finding["entities"]
            if entity["type"] == "Listing"
        )
        dependencies = []
        for listing_id in listing_ids:
            step_id = "deactivate-" + listing_id
            dependencies.append(step_id)
            steps.append({
                "id": step_id,
                "action": "deactivate_listing",
                "listing_id": listing_id,
                "depends_on": [],
            })
        steps.append({
            "id": "discontinue-" + case["sku"],
            "action": "discontinue_product",
            "sku": case["sku"],
            "depends_on": dependencies,
        })
        return steps

    field = operation["field"]
    apply_id = "set-%s-%s" % (field, case["sku"])
    steps.append({
        "id": apply_id,
        "action": "set_product_field",
        "sku": case["sku"],
        "field": field,
        "value": operation["value"],
        "depends_on": [],
    })
    steps.append({
        "id": "verify-%s-%s" % (field, case["sku"]),
        "action": (
            "verify_next_feed_sync" if field == "gtin"
            else "verify_price_rule"
        ),
        "sku": case["sku"],
        "depends_on": [apply_id],
    })
    return steps


def _initialize_cascade():
    temp_dir = tempfile.TemporaryDirectory(
        prefix="cascade-independent-benchmark-",
        dir="/tmp/opencode" if Path("/tmp/opencode").is_dir() else None,
    )
    database = Path(temp_dir.name) / "benchmark.rl"
    imported = import_csv.import_csv(
        DATA / "catalog.csv",
        DATA / "relationships.csv",
        database,
        source_name="Hand-authored independent benchmark fixture",
    )
    if imported["product_count"] != 22:
        raise ValueError("benchmark catalog product count changed")
    return {"database": database, "temp_dir": temp_dir}


def _initialize_sqlite():
    return {"connection": _create_sqlite()}


def _initialize_table():
    return _table_index()


def _evaluate_cascade(state, case):
    result = simulation.simulate_change(
        str(state["database"]), _proposal(case))
    return {
        "before": result["baseline"]["findings"],
        "after": result["proposed_state"]["findings"],
        "plan": _project_plan(result["repair_plan"]),
    }


def _call_method(method, state, case):
    if method == "cascade":
        return _evaluate_cascade(state, case)
    if method == "sqlite":
        return _sqlite_evaluate(state["connection"], case)
    return _table_evaluate(state, case)


def _compare_findings(expected, actual):
    expected_counts = Counter(_canonical(finding) for finding in expected)
    actual_counts = Counter(_canonical(finding) for finding in actual)
    false_positives = []
    false_negatives = []
    for key, count in (actual_counts - expected_counts).items():
        false_positives.extend([json.loads(key)] * count)
    for key, count in (expected_counts - actual_counts).items():
        false_negatives.extend([json.loads(key)] * count)
    return {
        "true_positives": sum((expected_counts & actual_counts).values()),
        "false_positives": false_positives,
        "false_negatives": false_negatives,
        "exact_match": not false_positives and not false_negatives,
    }


def _plan_matches(expected, actual):
    expected_by_id = {step["id"]: step for step in expected}
    actual_by_id = {step["id"]: step for step in actual}
    if (len(expected_by_id) != len(expected)
            or len(actual_by_id) != len(actual)
            or expected_by_id.keys() != actual_by_id.keys()):
        return False
    for step_id, expected_step in expected_by_id.items():
        actual_step = actual_by_id[step_id]
        expected_dependencies = expected_step["depends_on"]
        actual_dependencies = actual_step["depends_on"]
        if (set(expected_dependencies) != set(actual_dependencies)
                or len(expected_dependencies) != len(set(expected_dependencies))
                or len(actual_dependencies) != len(set(actual_dependencies))):
            return False
        expected_fields = {
            key: value for key, value in expected_step.items()
            if key != "depends_on"
        }
        actual_fields = {
            key: value for key, value in actual_step.items()
            if key != "depends_on"
        }
        if expected_fields != actual_fields:
            return False
    positions = {step["id"]: index for index, step in enumerate(actual)}
    return all(
        dependency in positions and positions[dependency] < positions[step["id"]]
        for step in actual
        for dependency in step["depends_on"]
    )


def _run_one(method, state, case, expected):
    started = time.perf_counter_ns()
    error = None
    try:
        output = _call_method(method, state, case)
        before = _project_findings(output["before"])
        after = _project_findings(output["after"])
        plan = _project_plan(output["plan"])
    except Exception as exception:  # Keep failures in the raw benchmark record.
        error = "%s: %s" % (type(exception).__name__, exception)
        before, after, plan = [], [], []
    elapsed_ms = (time.perf_counter_ns() - started) / 1_000_000

    before_score = _compare_findings(expected["before"], before)
    after_score = _compare_findings(expected["after"], after)
    plan_match = _plan_matches(expected["plan"], plan)
    return {
        "elapsed_ms": round(elapsed_ms, 3),
        "task_to_plan_ms": round(elapsed_ms, 3),
        "error": error,
        "before": before,
        "after": after,
        "plan": plan,
        "scoring": {
            "before": before_score,
            "after": after_score,
            "plan_match": plan_match,
            "exact_case_match": (
                before_score["exact_match"]
                and after_score["exact_match"]
                and plan_match
                and error is None
            ),
        },
    }


def _ratio(numerator, denominator):
    return numerator / denominator if denominator else None


def _summarize(method_results, cold_start_ms):
    tp = fp = fn = state_count = exact_states = plan_count = plan_matches = 0
    failed_case_runs = execution_errors = 0
    successful_times = []
    attempted_times = []
    failed_cases = []
    for case_result in method_results:
        for run in case_result["repetitions"]:
            attempted_times.append(run["elapsed_ms"])
            if run["error"]:
                execution_errors += 1
            else:
                successful_times.append(run["task_to_plan_ms"])
            case_exact = True
            for state_name in ("before", "after"):
                score = run["scoring"][state_name]
                tp += score["true_positives"]
                fp += len(score["false_positives"])
                fn += len(score["false_negatives"])
                state_count += 1
                exact_states += int(score["exact_match"])
                case_exact = case_exact and score["exact_match"]
            plan_count += 1
            plan_matches += int(run["scoring"]["plan_match"])
            case_exact = case_exact and run["scoring"]["plan_match"]
            if not case_exact or run["error"]:
                failed_case_runs += 1
                failed_cases.append({
                    "case_id": case_result["id"],
                    "repetition": run["repetition"],
                    "error": run["error"],
                    "false_positives": (
                        run["scoring"]["before"]["false_positives"]
                        + run["scoring"]["after"]["false_positives"]
                    ),
                    "false_negatives": (
                        run["scoring"]["before"]["false_negatives"]
                        + run["scoring"]["after"]["false_negatives"]
                    ),
                    "plan_match": run["scoring"]["plan_match"],
                })
    return {
        "cold_start_ms": round(cold_start_ms, 3)
        if cold_start_ms is not None else None,
        "task_to_plan_latency_ms": {
            "successful_samples": len(successful_times),
            "attempted_samples": len(attempted_times),
            "median": round(statistics.median(successful_times), 3)
            if successful_times else None,
            "min": round(min(successful_times), 3)
            if successful_times else None,
            "max": round(max(successful_times), 3)
            if successful_times else None,
        },
        "finding_metrics": {
            "true_positives": tp,
            "false_positives": fp,
            "false_negatives": fn,
            "precision": _ratio(tp, tp + fp),
            "recall": _ratio(tp, tp + fn),
            "finding_states_compared": state_count,
            "exact_finding_states": exact_states,
        },
        "action_plan_metrics": {
            "plans_compared": plan_count,
            "exact_plans": plan_matches,
        },
        "failed_case_runs": failed_case_runs,
        "execution_errors": execution_errors,
        "failures": failed_cases,
    }


def _source_fingerprint():
    paths = [
        BENCHMARK / "cases.json",
        BENCHMARK / "expected.json",
        BENCHMARK / "run.py",
        DATA / "catalog.csv",
        DATA / "relationships.csv",
        ROOT / "scripts" / "relate_lib" / "import_csv.py",
        ROOT / "scripts" / "relate_lib" / "simulation.py",
        ROOT / "queries" / "parts" / "change_required_field_findings.cypher",
        ROOT / "queries" / "parts" / "change_discontinued_listing_findings.cypher",
        ROOT / "queries" / "parts" / "change_price_floor_findings.cypher",
    ]
    digest = hashlib.sha256()
    for path in paths:
        relative = path.relative_to(ROOT).as_posix()
        digest.update(relative.encode("utf-8") + b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


def _git_context():
    try:
        head = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True,
            capture_output=True, text=True,
        ).stdout.strip()
        dirty = bool(subprocess.run(
            ["git", "status", "--porcelain"], cwd=ROOT, check=True,
            capture_output=True, text=True,
        ).stdout.strip())
        return {"head": head, "working_tree_dirty": dirty}
    except (OSError, subprocess.CalledProcessError):
        return {"head": None, "working_tree_dirty": None}


def _environment():
    try:
        relate_version = metadata.version("relate_db")
    except metadata.PackageNotFoundError:
        relate_version = None
    return {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "sqlite": sqlite3.sqlite_version,
        "relate_db": relate_version,
    }


def _atomic_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", newline="\n", delete=False,
                dir=path.parent, prefix=".benchmark-", suffix=".tmp") as stream:
            temporary = Path(stream.name)
            json.dump(value, stream, ensure_ascii=False, indent=2,
                      sort_keys=True)
            stream.write("\n")
        os.replace(temporary, path)
    finally:
        if temporary and temporary.exists():
            temporary.unlink()


def _write_devpost_summary(result):
    metrics = result["metrics"]
    lines = [
        "# Copy-ready evidence summary for Devpost\n",
        "\n",
        "Cascade was checked on **%d hand-authored synthetic catalog-change "
        "scenarios**, each run %d times against the same separate CSV fixture "
        "and a manually recorded expected-answer set. The scenarios cover "
        "required-field mappings, multiplier-based price floors, and live "
        "listings on discontinued products, including similar-but-unrelated "
        "records as negative controls. No query generated the fixture or "
        "expected answers.\n\n"
        % (result["scenario_count"], result["repetitions_per_scenario"]),
        "| Method | Precision | Recall | False positives | False negatives | "
        "Exact finding-state sets | Exact action plans | Cold start (ms) | "
        "Median machine task-to-plan (ms) |\n",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |\n",
    ]
    labels = {
        "cascade": "Cascade / Relate",
        "sqlite": "SQLite SQL",
        "csv_table": "CSV table lookups",
    }
    for method in METHODS:
        summary = metrics[method]
        finding = summary["finding_metrics"]
        plan = summary["action_plan_metrics"]
        lines.append(
            "| %s | %s | %s | %d | %d | %d/%d | %d/%d | %s | %s |\n"
            % (
                labels[method],
                _format_percent(finding["precision"]),
                _format_percent(finding["recall"]),
                finding["false_positives"],
                finding["false_negatives"],
                finding["exact_finding_states"],
                finding["finding_states_compared"],
                plan["exact_plans"],
                plan["plans_compared"],
                summary["cold_start_ms"],
                summary["task_to_plan_latency_ms"]["median"],
            )
        )
    lines.extend([
        "\nThese are local machine timings, not human completion times or a "
        "statistical performance study. A typed proposed operation was supplied "
        "with each task, so natural-language interpretation was not measured. "
        "Cold start measures loading the CSVs and preparing each method's local "
        "representation; Python process launch is excluded. SQLite uses direct "
        "joins, and the table baseline uses standard-library CSV lookups. The "
        "fixture is synthetic: the results do not establish marketplace "
        "acceptance or production accuracy. Independent e-commerce practitioner "
        "review and real anonymized incident stories have not yet been obtained.\n",
    ])
    summary_path = BENCHMARK / "DEVPOST-SUMMARY.md"
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", newline="\n", delete=False,
                dir=summary_path.parent, prefix=".devpost-summary-",
                suffix=".tmp") as stream:
            temporary = Path(stream.name)
            stream.writelines(lines)
        os.replace(temporary, summary_path)
    finally:
        if temporary and temporary.exists():
            temporary.unlink()


def _format_ratio(value):
    return "n/a" if value is None else "%.3f" % value


def _format_percent(value):
    return "n/a" if value is None else "%.1f%%" % (100 * value)


def run_benchmark(output_path=DEFAULT_OUTPUT, repeat_count=REPEAT_COUNT):
    cases_doc = _read_json(CASES_PATH)
    expected_doc = _read_json(EXPECTED_PATH)
    cases, expected = _validate_inputs(cases_doc, expected_doc)
    expected_by_id = {answer["id"]: answer for answer in expected}
    initializers = {
        "cascade": _initialize_cascade,
        "sqlite": _initialize_sqlite,
        "csv_table": _initialize_table,
    }
    states = {}
    cold_starts = {}
    initialization_errors = {}
    for method in METHODS:
        started = time.perf_counter_ns()
        try:
            states[method] = initializers[method]()
            cold_starts[method] = (
                time.perf_counter_ns() - started) / 1_000_000
        except Exception as exception:
            states[method] = None
            cold_starts[method] = None
            initialization_errors[method] = (
                "%s: %s" % (type(exception).__name__, exception))

    case_results = []
    for case in cases:
        method_results = {}
        for method in METHODS:
            repetitions = []
            for repetition in range(1, repeat_count + 1):
                if method in initialization_errors:
                    run = {
                        "elapsed_ms": 0.0,
                        "task_to_plan_ms": 0.0,
                        "error": "cold start failed: "
                        + initialization_errors[method],
                        "before": [],
                        "after": [],
                        "plan": [],
                    }
                    before = _compare_findings(
                        expected_by_id[case["id"]]["before"], [])
                    after = _compare_findings(
                        expected_by_id[case["id"]]["after"], [])
                    run["scoring"] = {
                        "before": before,
                        "after": after,
                        "plan_match": False,
                        "exact_case_match": False,
                    }
                else:
                    run = _run_one(
                        method, states[method], case,
                        expected_by_id[case["id"]],
                    )
                run["repetition"] = repetition
                repetitions.append(run)
            method_results[method] = {"repetitions": repetitions}
        case_results.append({
            "id": case["id"],
            "task": case["task"],
            "sku": case["sku"],
            "operation": case["operation"],
            "expected": expected_by_id[case["id"]],
            "methods": method_results,
        })

    for method, state in states.items():
        if method == "cascade" and state:
            state["temp_dir"].cleanup()
        elif method == "sqlite" and state:
            state["connection"].close()

    summaries = {
        method: _summarize(
            [case["methods"][method] | {"id": case["id"]}
             for case in case_results],
            cold_starts[method],
        )
        for method in METHODS
    }
    passed = all(
        summary["finding_metrics"]["false_positives"] == 0
        and summary["finding_metrics"]["false_negatives"] == 0
        and summary["action_plan_metrics"]["exact_plans"]
        == summary["action_plan_metrics"]["plans_compared"]
        and summary["failed_case_runs"] == 0
        for summary in summaries.values()
    )
    result = {
        "schema_version": 1,
        "created_at_utc": datetime.now(timezone.utc).isoformat(
            timespec="seconds").replace("+00:00", "Z"),
        "status": "PASS" if passed else "FAIL",
        "scenario_count": len(cases),
        "repetitions_per_scenario": repeat_count,
        "model_scope": MODEL_SCOPE,
        "benchmark_source": cases_doc["case_source"],
        "expected_answer_method": expected_doc["method"],
        "source_fingerprint_sha256": _source_fingerprint(),
        "git": _git_context(),
        "environment": _environment(),
        "cold_start_definition": (
            "Elapsed local initialization from the two CSV inputs to a ready "
            "Cascade store, SQLite in-memory schema/data, or indexed CSV-table "
            "representation. Python process launch is excluded."
        ),
        "task_to_plan_definition": (
            "Elapsed machine time per scenario for baseline findings, applying "
            "the supplied typed proposal to an isolated/rolled-back state, "
            "proposed-state findings, and the action plan. The natural-language "
            "task is included in the case, but a typed operation is pre-supplied; "
            "human task interpretation and source-system execution are excluded."
        ),
        "comparison_notes": [
            "All methods use the same hand-authored CSV fixture and manual oracle.",
            "SQLite uses direct parameterized joins and a rollback transaction; no ORM or deliberately recursive SQL is used.",
            "The CSV-table baseline uses standard-library CSV lookups and an in-memory overlay; it is not a timed Excel/Google Sheets user study.",
            "Three repetitions are reported per scenario; this is one local machine run, not a statistical performance study.",
            "Finding identity is the exact invariant plus complete typed entity attributes; presentation summaries and generated hash IDs are excluded from semantic scoring.",
            "Independent actions may be returned in either order; a plan matches only if every expected action and dependency is present and dependency order is respected.",
        ],
        "cold_start_ms": {
            method: summaries[method]["cold_start_ms"] for method in METHODS
        },
        "metrics": summaries,
        "cases": case_results,
    }
    _atomic_json(output_path, result)
    if output_path.resolve() == DEFAULT_OUTPUT.resolve():
        _write_devpost_summary(result)

    print("benchmark: %s (%d scenarios, %d repetitions each)" %
          (result["status"], len(cases), repeat_count))
    for method in METHODS:
        summary = summaries[method]
        finding = summary["finding_metrics"]
        latency = summary["task_to_plan_latency_ms"]["median"]
        print(
            "%s: precision=%s recall=%s FP=%d FN=%d "
            "plans=%d/%d cold_start_ms=%s median_task_to_plan_ms=%s" %
            (
                method,
                _format_ratio(finding["precision"]),
                _format_ratio(finding["recall"]),
                finding["false_positives"],
                finding["false_negatives"],
                summary["action_plan_metrics"]["exact_plans"],
                summary["action_plan_metrics"]["plans_compared"],
                summary["cold_start_ms"],
                latency,
            )
        )
    print("raw results: %s" % output_path)
    return 0 if passed else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output", type=Path, default=DEFAULT_OUTPUT,
        help="raw JSON result destination (default: benchmark/results/latest.json)")
    parser.add_argument(
        "--repeat", type=int, default=REPEAT_COUNT,
        help="measured repetitions per scenario and method (default: 3)")
    args = parser.parse_args(argv)
    if args.repeat < 1 or args.repeat > 25:
        parser.error("--repeat must be between 1 and 25")
    try:
        return run_benchmark(args.output, args.repeat)
    except Exception as error:
        print("benchmark: setup failed: %s: %s" %
              (type(error).__name__, error), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
