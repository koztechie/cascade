#!/usr/bin/env python3
"""Bounded checks for the isolated simulation path and its local UI."""
import hashlib
import json
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT / "scripts"))

from _support import disposable_store, ensure_runtime  # noqa: E402

ensure_runtime()

from relate_lib import simulation  # noqa: E402
from relate_lib.web import make_server  # noqa: E402


def proposal(sku, operation):
    return {"version": 1, "sku": sku, "operation": operation}


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class SimulationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # `make verify` passes a disposable store; running this file directly
        # builds one instead of raising.
        cls.store, cls.params, cls.owns_store = disposable_store(
            sys.argv, needs_params=True)
        if not cls.store.is_file():
            raise RuntimeError("store does not exist: " + str(cls.store))

    def assert_source_unchanged(self, before):
        self.assertEqual(digest(self.store), before)

    def test_discontinue_reports_live_listings_without_writing_source(self):
        before_hash = digest(self.store)
        result = simulation.simulate_change(
            str(self.store),
            proposal("PU-1004", {"type": "discontinue_product"}))
        self.assertEqual(result["baseline"]["finding_count"], 0)
        self.assertEqual(result["proposed_state"]["finding_count"], 2)
        self.assertEqual(
            result["baseline"]["assessment"]["assessment_status"],
            "CLEAR_WITHIN_MODEL")
        self.assertEqual(
            result["proposed_state"]["assessment"]["assessment_status"],
            "NOT_ASSESSED")
        self.assertEqual(len(result["diff"]["added"]), 2)
        self.assertTrue(all(
            finding["invariant_id"] ==
            "discontinued_product_has_live_listing"
            for finding in result["diff"]["added"]))
        self.assertEqual(
            [step["action"] for step in result["repair_plan"]],
            ["deactivate_listing", "deactivate_listing", "discontinue_product"])
        self.assertEqual(
            result["repair_plan"][-1]["depends_on"],
            [step["id"] for step in result["repair_plan"][:-1]])
        self.assertEqual(
            result["diff"]["added"][0]["evidence_path"]["steps"][0]["label"],
            "Listing")
        self.assertTrue(result["rollback"]["completed"])
        self.assertTrue(result["rollback"]["source_unchanged"])
        self.assert_source_unchanged(before_hash)

    def test_field_fix_removes_the_matching_model_finding(self):
        before_hash = digest(self.store)
        result = simulation.simulate_change(
            str(self.store),
            proposal("AU-1028", {
                "type": "set_product_field", "field": "gtin",
                "value": "4821234567890"}))
        self.assertGreaterEqual(result["baseline"]["finding_count"], 1)
        self.assertEqual(result["proposed_state"]["finding_count"], 0)
        self.assertEqual(
            result["baseline"]["assessment"]["assessment_status"],
            "MODELED_RISK")
        self.assertEqual(
            result["proposed_state"]["assessment"]["assessment_status"],
            "CLEAR_WITHIN_MODEL")
        self.assertEqual(result["diff"]["added"], [])
        self.assertEqual(
            {finding["invariant_id"] for finding in result["diff"]["removed"]},
            {"required_field_missing"})
        self.assertTrue(all(
            len(finding["finding_id"]) == 64
            and finding["entities"][0] == {"type": "Product", "sku": "AU-1028"}
            for finding in result["diff"]["removed"]))
        path = result["diff"]["removed"][0]["evidence_path"]["steps"]
        mapping = next(step for step in path
                       if step.get("label") == "Mapping")
        self.assertIn("gtin → gtin", mapping["name"])
        self.assertEqual(
            [step["action"] for step in result["repair_plan"]],
            ["set_product_field", "verify_next_feed_sync"])
        self.assert_source_unchanged(before_hash)

    def test_non_risk_change_adds_no_findings(self):
        result = simulation.simulate_change(
            str(self.store),
            proposal("PU-1004", {
                "type": "set_product_field", "field": "gtin",
                "value": "SIMULATED-VALUE"}))
        self.assertEqual(result["diff"]["added"], [])
        self.assertEqual(result["diff"]["removed"], [])
        self.assertEqual(
            result["diff"]["unchanged"], result["baseline"]["findings"])
        self.assertIn("does not validate GTIN format", result["model_note"])

    def test_error_timeout_and_interrupt_leave_source_unchanged(self):
        original = simulation._collect_findings
        for failure in (
                RuntimeError("injected error"),
                TimeoutError("injected timeout"),
                KeyboardInterrupt("injected interrupt")):
            with self.subTest(failure=type(failure).__name__):
                before_hash = digest(self.store)
                calls = 0

                def fail_after_mutation(conn, sku):
                    nonlocal calls
                    calls += 1
                    if calls == 2:
                        raise failure
                    return original(conn, sku)

                with mock.patch.object(
                        simulation, "_collect_findings",
                        side_effect=fail_after_mutation):
                    with self.assertRaises(
                            KeyboardInterrupt if isinstance(
                                failure, KeyboardInterrupt)
                            else simulation.SimulationError):
                        simulation.simulate_change(
                            str(self.store),
                            proposal("PU-1004", {
                                "type": "discontinue_product"}))
                self.assertEqual(calls, 2)
                self.assert_source_unchanged(before_hash)

    def test_a_copy_whose_rollback_did_not_restore_is_reported(self):
        # The simulation only claims `rollback.completed` after re-reading the
        # copy and comparing it with the baseline it recorded. If that guard
        # disappeared, a broken rollback would still be reported as completed.
        before_hash = digest(self.store)
        real_state = simulation._product_state
        calls = {"count": 0}

        def tampered_state(conn, sku):
            calls["count"] += 1
            row = dict(real_state(conn, sku))
            if calls["count"] == 2:  # the read taken after conn.rollback()
                row["status"] = "tampered-by-a-broken-rollback"
            return row

        with mock.patch.object(
                simulation, "_product_state", side_effect=tampered_state):
            with self.assertRaises(simulation.SimulationError) as raised:
                simulation.simulate_change(
                    str(self.store),
                    proposal("PU-1004", {"type": "discontinue_product"}))
        self.assertIn("rollback did not restore", str(raised.exception))
        self.assertEqual(calls["count"], 2)
        self.assert_source_unchanged(before_hash)

    def test_cli_uses_the_same_proposal_contract(self):
        before_hash = digest(self.store)
        change = proposal("PU-1004", {"type": "discontinue_product"})
        canonical = simulation.simulate_change(str(self.store), change)
        completed = subprocess.run(
            [str(ROOT / "bin" / "relate"), "simulate-change",
             "--database", str(self.store)],
            input=json.dumps(change),
            text=True, capture_output=True, check=True)
        result = json.loads(completed.stdout)
        self.assertEqual(len(result["diff"]["added"]), 2)
        self.assertEqual(
            [row["finding_id"] for row in result["diff"]["added"]],
            [row["finding_id"] for row in canonical["diff"]["added"]])
        self.assert_source_unchanged(before_hash)

    def test_canonical_finding_identity_excludes_presentation_values(self):
        first = simulation._finding({
            "invariant_id": "price_below_rule",
            "product_sku": "PU-1004",
            "rule_id": "rule-1",
            "rule_name": "Price floor",
            "category_name": "Sneakers",
            "observed_price": 10,
            "required_price": 20,
        })
        second = simulation._finding({
            "invariant_id": "price_below_rule",
            "product_sku": "PU-1004",
            "rule_id": "rule-1",
            "rule_name": "Seasonal minimum",
            "category_name": "Sneakers",
            "observed_price": 9,
            "required_price": 21,
        })
        self.assertEqual(first["finding_id"], second["finding_id"])
        self.assertNotEqual(first["summary"], second["summary"])
        self.assertNotEqual(first["entities"], second["entities"])

    def test_cli_bounds_and_decodes_proposal_files(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "proposal.json"
            for content, message in (
                    (b"\xff", "utf-8"),
                    (b" " * (simulation.MAX_PROPOSAL_BYTES + 1), "16 KiB")):
                with self.subTest(message=message):
                    path.write_bytes(content)
                    completed = subprocess.run(
                        [str(ROOT / "bin" / "relate"), "simulate-change",
                         "--database", str(self.store),
                         "--proposal-file", str(path)],
                        text=True, capture_output=True)
                    self.assertEqual(completed.returncode, 2)
                    self.assertEqual(completed.stderr, "")
                    self.assertIn(message, json.loads(completed.stdout)
                                  ["error"]["message"])

    def test_loopback_ui_calls_the_shared_simulator(self):
        before_hash = digest(self.store)
        server = make_server(str(self.store), 0)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            root = "http://127.0.0.1:%d" % server.server_port
            with urlopen(root + "/", timeout=5) as response:
                self.assertEqual(response.status, 200)
                page = response.read()
                self.assertIn(b"Analyze change", page)
                self.assertIn(b"Before and after", page)
            with urlopen(root + "/api/store", timeout=5) as response:
                metadata = json.load(response)
            self.assertEqual(metadata["product_count"], 600)
            self.assertEqual(metadata["store_version"], before_hash[:12])
            with urlopen(root + "/api/products?q=PU-1004", timeout=5) as response:
                products = json.load(response)["products"]
            self.assertTrue(any(product["sku"] == "PU-1004"
                                for product in products))
            invalid_host = Request(
                root + "/api/store", headers={"Host": "example.invalid"})
            with self.assertRaises(HTTPError) as error:
                urlopen(invalid_host, timeout=5)
            self.assertEqual(error.exception.code, 403)
            error.exception.close()
            body = json.dumps(proposal(
                "PU-1004", {"type": "discontinue_product"})).encode()
            request = Request(
                root + "/simulate", data=body, method="POST",
                headers={
                    "Content-Type": "application/json",
                    "Origin": root,
                })
            with urlopen(request, timeout=10) as response:
                result = json.load(response)
            self.assertEqual(len(result["diff"]["added"]), 2)
            canonical = simulation.simulate_change(
                str(self.store),
                proposal("PU-1004", {"type": "discontinue_product"}))
            self.assertEqual(
                [row["finding_id"] for row in result["diff"]["added"]],
                [row["finding_id"] for row in canonical["diff"]["added"]])
            invalid_requests = (
                ("host", {"Host": "example.invalid"}, body, 403),
                ("origin", {"Origin": "http://example.invalid"}, body, 403),
                ("body size", {}, b" " * (simulation.MAX_PROPOSAL_BYTES + 1),
                 413),
            )
            for (label, extra_headers, request_body,
                 expected_status) in invalid_requests:
                with self.subTest(rejected=label):
                    headers = {
                        "Content-Type": "application/json",
                        "Origin": root,
                        **extra_headers,
                    }
                    invalid = Request(
                        root + "/simulate", data=request_body, method="POST",
                        headers=headers)
                    with self.assertRaises(HTTPError) as error:
                        urlopen(invalid, timeout=5)
                    self.assertEqual(error.exception.code, expected_status)
                    error.exception.close()
            bad_sku = Request(
                root + "/simulate",
                data=json.dumps(proposal(
                    "SKU-NOT-FOUND", {"type": "discontinue_product"})).encode(),
                method="POST",
                headers={
                    "Content-Type": "application/json",
                    "Origin": root,
                })
            with self.assertRaises(HTTPError) as error:
                urlopen(bad_sku, timeout=5)
            self.assertEqual(error.exception.code, 400)
            self.assertIn(
                "no Product matches SKU",
                json.load(error.exception)["error"]["message"])
            error.exception.close()
            self.assert_source_unchanged(before_hash)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)

    def test_invalid_proposal_and_unknown_sku_are_rejected(self):
        with self.assertRaises(simulation.SimulationError):
            simulation.simulate_change(str(self.store), {
                "version": 1, "sku": "PU-1004",
                "operation": {"type": "discontinue_product"},
                "query": "CREATE (:Bad)",
            })
        with self.assertRaises(simulation.SimulationError):
            simulation.simulate_change(
                str(self.store),
                proposal("SKU-NOT-FOUND", {"type": "discontinue_product"}))

    def test_store_metadata_and_search_are_read_only(self):
        before_hash = digest(self.store)
        metadata = simulation.describe_store(str(self.store))
        products = simulation.search_products(str(self.store), "AU-")
        self.assertEqual(metadata["store_version"], before_hash[:12])
        self.assertEqual(metadata["product_count"], 600)
        self.assertIsNotNone(metadata["recommended_product"])
        # The field means "the recorded fingerprint equals the current
        # generator". For a store that is not the committed demo there is no
        # fingerprint at all, so None is correct; for the demo, `make
        # check-claims` gates the parity, so a False here means data/ is stale.
        # Asserting None unconditionally made this test pass only on the
        # disposable store `make verify` provides, and fail against
        # store/catalog.rl — a guarantee the name did not describe.
        if Path(self.store).resolve() == (ROOT / "store" / "catalog.rl").resolve():
            self.assertIs(metadata["generator_matches_current_source"], True)
        else:
            self.assertIsNone(metadata["generator_matches_current_source"])
        self.assertTrue(products)
        self.assertTrue(all("sku" in product and "name" in product
                            for product in products))
        self.assertLessEqual(len(products), 50)
        self.assert_source_unchanged(before_hash)

    def test_generated_demo_metadata_matches_generator_and_store(self):
        params = json.loads(
            Path(self.params).read_text(encoding="utf-8"))
        self.assertEqual(
            params["generator_sha256"],
            digest(ROOT / "scripts" / "generate_data.py"))
        matches = simulation.search_products(
            str(self.store), params["sku"])
        self.assertTrue(any(product["sku"] == params["sku"]
                            for product in matches))


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0]], verbosity=2)
