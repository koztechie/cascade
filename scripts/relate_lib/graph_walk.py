"""Bounded breadth-first context traversal, separate from modeled findings."""
import argparse
import json
import math
import os
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

from .render import render

MAX_DEPTH = 4
MAX_NODES = 2_000
MAX_EDGES = 6_000
MAX_SECONDS = 4.0
WORKER_TIMEOUT_SECONDS = 5.0
COUNTED_LABELS = {"Listing", "Feed", "Rule", "Campaign", "Page", "Segment"}

ROOT_QUERY = (
    "MATCH (p:Product {sku: $sku}) "
    "RETURN elementId(p) AS id, p.name AS name"
)
EDGE_QUERY = (
    "UNWIND $frontier AS frontier_id "
    "MATCH (n)-[r]-(x) "
    "WHERE elementId(n) = frontier_id "
    "AND NOT elementId(r) IN $seen_edges "
    "RETURN DISTINCT elementId(r) AS edge_id, "
    "elementId(startNode(r)) AS a, elementId(endNode(r)) AS b, "
    "type(r) AS rel, labels(startNode(r))[0] AS a_label, "
    "coalesce(startNode(r).name, startNode(r).url, startNode(r).id, "
    "startNode(r).sku, startNode(r).source_field) AS a_name, "
    "labels(endNode(r))[0] AS b_label, "
    "coalesce(endNode(r).name, endNode(r).url, endNode(r).id, "
    "endNode(r).sku, endNode(r).source_field) AS b_name "
    "ORDER BY edge_id LIMIT $limit"
)


class GraphWalkError(ValueError):
    """The requested product cannot be used as a traversal root."""


def bounded_neighbourhood(conn, sku, max_depth=MAX_DEPTH,
                          max_nodes=MAX_NODES, max_edges=MAX_EDGES,
                          max_seconds=MAX_SECONDS):
    """Return distinct nodes and relationships at shortest distance from SKU."""
    if not isinstance(sku, str) or not sku.strip():
        raise GraphWalkError("SKU must be a non-empty string")
    if (type(max_depth) is not int or type(max_nodes) is not int
            or type(max_edges) is not int or max_depth < 0 or max_nodes < 1
            or max_edges < 0 or not isinstance(max_seconds, (int, float))
            or not math.isfinite(max_seconds) or max_seconds <= 0):
        raise ValueError("graph walk limits must be non-negative and finite")
    started = time.monotonic()
    roots = conn.execute(ROOT_QUERY, {"sku": sku}).fetchmany(2)
    if not roots:
        raise GraphWalkError("no Product matches SKU " + sku)
    if len(roots) != 1:
        raise GraphWalkError("SKU does not identify exactly one Product")

    root = roots[0]
    root_id = root["id"]
    nodes = {
        root_id: {
            "id": root_id,
            "label": "Product",
            "name": root["name"] or sku,
            "hops": 0,
            "focus": True,
        }
    }
    edges = {}
    frontier = [root_id]
    truncated = False
    truncation_reason = None

    for depth in range(1, max_depth + 1):
        if time.monotonic() - started >= max_seconds:
            truncated = True
            truncation_reason = "time_limit"
            break
        remaining_edges = max_edges - len(edges)
        if remaining_edges <= 0:
            truncated = True
            truncation_reason = "edge_limit"
            break

        rows = conn.execute(
            EDGE_QUERY,
            {
                "frontier": frontier,
                "seen_edges": list(edges),
                "limit": remaining_edges + 1,
            },
        ).fetchmany(remaining_edges + 1)
        if len(rows) > remaining_edges:
            truncated = True
            truncation_reason = "edge_limit"
            rows = rows[:remaining_edges]

        next_frontier = set()
        for row in rows:
            if row["a"] not in nodes:
                neighbor_id = row["a"]
                label = row["a_label"]
                name = row["a_name"]
            elif row["b"] not in nodes:
                neighbor_id = row["b"]
                label = row["b_label"]
                name = row["b_name"]
            else:
                neighbor_id = None
            is_new_node = neighbor_id is not None
            if is_new_node and len(nodes) >= max_nodes:
                truncated = True
                truncation_reason = "node_limit"
                break
            edges.setdefault(row["edge_id"], {
                "id": row["edge_id"],
                "a": row["a"],
                "b": row["b"],
                "rel": row["rel"],
            })
            if is_new_node:
                nodes[neighbor_id] = {
                    "id": neighbor_id,
                    "label": label,
                    "name": str(name or label or neighbor_id),
                    "hops": depth,
                    "focus": False,
                }
                next_frontier.add(neighbor_id)

        if truncated:
            break
        if time.monotonic() - started >= max_seconds:
            truncated = True
            truncation_reason = "time_limit"
            break
        if not next_frontier:
            break
        frontier = sorted(next_frontier)

    counts = Counter(
        node["label"] for node in nodes.values()
        if node["label"] in COUNTED_LABELS
    )
    rows = [
        {"type": label, "objects": count}
        for label, count in sorted(
            counts.items(), key=lambda item: (-item[1], item[0]))
    ]
    return {
        "sku": sku,
        "nodes": sorted(
            nodes.values(),
            key=lambda node: (
                node["hops"], node["label"], node["name"], node["id"])),
        "edges": [edges[key] for key in sorted(edges)],
        "counts": rows,
        "depth_limit": max_depth,
        "node_limit": max_nodes,
        "edge_limit": max_edges,
        "truncated": truncated,
        "truncation_reason": truncation_reason,
    }


