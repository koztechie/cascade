#!/usr/bin/env python3
"""The paths a user reaches by getting something wrong.

Every case here is a wrong input rather than a happy path: a malformed
comparison, an unknown command, a busy port, a missing store. Those are what a
first-time user or a skeptical judge actually types, and they were the least
exercised code in the project — these branches were missing until this file
existed.

Run directly (`python3 tests/test_error_paths.py`) or through `make verify`.
"""
import contextlib
import io
import json
import os
import socket
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT / "scripts"))

from _support import disposable_store, ensure_runtime  # noqa: E402

ensure_runtime()

from relate_lib import simulation  # noqa: E402
from relate_lib import web  # noqa: E402

RELATE = ROOT / "bin" / "relate"


def alt(name, proposal):
    return {"name": name, "proposal": proposal}


class ComparisonValidationTests(unittest.TestCase):
    """`compare-changes` must refuse every shape it cannot compare."""

    @classmethod
    def setUpClass(cls):
        cls.store, _params, cls.owns_store = disposable_store(sys.argv)

    def proposal(self, sku="PU-1004", operation=None):
        return {
            "version": 1,
            "sku": sku,
            "operation": operation or {"type": "discontinue_product"},
        }

    def rejects(self, alternatives, fragment):
        with self.assertRaises(simulation.SimulationError) as caught:
            simulation.compare_changes(str(self.store), alternatives)
        self.assertIn(fragment, str(caught.exception))

    def test_requires_exactly_two_alternatives(self):
        self.rejects(None, "requires exactly two")
        self.rejects([], "requires exactly two")
        self.rejects([alt("a", self.proposal())], "requires exactly two")
        self.rejects(
            [alt("a", self.proposal()), alt("b", self.proposal()),
             alt("c", self.proposal())],
            "requires exactly two")

    def test_alternative_must_have_only_name_and_proposal(self):
        self.rejects(
            [dict(alt("a", self.proposal()), extra=1),
             alt("b", self.proposal())],
            "must contain exactly name and proposal")

    def test_names_must_be_non_empty_and_unique(self):
        self.rejects(
            [alt("  ", self.proposal()), alt("b", self.proposal())],
            "1–100 characters")
        self.rejects(
            [alt("same", self.proposal()), alt("same", self.proposal())],
            "must be unique")

    def test_alternatives_must_target_one_sku(self):
        self.rejects(
            [alt("a", self.proposal("PU-1004")),
             alt("b", self.proposal("BR-1343"))],
            "same SKU")

    def test_a_bad_proposal_inside_a_comparison_is_rejected(self):
        self.rejects(
            [alt("a", self.proposal()),
             alt("b", dict(self.proposal(), version=99))],
            "version")

    def test_a_valid_comparison_leaves_the_store_unchanged(self):
        before = simulation._sha256(Path(self.store))
        result = simulation.compare_changes(str(self.store), [
            alt("discontinue", self.proposal()),
            alt("price", dict(
                self.proposal(),
                operation={"type": "set_product_field",
                          "field": "price", "value": 120})),
        ])
        self.assertEqual(result["review_type"], "comparison")
        self.assertEqual(len(result["alternatives"]), 2)
        self.assertEqual(
            [a["name"] for a in result["alternatives"]],
            ["discontinue", "price"])
        for alternative in result["alternatives"]:
            self.assertTrue(alternative["rollback"]["source_unchanged"])
        self.assertEqual(simulation._sha256(Path(self.store)), before)


class ProposalValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.store, _params, cls.owns_store = disposable_store(sys.argv)

    def rejects(self, proposal, fragment):
        with self.assertRaises(simulation.SimulationError) as caught:
            simulation.simulate_change(str(self.store), proposal)
        self.assertIn(fragment, str(caught.exception))

    def test_unknown_version_is_rejected(self):
        self.rejects({"version": 2, "sku": "PU-1004",
                      "operation": {"type": "discontinue_product"}},
                     "version")

    def test_unknown_operation_is_rejected(self):
        self.rejects({"version": 1, "sku": "PU-1004",
                      "operation": {"type": "set_on_fire"}},
                     "operation")

    def test_set_product_field_is_limited_to_known_fields(self):
        self.rejects(
            {"version": 1, "sku": "PU-1004",
             "operation": {"type": "set_product_field",
                           "field": "description", "value": "x"}},
            "field")

    def test_blank_sku_is_rejected(self):
        # An empty SKU would match nothing, so `_product_state` would fail
        # later with a misleading "no Product matches SKU" instead of naming
        # the actual mistake.
        self.rejects({"version": 1, "sku": "   ",
                      "operation": {"type": "discontinue_product"}},
                     "proposal sku must be a non-empty string")

    def test_operation_must_be_an_object(self):
        self.rejects({"version": 1, "sku": "PU-1004",
                      "operation": "discontinue_product"},
                     "proposal operation must be an object")

    def test_discontinue_product_accepts_only_the_type_field(self):
        self.rejects({"version": 1, "sku": "PU-1004",
                      "operation": {"type": "discontinue_product",
                                    "sku": "PU-1004"}},
                     "accepts only the type field")

    def test_set_product_field_requires_exactly_three_keys(self):
        self.rejects({"version": 1, "sku": "PU-1004",
                      "operation": {"type": "set_product_field",
                                    "field": "gtin"}},
                     "exactly type, field and value")

    def test_gtin_must_be_a_non_empty_string(self):
        for value in ("", "   "):
            with self.subTest(value=repr(value)):
                self.rejects({"version": 1, "sku": "PU-1004",
                              "operation": {"type": "set_product_field",
                                            "field": "gtin",
                                            "value": value}},
                             "gtin value must be a non-empty string")

    def test_gtin_length_and_nul_are_rejected(self):
        for value in ("x" * 129, "bad\x00gtin"):
            with self.subTest(length=len(value)):
                self.rejects({"version": 1, "sku": "PU-1004",
                              "operation": {"type": "set_product_field",
                                            "field": "gtin",
                                            "value": value}},
                             "gtin value is too long or contains NUL")

    def test_price_and_cost_must_be_finite_non_negative_numbers(self):
        for field, value in (("price", -1), ("price", "abc"),
                             ("price", True), ("cost", float("nan")),
                             ("cost", float("inf"))):
            with self.subTest(field=field, value=repr(value)):
                self.rejects({"version": 1, "sku": "PU-1004",
                              "operation": {"type": "set_product_field",
                                            "field": field,
                                            "value": value}},
                             "must be a finite non-negative number")


class CommandLineErrorTests(unittest.TestCase):
    def run_relate(self, *args, stdin=""):
        return subprocess.run(
            [str(RELATE), *args],
            input=stdin, capture_output=True, text=True, timeout=30,
        )

    def test_unknown_command_exits_two_with_a_json_error(self):
        completed = self.run_relate("definitely-not-a-command")
        self.assertEqual(completed.returncode, 2)
        self.assertIn("unsupported command", completed.stdout)

    def test_missing_database_is_a_usage_error(self):
        completed = self.run_relate("query")
        self.assertEqual(completed.returncode, 2)
        self.assertIn("missing --database", completed.stdout)

    def test_mcp_server_on_a_missing_store_exits_non_zero(self):
        # A failing server must not report success: a judge piping it into
        # `&&` would otherwise believe the handshake worked.
        completed = self.run_relate(
            "serve", "--mcp", "stdio",
            "--database", str(ROOT / "store" / "does-not-exist.rl"),
            stdin='{"jsonrpc":"2.0","id":1,"method":"initialize",'
                  '"params":{"protocolVersion":"2024-11-05"}}\n')
        self.assertNotEqual(completed.returncode, 0)

    def test_port_already_in_use_is_named_not_a_traceback(self):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as blocker:
            blocker.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            blocker.bind(("127.0.0.1", 0))
            blocker.listen(1)
            port = blocker.getsockname()[1]
            stderr = io.StringIO()
            with contextlib.redirect_stderr(stderr):
                with self.assertRaises(SystemExit) as caught:
                    web.run_simulation_ui(
                        ["--database", str(ROOT / "store" / "catalog.rl"),
                         "--port", str(port)])
            message = str(caught.exception)
        self.assertIn("already in use", message)
        self.assertIn("--port", message)
        self.assertNotIn("Traceback", message)

    def test_port_out_of_range_is_rejected_before_binding(self):
        # The range check is the only thing between a typo and a server trying
        # to bind port 65536; disabling it left every gate green, because no
        # test ever passed an out-of-range port.
        #
        # Only 65536 is used: it is out of range AND unbindable, so a build
        # without the check raises instead of proceeding. Port 0 is out of
        # range but bindable — a mutated build would then *serve* instead of
        # failing, and the test would hang rather than report.
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            with self.assertRaises(SystemExit) as caught:
                web.run_simulation_ui(
                    ["--database", str(ROOT / "store" / "catalog.rl"),
                     "--port", "65536"])
        # argparse prints the reason to stderr and exits with 2.
        self.assertEqual(caught.exception.code, 2)
        self.assertIn("between 1 and 65535", stderr.getvalue())


