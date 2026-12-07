#!/usr/bin/env python3
"""Deterministic and bounded graph-walk and MCP-query checks."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT / "scripts"))

from _support import ensure_runtime  # noqa: E402

ensure_runtime()

import relate
from relate_lib.graph_walk import bounded_neighbourhood
from relate_lib.tools import ToolError, _validate_bounded_query, tool_read_cypher


class GraphWalkTests(unittest.TestCase):
    def setUp(self):
        self.conn = relate.connect(":memory:")
        self.conn.execute(
            "CREATE (p:Product {sku:'ROOT', name:'duplicate'})")
        for name in ("duplicate", "duplicate", "shared"):
            self.conn.execute(
                "CREATE (:Category {name:$name})", {"name": name})
        self.conn.execute(
            "MATCH (p:Product {sku:'ROOT'}), "
            "(a:Category {name:'duplicate'}) "
            "CREATE (p)-[:IN_CATEGORY]->(a)")
        self.conn.execute(
            "MATCH (p:Product {sku:'ROOT'}), "
            "(b:Category {name:'duplicate'}) "
            "WITH p, collect(b) AS categories "
            "UNWIND categories AS b "
            "CREATE (p)-[:LINKED_TO]->(b)")
        self.conn.execute(
            "MATCH (a:Category {name:'duplicate'}), "
            "(b:Category {name:'duplicate'}) "
            "WHERE elementId(a) < elementId(b) "
            "CREATE (a)-[:PEER]->(b)")

        # Use an independent graph for cycle and converging-path checks.
        self.conn.execute(
            "CREATE (a:WalkNode {name:'A'}), "
            "(b:WalkNode {name:'B'}), "
            "(c:WalkNode {name:'same'}), "
            "(d:WalkNode {name:'same'}), "
            "(p:Product {sku:'WALK', name:'walk root'})")
        self.conn.execute(
            "MATCH (p:Product {sku:'WALK'}), "
            "(a:WalkNode {name:'A'}), (b:WalkNode {name:'B'}), "
            "(nodes:WalkNode {name:'same'}) "
            "WITH a, b, collect(nodes) AS pair "
            "WITH a, b, pair[0] AS c, pair[1] AS d "
            "MATCH (p:Product {sku:'WALK'}) "
            "CREATE (p)-[:STARTS]->(a), "
            "(a)-[:LEFT]->(c), (a)-[:RIGHT]->(d), "
            "(c)-[:JOIN]->(b), (d)-[:JOIN]->(b), (b)-[:CYCLE]->(a)")

    def tearDown(self):
        self.conn.close()

    def test_cycles_converging_paths_and_duplicate_names_keep_identity(self):
        first = bounded_neighbourhood(self.conn, "ROOT")
        second = bounded_neighbourhood(self.conn, "ROOT")
        self.assertEqual(first, second)
        ids = [node["id"] for node in first["nodes"]]
        self.assertEqual(len(ids), len(set(ids)))
        categories = [
            node for node in first["nodes"]
            if node["label"] == "Category" and node["name"] == "duplicate"
        ]
        self.assertEqual(len(categories), 2)
        walk_result = bounded_neighbourhood(self.conn, "WALK")
        walk_nodes = [node for node in walk_result["nodes"]
                      if node["label"] == "WalkNode"]
        self.assertEqual(
            len({node["name"] for node in walk_nodes}), 3)
        self.assertEqual(len(walk_nodes), 4)
        self.assertEqual(len(walk_result["edges"]), 6)
        node_ids = set(ids)
        self.assertTrue(all(
            edge["a"] in node_ids and edge["b"] in node_ids
            for edge in first["edges"]))

    def test_node_and_edge_caps_are_hard_and_leave_no_dangling_edges(self):
        for index in range(12):
            self.conn.execute(
                "CREATE (n:Listing {id:$id, name:'same'})",
                {"id": "L-%02d" % index},
            )
            self.conn.execute(
                "MATCH (p:Product {sku:'ROOT'}), "
                "(n:Listing {id:$id}) CREATE (p)-[:OFFERS]->(n)",
                {"id": "L-%02d" % index},
            )

        node_limited = bounded_neighbourhood(
            self.conn, "ROOT", max_nodes=4, max_edges=100)
        self.assertEqual(len(node_limited["nodes"]), 4)
        self.assertEqual(node_limited["truncation_reason"], "node_limit")

        edge_limited = bounded_neighbourhood(
            self.conn, "ROOT", max_nodes=100, max_edges=2)
        self.assertEqual(len(edge_limited["edges"]), 2)
        self.assertEqual(edge_limited["truncation_reason"], "edge_limit")
        for result in (node_limited, edge_limited):
            node_ids = {node["id"] for node in result["nodes"]}
            self.assertTrue(all(
                edge["a"] in node_ids and edge["b"] in node_ids
                for edge in result["edges"]))

    def test_frontier_cycle_edges_are_unique_before_applying_edge_cap(self):
        result = bounded_neighbourhood(
            self.conn, "ROOT", max_nodes=100, max_edges=5)
        self.assertEqual(len(result["edges"]), 5)
        self.assertFalse(result["truncated"])
        node_ids = {node["id"] for node in result["nodes"]}
        self.assertTrue(all(
            edge["a"] in node_ids and edge["b"] in node_ids
            for edge in result["edges"]))

    def test_depth_cap_and_invalid_limits(self):
        self.conn.execute(
            "CREATE (a:DepthNode {name:'0'}), (b:DepthNode {name:'1'}), "
            "(c:DepthNode {name:'2'}), (d:DepthNode {name:'3'}), "
            "(e:DepthNode {name:'4'}), (f:DepthNode {name:'5'})")
        self.conn.execute(
            "MATCH (a:WalkNode {name:'A'}), (n:DepthNode {name:'0'}) "
            "CREATE (a)-[:NEXT]->(n)")
        for index in range(5):
            self.conn.execute(
                "MATCH (a:DepthNode {name:$from}), "
                "(b:DepthNode {name:$to}) CREATE (a)-[:NEXT]->(b)",
                {"from": str(index), "to": str(index + 1)},
            )
        result = bounded_neighbourhood(
            self.conn, "WALK", max_depth=2)
        self.assertTrue(all(node["hops"] <= 2 for node in result["nodes"]))
        self.assertFalse(any(
            node["label"] == "DepthNode" and node["name"] == "5"
            for node in result["nodes"]))
        with self.assertRaises(ValueError):
            bounded_neighbourhood(self.conn, "ROOT", max_seconds=float("nan"))

    def test_a_sibling_product_is_reported_but_never_expanded_through(self):
        """The product boundary is the whole point of the walk.

        Regression guard: without it, one product reaches every other product
        through brand/supplier/category hubs and the walk returns the entire
        catalog from every root — measured at 600/600 roots containing all 600
        products, one distinct product set, median Jaccard 0.653. The fix is
        that a Product is reported as context but is not added to the frontier.
        """
        self.conn.execute(
            "CREATE (root:Product {sku:'A'}), (other:Product {sku:'B'}), "
            "(br:Brand {name:'SharedBrand'}), "
            "(cat:Category {name:'SharedCategory'}), "
            "(deep:Rule {name:'only-reachable-through-B'}), "
            "(near:Rule {name:'reachable-from-A'})")
        self.conn.execute(
            "MATCH (root:Product {sku:'A'}), (br:Brand {name:'SharedBrand'}) "
            "CREATE (root)-[:HAS_BRAND]->(br)")
        self.conn.execute(
            "MATCH (br:Brand {name:'SharedBrand'}), "
            "(other:Product {sku:'B'}) "
            "CREATE (br)-[:HAS_BRAND]->(other)")
        self.conn.execute(
            "MATCH (other:Product {sku:'B'}), "
            "(cat:Category {name:'SharedCategory'}) "
            "CREATE (other)-[:IN_CATEGORY]->(cat)")
        self.conn.execute(
            "MATCH (cat:Category {name:'SharedCategory'}), "
            "(deep:Rule {name:'only-reachable-through-B'}) "
            "CREATE (cat)-[:HIT_BY]->(deep)")
        self.conn.execute(
            "MATCH (root:Product {sku:'A'}), "
            "(near:Rule {name:'reachable-from-A'}) "
            "CREATE (root)-[:HIT_BY]->(near)")

        result = bounded_neighbourhood(self.conn, "A")
        labels = {(n["label"], n["name"]) for n in result["nodes"]}

        # The sibling product is context a reviewer should still see.
        self.assertIn(("Product", "B"), labels)
        # But nothing beyond it is pulled in: B's own category and rule are
        # not this change's context, and expanding B is how one root reaches
        # the whole catalog.
        self.assertNotIn(("Category", "SharedCategory"), labels)
        self.assertNotIn(("Rule", "only-reachable-through-B"), labels)
        # Control: A's own relationships are still followed normally.
        self.assertIn(("Rule", "reachable-from-A"), labels)
        self.assertFalse(result["truncated"])


class ReadCypherBoundsTests(unittest.TestCase):
    def setUp(self):
        self.conn = relate.connect(":memory:")
        for index in range(230):
            self.conn.execute(
                "CREATE (:Item {name:$name})", {"name": "item-%03d" % index})

    def tearDown(self):
        self.conn.close()

    def test_query_limit_bounds_result_and_marks_truncation(self):
        result = json.loads(tool_read_cypher(
            self.conn,
            {"query": "MATCH (n:Item) RETURN n.name AS name ORDER BY name"},
        ))
        self.assertEqual(result["row_count"], 200)
        self.assertEqual(len(result["rows"]), 200)
        self.assertTrue(result["truncated"])

    def test_variable_paths_are_bounded_even_with_relationship_variables(self):
        for query in (
                "MATCH (a)-[*]-(b) RETURN b",
                "MATCH (a)-[r:LINK*1..]-(b) RETURN b",
                "MATCH (a)-[r:LINK*1..5]-(b) RETURN b",
                "MATCH (a)-[:LINK*1..4]-(b) RETURN b; RETURN b"):
            with self.subTest(query=query):
                with self.assertRaises(ToolError):
                    _validate_bounded_query(query)
        self.assertIn(
            "*1..4",
            _validate_bounded_query(
                "MATCH (a)-[r:LINK*1..4]-(b) RETURN b"),
        )
        self.assertIn(
            "RETURN",
            _validate_bounded_query(
                "RETURN 'LIMIT 999; [*]' AS sample; // trailing comment"),
        )

    def test_large_or_parameterized_limits_are_rejected(self):
        for query in (
                "MATCH (n:Item) RETURN n LIMIT 201",
                "MATCH (n:Item) RETURN n LIMIT $row_limit",
                "MATCH (n:Item) RETURN n LIMIT 1 + 1000"):
            with self.subTest(query=query):
                with self.assertRaises(ToolError):
                    tool_read_cypher(self.conn, {"query": query})


if __name__ == "__main__":
    unittest.main()