def run_neighbourhood_cli(argv):
    parser = argparse.ArgumentParser(
        description="Show a bounded four-hop neighbourhood as context.")
    parser.add_argument("--database", "-d", required=True)
    parser.add_argument("--sku", required=True)
    parser.add_argument(
        "--mode", choices=("table", "json", "markdown"), default="table")
    args = parser.parse_args(argv)

    try:
        worker = Path(__file__).with_name("mcp_worker.py")
        scripts = str(Path(__file__).resolve().parents[1])
        env = os.environ.copy()
        env["PYTHONPATH"] = os.pathsep.join(
            item for item in (scripts, env.get("PYTHONPATH", "")) if item)
        completed = subprocess.run(
            [sys.executable, str(worker),
             str(Path(args.database).expanduser().resolve()), "neighbourhood"],
            input=json.dumps({"sku": args.sku}),
            capture_output=True,
            text=True,
            timeout=WORKER_TIMEOUT_SECONDS,
            cwd=str(Path(__file__).resolve().parents[2]),
            env=env,
        )
    except subprocess.TimeoutExpired:
        parser.exit(124, "neighbourhood exceeded the 5-second time limit\n")
    try:
        response = json.loads(completed.stdout)
    except json.JSONDecodeError:
        parser.error("neighbourhood worker returned invalid JSON")
    if not isinstance(response, dict):
        parser.error("neighbourhood worker returned an invalid result")
    if completed.returncode != 0:
        parser.error(response.get("error", "neighbourhood query failed"))
    if not isinstance(response.get("text"), str):
        parser.error("neighbourhood worker returned an invalid result")
    try:
        result = json.loads(response["text"])
    except json.JSONDecodeError:
        parser.error("neighbourhood worker returned invalid graph JSON")

    if args.mode == "json":
        print(json.dumps(result, ensure_ascii=False, default=str))
    else:
        render(result["counts"],
               ["type", "objects"], args.mode)
        # A markdown table runs until the next blank block: without this blank
        # line the summary below is absorbed as a malformed single-cell row.
        print()
        # `counts` deliberately covers only the counted context labels, so the
        # table sums to far fewer objects than the walk actually visited. Without
        # this line a reader who compares the table with README's
        # "1,158 distinct nodes" sees two numbers that never reconcile.
        print("%d objects across the counted context labels — %s distinct "
              "nodes and %s distinct relationships in total"
              % (sum(row["objects"] for row in result["counts"]),
                 format(len(result["nodes"]), ","),
                 format(len(result["edges"]), ",")))
        # Say how much of the product catalog one walk swallowed: on this store
        # it is every product, which is exactly why this number must never be
        # read as an impact count.
        products = sum(1 for node in result["nodes"] if node["label"] == "Product")
        if products:
            print("%s Product nodes in this context — reachability is context, "
                  "not an impact count." % format(products, ","))
        elif result["counts"]:
            print("Context, not an impact count.")
        if result["truncated"]:
            print(
                "Context truncated at %s (%s); direct findings are separate."
                % (result["truncation_reason"], args.sku))
    return 0
