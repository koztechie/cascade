#!/usr/bin/env python3
"""Protocol, malformed-input and strict serve-argument checks."""
import json
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock
from io import StringIO
from contextlib import redirect_stdout

ROOT = Path(__file__).resolve().parents[1]
RELATE = ROOT / "bin" / "relate"
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT / "scripts"))

from _support import disposable_store, ensure_runtime  # noqa: E402

ensure_runtime()

from relate_lib import mcp  # noqa: E402
from relate_lib.simulation import simulate_change  # noqa: E402
from relate_lib.tools import ToolError  # noqa: E402


class MCPProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # `make verify` passes a disposable store; running this file directly
        # builds one instead of raising.
        cls.store, _cls_params, cls.owns_store = disposable_store(sys.argv)

    def run_server(self, payload):
        return subprocess.run(
            [str(RELATE), "serve", "--mcp", "stdio",
             "--database", str(self.store)],
            input=payload,
            capture_output=True,
            # Watchdog, not an assertion: a full gate-05 session
            # measured 15.8-25.9 s under 4-way CPU load.
            timeout=30,
        )

    def test_handshake_json_rpc_errors_and_bounded_line_reader(self):
        messages = [
            {"jsonrpc": "2.0", "id": "init", "method": "initialize",
             "params": {"protocolVersion": "2024-11-05"}},
            {"jsonrpc": "2.0", "id": 1, "method": "ping"},
            {"jsonrpc": "1.0", "id": 2, "method": "ping"},
            {"jsonrpc": "2.0", "id": True, "method": "ping"},
            {"jsonrpc": "2.0", "id": 3, "method": "missing/method"},
            {"jsonrpc": "2.0", "id": 4, "method": "tools/call",
             "params": {"name": "read_cypher", "arguments": []}},
            {"jsonrpc": "2.0", "id": 5, "method": "tools/call",
             "params": {"name": "read_cypher",
                        "arguments": {"query": "RETURN 1", "extra": True}}},
            {"jsonrpc": "2.0", "id": 6, "method": "tools/call",
             "params": {"name": "read_cypher", "arguments": {}}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 7, "method": "initialize",
             "params": {"protocolVersion": "future-version"}},
            {"jsonrpc": "2.0", "id": 8, "method": "ping"},
        ]
        encode = lambda message: json.dumps(message).encode()
        payload = (
            b"\n".join(encode(message) for message in messages[:2])
            + b"\nnot-json\n"
            + b"\n".join(encode(message) for message in messages[2:10])
            + b"\n" + b"x" * 70_000 + b"\n"
            + encode(messages[10]) + b"\n"
        )
        completed = self.run_server(payload)
        self.assertEqual(completed.returncode, 0, completed.stderr.decode())
        responses = [
            json.loads(line)
            for line in completed.stdout.decode().splitlines()
        ]
        def by_id(identity):
            return next(
                response for response in responses
                if type(response.get("id")) is type(identity)
                and response.get("id") == identity
            )

        self.assertEqual(by_id("init")["result"]["protocolVersion"],
                         "2024-11-05")
        self.assertEqual(by_id(1)["result"], {})
        null_id_errors = [response["error"]["code"] for response in responses
                          if response.get("id") is None and "error" in response]
        self.assertEqual(null_id_errors, [-32700, -32600])
        self.assertEqual(by_id(3)["error"]["code"], -32601)
        self.assertEqual(by_id(4)["error"]["code"], -32602)
        self.assertTrue(by_id(5)["result"]["isError"])
        self.assertIn(
            "unknown argument", by_id(5)["result"]["content"][0]["text"])
        self.assertTrue(by_id(6)["result"]["isError"])
        self.assertEqual(
            by_id(7)["result"]["protocolVersion"], "2024-11-05")
        self.assertEqual(by_id(8)["result"], {})
        self.assertEqual(len(responses), 12)

    def test_unknown_serve_options_are_rejected(self):
        for option in ("--bogus", "--host"):
            with self.subTest(option=option):
                completed = subprocess.run(
                    [str(RELATE), "serve", "--mcp", "stdio",
                     "--database", str(self.store), option],
                    capture_output=True,
                    text=True,
                    timeout=30,
                )
                self.assertEqual(completed.returncode, 2)
                self.assertIn("unknown serve option",
                              json.loads(completed.stdout)["error"]["message"])

    def test_unknown_neighbourhood_options_are_rejected(self):
        completed = subprocess.run(
            [str(RELATE), "neighbourhood", "--database", str(self.store),
             "--sku", "PU-1004", "--unbounded"],
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(completed.returncode, 2)

    def test_unknown_query_options_are_rejected(self):
        completed = subprocess.run(
            [str(RELATE), "query", "--database", str(self.store), "--bogus"],
            input="RETURN 1",
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(completed.returncode, 2)
        self.assertIn(
            "unknown flag '--bogus'",
            json.loads(completed.stdout)["error"]["message"])

    def test_unbalanced_brace_cannot_escape_the_call_wrapper(self):
        # read_cypher wraps input as `CALL {\n<query>\n}\nRETURN * LIMIT 201`.
        # Banning ";" is not enough: a lone "}" closes the wrapper early, so
        # this payload used to be accepted as two subqueries.
        from relate_lib.tools import ToolError, _validate_bounded_query
        escape = ("MATCH (n:Item) RETURN n.name AS name } UNION CALL { "
                  "MATCH (n:Item) RETURN n.name AS name")
        with self.assertRaises(ToolError):
            _validate_bounded_query(escape)
        with self.assertRaises(ToolError):
            _validate_bounded_query("MATCH (n {k: 'x'}) RETURN 1 }")
        # A balanced, ordinary query must still pass.
        _validate_bounded_query("MATCH (n {k: 'x'}) RETURN n.k AS k LIMIT 10")

    def test_mcp_preserves_canonical_finding_ids(self):
        proposal = {
            "version": 1,
            "sku": "PU-1004",
            "operation": {"type": "discontinue_product"},
        }
        expected = simulate_change(str(self.store), proposal)
        requests = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize",
             "params": {"protocolVersion": "2024-11-05"}},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/call",
             "params": {"name": "simulate_change",
                        "arguments": {"proposal": proposal}}},
        ]
        completed = self.run_server(
            b"\n".join(json.dumps(item).encode() for item in requests) + b"\n")
        self.assertEqual(completed.returncode, 0, completed.stderr.decode())
        responses = [
            json.loads(line) for line in completed.stdout.decode().splitlines()
        ]
        result = json.loads(
            responses[1]["result"]["content"][0]["text"])
        self.assertEqual(
            [item["finding_id"] for item in result["diff"]["added"]],
            [item["finding_id"] for item in expected["diff"]["added"]])

    def test_get_schema_tool_returns_label_counts_and_properties(self):
        # The tool description tells every agent to call get_schema before
        # writing a query, yet no gate ever executed it: a broken payload
        # would ship green. Assert the shape and the demo-store baseline.
        requests = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize",
             "params": {"protocolVersion": "2024-11-05"}},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/call",
             "params": {"name": "get_schema", "arguments": {}}},
        ]
        completed = self.run_server(
            b"\n".join(json.dumps(item).encode() for item in requests) + b"\n")
        self.assertEqual(completed.returncode, 0, completed.stderr.decode())
        responses = [
            json.loads(line) for line in completed.stdout.decode().splitlines()
        ]
        result = responses[1]["result"]
        self.assertNotEqual(result.get("isError"), True)
        payload = json.loads(result["content"][0]["text"])
        nodes = {row["label"]: row for row in payload["node_types"]}
        self.assertEqual(nodes["Product"]["node_count"], 600)
        self.assertIn("sku", nodes["Product"]["properties"])
        rel_types = {row["type"] for row in payload["relationship_types"]}
        self.assertIn("OFFERS", rel_types)
        self.assertTrue(payload["relationship_types"][0]["patterns"])

    def test_tool_response_over_the_protocol_limit_becomes_an_error(self):
        # The 1 MiB cap replaces an oversized payload with a marked error.
        # Without it an oversized tool result is written to the wire as-is.
        captured = StringIO()
        with redirect_stdout(captured):
            mcp._send_tool_result(7, "x" * (mcp.MAX_RESPONSE_BYTES + 1))
        message = json.loads(captured.getvalue())
        self.assertTrue(message["result"]["isError"])
        self.assertIn("1 MiB", message["result"]["content"][0]["text"])

        captured = StringIO()
        with redirect_stdout(captured):
            mcp._send_tool_result(7, "small payload")
        message = json.loads(captured.getvalue())
        self.assertNotIn("isError", message["result"])
        self.assertEqual(
            message["result"]["content"][0]["text"], "small payload")

    def test_isolated_worker_timeout_is_reported_as_a_tool_error(self):
        # The advertised execution budget must surface as a tool
        # error, not as a hang or a raw traceback.
        with mock.patch.object(
                mcp.subprocess, "run",
                side_effect=mcp.subprocess.TimeoutExpired(
                    cmd=["worker"], timeout=mcp.TOOL_TIMEOUT_SECONDS)):
            with self.assertRaises(ToolError) as raised:
                mcp._isolated_tool(
                    str(self.store), "read_cypher", {"query": "RETURN 1"})
        self.assertIn("-second execution limit", str(raised.exception))
        self.assertIn(str(mcp.TOOL_TIMEOUT_SECONDS), str(raised.exception))


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0]], verbosity=2)