class ReportAssemblyTests(unittest.TestCase):
    """`scripts/report.sh` must refuse or render every assembly branch.

    `make report` is the artifact people paste into a ticket, and gate 11 only
    ever exercises the malformed-JSON failure. These three scenarios run the
    real script against the committed store (read-only) for the branches no
    gate touches: an unknown SKU, a MODELED_RISK assessment, and a SKU whose
    stored page policy actually produces an unpublish verdict plus a plural
    feed count.
    """

    def run_report(self, sku):
        return subprocess.run(
            ["bash", str(ROOT / "scripts" / "report.sh"),
             str(ROOT / "store" / "catalog.rl")],
            cwd=str(ROOT), env=dict(os.environ, SKU=sku),
            capture_output=True, text=True, timeout=180)

    def test_unknown_sku_fails_before_any_impact_verdict(self):
        completed = self.run_report("SKU-NOT-REAL")
        self.assertEqual(completed.returncode, 1, completed.stdout)
        self.assertIn(
            "report.sh: invalid direct_counts result: "
            "expected one row for the requested SKU; got 0",
            completed.stderr)
        self.assertNotIn("Traceback", completed.stderr)
        # The header names the identifier we do have instead of inventing a
        # product name, and no verdict may follow a SKU we could not resolve.
        self.assertEqual(
            completed.stdout.splitlines()[0],
            "# Cascade impact report — `SKU-NOT-REAL`")
        self.assertNotIn("**Modeled direct impacts:**", completed.stdout)

    def test_modeled_risk_assessment_is_rendered_and_consistency_checked(self):
        completed = self.run_report("AU-1028")
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("**Modeled direct impacts:**", completed.stdout)
        self.assertIn("`MODELED_RISK`", completed.stdout)
        self.assertIn("missing fields: 1", completed.stdout)
        self.assertIn("required-rule category coverage: 1/1", completed.stdout)

    def test_unpublish_verdict_and_plural_feed_count_are_rendered(self):
        completed = self.run_report("KR-1000")
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn(
            "1 linked product page — CONFIRMED by stored policy (unpublish)",
            completed.stdout)
        self.assertIn("2 feeds are attached", completed.stdout)
        self.assertNotIn("no linked product pages", completed.stdout)

    def test_unsupported_page_policy_is_reported_as_review(self):
        # SU-1008's stored lifecycle policy is missing, so its linked page
        # must be called out as REVIEW. Dropping that branch would leave the
        # report claiming there are no linked pages at all.
        completed = self.run_report("SU-1008")
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn(
            "1 linked product page — REVIEW (policy missing or unsupported)",
            completed.stdout)
        self.assertNotIn("no linked product pages", completed.stdout)


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0]], verbosity=2)
