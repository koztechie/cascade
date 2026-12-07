#!/usr/bin/env python3
"""CSV-import validation, idempotence, provenance and review-report checks."""
import csv
import hashlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT / "scripts"))

from _support import ensure_runtime  # noqa: E402

ensure_runtime()

from relate_lib import import_csv as csv_import
from relate_lib import simulation


CATALOG = ROOT / "examples" / "import" / "catalog.csv"
RELATIONSHIPS = ROOT / "examples" / "import" / "relationships.csv"
SOURCE_NAME = "CC0 sample test catalog"
SOURCE_URL = "https://csvtodashboard.com/sample-products-csv"


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def csv_text(headers, rows):
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=headers, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue()


class CSVImportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="cascade-import-test-")
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.store = self.directory / "user-catalog.rl"

    def import_sample(self, **options):
        return csv_import.import_csv(
            CATALOG, RELATIONSHIPS, self.store,
            SOURCE_NAME, SOURCE_URL, **options)

    def test_import_is_idempotent_and_preserves_provenance(self):
        demo_hash = digest(ROOT / "store" / "catalog.rl")
        first = self.import_sample()
        second = self.import_sample()
        self.assertFalse(first["idempotent_repeat"])
        self.assertTrue(second["idempotent_repeat"])
        self.assertEqual(first["source"]["received_at"],
                         second["source"]["received_at"])
        self.assertEqual(first["product_count"], 100)
        self.assertEqual(first["listing_count"], 90)
        self.assertEqual(
            first["context_completeness"]["complete_context_percent"], 100.0)
        self.assertEqual(first["source"]["source_name"], SOURCE_NAME)
        self.assertEqual(first["source"]["source_url"], SOURCE_URL)
        self.assertEqual(demo_hash, digest(ROOT / "store" / "catalog.rl"))

        import relate
        conn = relate.connect(str(self.store), read_only=True)
        try:
            count = conn.execute(
                "MATCH (p:Product) RETURN count(p) AS count").fetchall()[0]
            relationship_counts = conn.execute(
                "MATCH (l:Listing) WITH count(l) AS listings "
                "MATCH (m:Mapping) WITH listings, count(m) AS mappings "
                "MATCH (r:Rule) RETURN listings, mappings, count(r) AS rules"
            ).fetchall()[0]
            batch = conn.execute(
                "MATCH (b:ImportBatch) RETURN b.received_at AS received_at, "
                "b.catalog_sha256 AS catalog_sha256").fetchall()[0]
        finally:
            conn.close()
        self.assertEqual(count["count"], 100)
        self.assertEqual(relationship_counts, {
            "listings": 90, "mappings": 7, "rules": 7})
        self.assertEqual(batch["received_at"], first["source"]["received_at"])
        self.assertEqual(batch["catalog_sha256"],
                         first["source"]["catalog_sha256"])

        cli_store = self.directory / "cli-import.rl"
        completed = subprocess.run(
            [str(ROOT / "bin" / "relate"), "import-csv",
             "--catalog", str(CATALOG),
             "--relationships", str(RELATIONSHIPS),
             "--database", str(cli_store),
             "--source-name", SOURCE_NAME],
            text=True, capture_output=True, check=True)
        self.assertEqual(json.loads(completed.stdout)["product_count"], 100)

    def test_import_enforces_unique_keys_and_required_properties(self):
        self.import_sample()
        import relate

        conn = relate.connect(str(self.store))
        try:
            constraints = {
                row["name"]: row for row in conn.execute(
                    "SHOW CONSTRAINTS").fetchall()
            }
            expected = {
                "product_sku_unique", "product_sku_present",
                "listing_id_unique", "listing_id_present",
                "category_name_unique", "category_name_present",
            }
            self.assertEqual(set(constraints), expected)

            indexes = conn.execute("SHOW INDEXES").fetchall()
            self.assertTrue(expected.intersection(
                row["owningConstraint"] for row in indexes
                if row["owningConstraint"] is not None
            ))
            self.assertEqual(
                expected - {
                    "product_sku_present", "listing_id_present",
                    "category_name_present",
                },
                {
                    row["owningConstraint"] for row in indexes
                    if row["owningConstraint"] is not None
                },
            )

            product_sku = conn.execute(
                "MATCH (p:Product) RETURN p.sku AS value LIMIT 1"
            ).fetchone()["value"]
            listing_id = conn.execute(
                "MATCH (l:Listing) RETURN l.id AS value LIMIT 1"
            ).fetchone()["value"]
            category_name = conn.execute(
                "MATCH (c:Category) RETURN c.name AS value LIMIT 1"
            ).fetchone()["value"]
            for query, params in (
                    ("CREATE (:Product {sku:$value})",
                     {"value": product_sku}),
                    ("CREATE (:Product {name:'missing SKU'})", {}),
                    ("CREATE (:Listing {id:$value})",
                     {"value": listing_id}),
                    ("CREATE (:Listing {url:'missing ID'})", {}),
                    ("CREATE (:Category {name:$value})",
                     {"value": category_name}),
                    ("CREATE (:Category {})", {})):
                with self.subTest(query=query):
                    with self.assertRaises(relate.IntegrityError):
                        conn.execute(query, params)
        finally:
            conn.close()

    def test_validation_reports_duplicates_unknown_records_and_orphans(self):
        with CATALOG.open(newline="", encoding="utf-8") as stream:
            catalog_rows = list(csv.DictReader(stream))
        bad_catalog = self.directory / "bad-catalog.csv"
        bad_catalog.write_text(
            csv_text(csv_import.CATALOG_HEADERS,
                     catalog_rows + [catalog_rows[0]]),
            encoding="utf-8")

        with RELATIONSHIPS.open(newline="", encoding="utf-8") as stream:
            relationship_rows = list(csv.DictReader(stream))
        relationship_rows.extend([
            {
                "record_type": "listing", "product_sku": "MISSING-SKU",
                "listing_id": "LIST-ORPHAN", "listing_status": "live",
                "channel": "Sample Marketplace",
            },
            {
                "record_type": "listing", "product_sku": catalog_rows[0]["sku"],
                "listing_id": "", "listing_status": "live",
                "channel": "Sample Marketplace",
            },
            {
                "record_type": "mapping", "channel": "Sample Marketplace",
                "feed_name": "Sample Feed", "category": "UNKNOWN",
                "field": "gtin", "required": "true",
            },
            {"record_type": "mystery"},
        ])
        bad_relationships = self.directory / "bad-relationships.csv"
        bad_relationships.write_text(
            csv_text(csv_import.RELATIONSHIP_HEADERS, relationship_rows),
            encoding="utf-8")

        with self.assertRaises(csv_import.ImportError) as raised:
            csv_import.import_csv(
                bad_catalog, bad_relationships, self.store)
        message = str(raised.exception)
        self.assertIn("duplicate SKU", message)
        self.assertIn("unknown product SKU", message)
        self.assertIn("required fields are blank: listing_id", message)
        self.assertIn("unknown category 'UNKNOWN'", message)
        self.assertIn("unrecognized record_type 'mystery'", message)
        self.assertFalse(self.store.exists())

    def test_row_level_validation_branches_each_report_their_own_error(self):
        # One bad row per branch: a regression that dropped any single check
        # would let malformed rows into a store that claims to be validated.
        with CATALOG.open(newline="", encoding="utf-8") as stream:
            catalog_rows = list(csv.DictReader(stream))
        anchor = catalog_rows[0]
        bad_catalog = self.directory / "bad-rows-catalog.csv"
        bad_catalog.write_text(csv_text(csv_import.CATALOG_HEADERS, catalog_rows + [
            dict(anchor, sku="SKU-BAD-STATUS", status="exploded"),
            dict(anchor, sku="SKU-BAD-STOCK", stock="many"),
            dict(anchor, sku="SKU-NEG-STOCK", stock="-5"),
        ]), encoding="utf-8")

        with RELATIONSHIPS.open(newline="", encoding="utf-8") as stream:
            relationship_rows = list(csv.DictReader(stream))
        mapping = next(row for row in relationship_rows
                       if row["record_type"] == "mapping")
        relationship_rows.extend([
            # duplicate listing_id
            {"record_type": "listing", "product_sku": "SKU-30001",
             "listing_id": "LIST-SKU-30001", "listing_status": "live",
             "channel": "Sample Marketplace"},
            # unrecognized listing_status
            {"record_type": "listing", "product_sku": "SKU-30001",
             "listing_id": "LIST-BAD-STATUS", "listing_status": "frozen",
             "channel": "Sample Marketplace"},
            # only the modeled gtin mapping is supported
            dict(mapping, category="Audio", field="price"),
            # required must be true or false
            dict(mapping, category="Audio", required="perhaps"),
            # one feed may not point at more than one channel
            dict(mapping, category="Audio", channel="Other Marketplace"),
            # duplicate feed/category/field identity
            dict(mapping, category="Decor"),
            # unrecognized rule_type
            {"record_type": "rule", "category": "Office",
             "rule_id": "RULE-BAD-TYPE", "rule_type": "discount",
             "rule_value": "1.5"},
            # duplicate rule_id
            {"record_type": "rule", "category": "Audio",
             "rule_id": "price-floor-audio", "rule_type":
             "price_floor_multiplier", "rule_value": "1.35"},
        ])
        bad_relationships = self.directory / "bad-rows-relationships.csv"
        bad_relationships.write_text(
            csv_text(csv_import.RELATIONSHIP_HEADERS, relationship_rows),
            encoding="utf-8")

        with self.assertRaises(csv_import.ImportError) as raised:
            csv_import.import_csv(bad_catalog, bad_relationships, self.store)
        message = str(raised.exception)
        for expected in (
                "unrecognized status 'exploded'",
                "stock must be a non-negative integer",
                "duplicate listing_id 'LIST-SKU-30001'",
                "unrecognized listing_status 'frozen'",
                "only the modeled 'gtin' mapping is supported",
                "required must be true or false",
                "points to more than one channel",
                "duplicate feed/category/field mapping",
                "unrecognized rule_type 'discount'",
                "duplicate rule_id 'price-floor-audio'"):
            with self.subTest(expected=expected):
                self.assertIn(expected, message)
        self.assertFalse(self.store.exists())

    def test_a_catalog_without_a_single_valid_product_row_is_rejected(self):
        with CATALOG.open(newline="", encoding="utf-8") as stream:
            catalog_rows = list(csv.DictReader(stream))
        empty_catalog = self.directory / "all-invalid-catalog.csv"
        empty_catalog.write_text(
            csv_text(csv_import.CATALOG_HEADERS,
                     [dict(row, status="exploded") for row in catalog_rows]),
            encoding="utf-8")
        with self.assertRaisesRegex(
                csv_import.ImportError,
                "catalog: at least one valid product row is required"):
            csv_import.import_csv(empty_catalog, RELATIONSHIPS, self.store)
        self.assertFalse(self.store.exists())

    def test_destination_guards_refuse_destructive_targets(self):
        # None of these guards had a test: an import that followed a symlink,
        # overwrote its own input CSV, or accepted a non-HTTP source URL would
        # destroy or mislabel data while still reporting success.
        with self.assertRaisesRegex(csv_import.ImportError,
                                    "must not overwrite an input CSV"):
            csv_import.import_csv(CATALOG, RELATIONSHIPS, CATALOG)
        with self.assertRaisesRegex(csv_import.ImportError,
                                    "source URL must use http:// or https://"):
            csv_import.import_csv(
                CATALOG, RELATIONSHIPS, self.store, SOURCE_NAME,
                "ftp://example.invalid/catalog.csv")
        link = self.directory / "link.rl"
        link.symlink_to(self.store)
        with self.assertRaisesRegex(csv_import.ImportError,
                                    "must not be a symbolic link"):
            csv_import.import_csv(CATALOG, RELATIONSHIPS, link)
        self.assertFalse(self.store.exists())

    def test_malformed_csv_fails_with_a_row_error_without_a_store(self):
        malformed = self.directory / "malformed.csv"
        malformed.write_text(
            "sku,product_name,category,cost,price,stock,status,gtin\n"
            'SKU-1,"unterminated,Category,1,2,3,active,\n',
            encoding="utf-8")
        with self.assertRaisesRegex(csv_import.ImportError,
                                    r"catalog:2: invalid CSV"):
            csv_import.import_csv(malformed, RELATIONSHIPS, self.store)
        self.assertFalse(self.store.exists())

    def test_extra_csv_fields_report_a_row_error_without_a_store(self):
        malformed = self.directory / "extra-fields.csv"
        rows = CATALOG.read_text(encoding="utf-8").splitlines()
        rows[1] += ",unexpected"
        malformed.write_text("\n".join(rows) + "\n", encoding="utf-8")

        with self.assertRaisesRegex(
                csv_import.ImportError, r"catalog:2: row has extra CSV fields"):
            csv_import.import_csv(malformed, RELATIONSHIPS, self.store)
        self.assertFalse(self.store.exists())

    def test_two_alternatives_and_price_rule_report(self):
        self.import_sample()
        before_hash = digest(self.store)
        comparison = simulation.compare_changes(str(self.store), [
            {
                "name": "Supply a verified GTIN",
                "proposal": {
                    "version": 1, "sku": "SKU-30001",
                    "operation": {
                        "type": "set_product_field", "field": "gtin",
                        "value": "SYNTHETIC-GTIN-FOR-TEST",
                    },
                },
            },
            {
                "name": "Discontinue the product",
                "proposal": {
                    "version": 1, "sku": "SKU-30001",
                    "operation": {"type": "discontinue_product"},
                },
            },
        ])
        self.assertEqual(comparison["baseline"]["finding_count"], 2)
        self.assertEqual(
            {row["invariant_id"] for row in comparison["baseline"]["findings"]},
            {"required_field_missing", "price_below_rule"})
        self.assertEqual(
            comparison["alternatives"][0]["impact"][
                "no_longer_matched_after_change"][0]["invariant_id"],
            "required_field_missing")
        self.assertEqual(
            comparison["alternatives"][1]["impact"]["created_by_change"][0]
            ["invariant_id"], "discontinued_product_has_live_listing")
        self.assertTrue(all(
            alternative["rollback"]["completed"]
            and alternative["rollback"]["source_unchanged"]
            for alternative in comparison["alternatives"]))
        self.assertEqual(before_hash, digest(self.store))

        markdown = simulation.render_change_review(comparison, "markdown")
        self.assertIn("## Findings before any proposal", markdown)
        self.assertIn("Created by this change", markdown)
        self.assertIn("No longer matched after this change", markdown)
        self.assertIn(r"Entities: Product (sku=SKU\-30001)", markdown)
        self.assertIn(r"listing_id=LIST\-SKU\-30001", markdown)
        self.assertIn(
            "`deactivate_listing` (`deactivate-LIST-SKU-30001`)", markdown)
        self.assertIn("`SKU-30001`", markdown)
        self.assertIn("depends on:", markdown)
        self.assertIn("100.0%", markdown)
        self.assertIn("GTIN format", markdown)
        escaped = simulation._md("#heading\n<unsafe> & data")
        self.assertEqual(
            escaped, "\\#heading &lt;unsafe\\> &amp; data")
        payload = json.loads(simulation.render_change_review(comparison, "json"))
        self.assertEqual(len(payload["alternatives"]), 2)
        cli_report = self.directory / "cli-review.md"
        cli_result = subprocess.run(
            [str(ROOT / "bin" / "relate"), "compare-changes",
             "--database", str(self.store),
             "--proposals-file",
             str(ROOT / "examples" / "import" / "compare-remediations.json"),
             "--format", "markdown", "--output", str(cli_report)],
            text=True, capture_output=True, check=True)
        self.assertEqual(cli_result.stdout, "")
        self.assertIn("Findings before any proposal",
                      cli_report.read_text(encoding="utf-8"))
        json_report = self.directory / "cli-review.json"
        subprocess.run(
            [str(ROOT / "bin" / "relate"), "compare-changes",
             "--database", str(self.store),
             "--proposals-file",
             str(ROOT / "examples" / "import" / "compare-remediations.json"),
             "--format", "json", "--output", str(json_report)],
            text=True, capture_output=True, check=True)
        self.assertEqual(len(json.loads(
            json_report.read_text(encoding="utf-8"))["alternatives"]), 2)
        with self.assertRaises(simulation.SimulationError):
            simulation._check_report_destination(
                self.store, self.store, None)

        price_fix = simulation.simulate_change(str(self.store), {
            "version": 1, "sku": "SKU-30001",
            "operation": {
                "type": "set_product_field", "field": "price", "value": 120,
            },
        })
        self.assertEqual(
            {row["invariant_id"] for row in price_fix["diff"]["removed"]},
            {"price_below_rule"})
        self.assertEqual(before_hash, digest(self.store))

        report_path = self.directory / "review.md"
        simulation._write_report(report_path, markdown, overwrite=False)
        with self.assertRaises(simulation.SimulationError):
            simulation._write_report(report_path, "must not overwrite", False)
        simulation._write_report(report_path, "replacement", overwrite=True)
        self.assertEqual(report_path.read_text(encoding="utf-8"), "replacement")

    def test_destination_protection_and_explicit_replacement(self):
        demo_store = ROOT / "store" / "catalog.rl"
        demo_hash = digest(demo_store)
        with self.assertRaisesRegex(csv_import.ImportError, "store/catalog.rl"):
            csv_import.import_csv(CATALOG, RELATIONSHIPS, demo_store)
        self.assertEqual(demo_hash, digest(demo_store))

        self.store.write_text("not a Cascade import", encoding="utf-8")
        original = self.store.read_bytes()
        with self.assertRaisesRegex(csv_import.ImportError, "refusing to replace"):
            self.import_sample()
        self.assertEqual(self.store.read_bytes(), original)
        self.store.unlink()

        first = self.import_sample()
        changed = self.directory / "changed-catalog.csv"
        text = CATALOG.read_text(encoding="utf-8").replace(
            "SKU-30001,Pebble Speaker,Furniture,86.04,100.00",
            "SKU-30001,Pebble Speaker,Furniture,86.04,101.00")
        changed.write_text(text, encoding="utf-8")
        before = digest(self.store)
        with self.assertRaisesRegex(csv_import.ImportError, "--replace"):
            csv_import.import_csv(changed, RELATIONSHIPS, self.store)
        self.assertEqual(before, digest(self.store))
        received_at = datetime.fromisoformat(
            first["source"]["received_at"].replace("Z", "+00:00"))
        with mock.patch.object(csv_import, "datetime") as clock:
            clock.now.return_value = received_at
            result = csv_import.import_csv(
                changed, RELATIONSHIPS, self.store, replace=True)
        self.assertFalse(result["idempotent_repeat"])
        self.assertNotEqual(
            result["source"]["catalog_sha256"],
            hashlib.sha256(CATALOG.read_bytes()).hexdigest())


if __name__ == "__main__":
    unittest.main(verbosity=2)
