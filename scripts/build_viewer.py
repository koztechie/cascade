#!/usr/bin/env python3
"""Build viewer.html — a static blast-radius view generated from the store.

Runs through ./bin/relate, which uses the pinned embedded Python client.
Output: viewer.html at the repo root, opens offline in any browser.
Set CASCADE_VIEWER_OUT to build somewhere else — `check-claims` uses that to
prove the committed artifact matches a fresh build without touching it.
"""
import json
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
RELATE = str(ROOT / "bin" / "relate")
DB = "store/catalog.rl"
TEMPLATE = ROOT / "templates" / "viewer.template.html"
OUTPUT = pathlib.Path(
    os.environ.get("CASCADE_VIEWER_OUT") or (ROOT / "viewer.html")
)

def neighbourhood(sku):
    cmd = [RELATE, "neighbourhood", "--database", DB,
           "--sku", sku, "--mode", "json"]
    proc = subprocess.run(cmd, capture_output=True, text=True, cwd=ROOT)
    if proc.returncode != 0:
        sys.exit("query failed (%d): %s" % (proc.returncode,
                                            proc.stdout or proc.stderr))
    try:
        data = json.loads(proc.stdout)
    except json.JSONDecodeError as error:
        sys.exit("neighbourhood returned invalid JSON: %s" % error)
    if not isinstance(data, dict) or not isinstance(data.get("nodes"), list):
        sys.exit("neighbourhood returned an invalid graph")
    return data


def script_safe_json(value):
    """Keep embedded JSON data inside its script element."""
    return (json.dumps(value, ensure_ascii=False)
            .replace("&", "\\u0026")
            .replace("<", "\\u003c")
            .replace(">", "\\u003e")
            .replace("\u2028", "\\u2028")
            .replace("\u2029", "\\u2029"))


def main():
    params = json.loads((ROOT / "data" / "demo_params.json").read_text())
    sku = params["sku"]

    graph = neighbourhood(sku)
    nodes = {row["id"]: row for row in graph["nodes"]}
    focus_rows = [row for row in graph["nodes"] if row.get("focus")]
    if len(focus_rows) != 1:
        sys.exit("focus product %r not found in %s" % (sku, DB))
    focus_id = focus_rows[0]["id"]
    focus_name = focus_rows[0].get("name") or sku
    edges = graph["edges"]

    # Keep the focus product, its own listings/marketplaces, and everything
    # that is not a sibling SKU: sibling products are context noise, and a
    # marketplace hub would drag in half the store.
    own = {focus_id}
    for edge in edges:
        if edge["rel"] == "OFFERS" and focus_id in (edge["a"], edge["b"]):
            own.add(edge["a"] if edge["b"] == focus_id else edge["b"])
    for edge in edges:
        if edge["rel"] != "PUBLISHED_ON":
            continue
        for listing_id in (edge["a"], edge["b"]):
            other_id = edge["b"] if listing_id == edge["a"] else edge["a"]
            if (listing_id in own
                    and nodes.get(listing_id, {}).get("label") == "Listing"
                    and nodes.get(other_id, {}).get("label") == "Marketplace"):
                own.add(other_id)
    drop_labels = {"Product", "Listing", "Marketplace"}
    keep = ({i for i, r in nodes.items() if r["label"] not in drop_labels}
            | own)
    nodes = {i: r for i, r in nodes.items() if i in keep}

    edges = [edge for edge in edges
             if edge.get("a") in keep and edge.get("b") in keep]

    # Drop nodes that ended up isolated (their neighbours were filtered out):
    # a floating dot is noise, not blast radius.
    connected = {e["a"] for e in edges} | {e["b"] for e in edges}
    nodes = {i: r for i, r in nodes.items()
             if i in connected or i == focus_id}

    # Keep only the component that contains the focus product — anything
    # else is a disconnected island and does not belong to this radius.
    adj = {}
    for e in edges:
        adj.setdefault(e["a"], set()).add(e["b"])
        adj.setdefault(e["b"], set()).add(e["a"])
    seen, stack = {focus_id}, [focus_id]
    while stack:
        cur = stack.pop()
        for nxt in adj.get(cur, ()):
            if nxt not in seen:
                seen.add(nxt)
                stack.append(nxt)
    nodes = {i: r for i, r in nodes.items() if i in seen}
    edges = [e for e in edges if e["a"] in seen and e["b"] in seen]

    payload = {
        "focus_name": focus_name,
        "context_truncated": graph["truncated"],
        "context_truncation_reason": graph["truncation_reason"],
        "context_depth_limit": graph["depth_limit"],
        "nodes": [
            {"id": r["id"], "label": r["label"],
             "name": r.get("name") or r["label"],
             "focus": r["id"] == focus_id}
            for r in nodes.values()
        ],
        "edges": edges,
    }

    html = TEMPLATE.read_text(encoding="utf-8")
    html = html.replace("/*__GRAPH_DATA__*/", script_safe_json(payload))
    OUTPUT.write_text(html, encoding="utf-8")
    print("wrote %s (%d nodes, %d edges)" %
          (OUTPUT.name, len(payload["nodes"]), len(payload["edges"])))

    # Pass M1 legacy: queries run --read-only now, so this is a --check:
    # it cannot write, it only flags a non-canonical store (own data passes).
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "normalize_store.py"),
                        "--check", DB])
    if r.returncode:
        print("note: store is not in canonical synthetic form (fine for your own data; 'make store' normalizes the synthetic build)")


if __name__ == "__main__":
    main()
