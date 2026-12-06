"""Validated, atomic CSV imports into a store separate from the demo catalog."""
import argparse
import csv
import hashlib
import json
import math
import os
import sys
import tempfile
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from io import StringIO
from pathlib import Path

from .schema import SCHEMA_STATEMENTS

ROOT = Path(__file__).resolve().parents[2]
DEMO_STORE = ROOT / "store" / "catalog.rl"

CATALOG_HEADERS = (
    "sku", "product_name", "category", "cost", "price", "stock", "status",
    "gtin",
)
RELATIONSHIP_HEADERS = (
    "record_type", "product_sku", "listing_id", "listing_status", "channel",
    "feed_name", "category", "field", "required", "rule_id", "rule_type",
    "rule_value",
)
PRODUCT_STATUSES = {"active", "pending", "discontinued"}
LISTING_STATUSES = {"live", "pending", "rejected", "inactive"}


class ImportError(ValueError):
    """An input or destination cannot be imported without ambiguity."""


def _read_csv(path, expected_headers, label):
    try:
        raw = Path(path).read_bytes()
        text = raw.decode("utf-8-sig")
    except (OSError, UnicodeDecodeError) as error:
        raise ImportError("%s: %s" % (label, error)) from error
    digest = hashlib.sha256(raw).hexdigest()
    reader = csv.DictReader(StringIO(text, newline=""), strict=True)
    try:
        headers = reader.fieldnames
    except csv.Error as error:
        raise ImportError("%s: invalid CSV header: %s" % (label, error)) from error
    if not headers:
        raise ImportError("%s: CSV header is missing" % label)
    headers = [header.strip() for header in headers]
    if len(headers) != len(set(headers)):
        raise ImportError("%s: duplicate column names" % label)
    missing = sorted(set(expected_headers) - set(headers))
    unknown = sorted(set(headers) - set(expected_headers))
    if missing or unknown:
        details = []
        if missing:
            details.append("missing columns: " + ", ".join(missing))
        if unknown:
            details.append("unrecognized columns: " + ", ".join(unknown))
        raise ImportError("%s: %s" % (label, "; ".join(details)))
    reader.fieldnames = headers
    records, errors = [], []
    try:
        for line, row in enumerate(reader, start=2):
            if row is None:
                continue
            if None in row:
                errors.append("%s:%d: row has extra CSV fields" % (label, line))
                continue
            if all(not (value or "").strip() for value in row.values()):
                continue
            records.append((line, {
                key: (value or "").strip() for key, value in row.items()
            }))
    except csv.Error as error:
        errors.append("%s:%d: invalid CSV: %s" %
                      (label, max(reader.line_num, 2), error))
    return records, digest, errors


def _number(value, label, line, errors, minimum=0):
    try:
        number = Decimal(value)
        if not number.is_finite() or number < minimum:
            raise InvalidOperation
        result = float(number)
        if not math.isfinite(result):
            raise InvalidOperation
        return result
    except (InvalidOperation, ValueError):
        errors.append("%s:%d: %s must be a finite number >= %s" %
                      (label, line, value or "(blank)", minimum))
        return None


def _required(row, fields, label, line, errors):
    missing = [field for field in fields if not row[field]]
    if missing:
        errors.append("%s:%d: required fields are blank: %s" %
                      (label, line, ", ".join(missing)))
        return False
    return True


def _validate(catalog_path, relationships_path):
    catalog_rows, catalog_hash, errors = _read_csv(
        catalog_path, CATALOG_HEADERS, "catalog")
    relationship_rows, relationships_hash, relationship_errors = _read_csv(
        relationships_path, RELATIONSHIP_HEADERS, "relationships")
    errors.extend(relationship_errors)
    if errors:
        raise ImportError("\n".join(errors))

    products, skus, categories = [], set(), set()
    for line, row in catalog_rows:
        label = "catalog"
        if not _required(row, ("sku", "product_name", "category", "cost",
                               "price", "stock", "status"), label, line,
                         errors):
            continue
        sku = row["sku"]
        if sku in skus:
            errors.append("%s:%d: duplicate SKU %r" % (label, line, sku))
            continue
        skus.add(sku)
        if row["status"] not in PRODUCT_STATUSES:
            errors.append("%s:%d: unrecognized status %r" %
                          (label, line, row["status"]))
            continue
        cost = _number(row["cost"], label, line, errors)
        price = _number(row["price"], label, line, errors)
        try:
            stock = int(row["stock"])
            if stock < 0 or str(stock) != row["stock"]:
                raise ValueError
        except ValueError:
            errors.append("%s:%d: stock must be a non-negative integer" %
                          (label, line))
            stock = None
        if cost is None or price is None or stock is None:
            continue
        product = {
            "sku": sku, "name": row["product_name"],
            "category": row["category"], "cost": cost, "price": price,
            "stock": stock, "status": row["status"],
            "gtin": row["gtin"] or None,
        }
        products.append(product)
        categories.add(product["category"])
    if not products:
        errors.append("catalog: at least one valid product row is required")

    listings, mappings, rules = [], [], []
    listing_ids, mapping_ids, rule_ids = set(), set(), set()
    feed_channels = {}
    for line, row in relationship_rows:
        label = "relationships"
        kind = row["record_type"]
        if kind == "listing":
            fields = ("product_sku", "listing_id", "listing_status", "channel")
            if not _required(row, fields, label, line, errors):
                continue
            if row["product_sku"] not in skus:
                errors.append("%s:%d: unknown product SKU %r" %
                              (label, line, row["product_sku"]))
            if row["listing_id"] in listing_ids:
                errors.append("%s:%d: duplicate listing_id %r" %
                              (label, line, row["listing_id"]))
            listing_ids.add(row["listing_id"])
            if row["listing_status"] not in LISTING_STATUSES:
                errors.append("%s:%d: unrecognized listing_status %r" %
                              (label, line, row["listing_status"]))
            listings.append(dict(row))
        elif kind == "mapping":
            fields = ("channel", "feed_name", "category", "field", "required")
            if not _required(row, fields, label, line, errors):
                continue
            if row["category"] not in categories:
                errors.append("%s:%d: unknown category %r" %
                              (label, line, row["category"]))
            if row["field"] != "gtin":
                errors.append("%s:%d: only the modeled 'gtin' mapping is supported" %
                              (label, line))
            if row["required"].lower() not in {"true", "false"}:
                errors.append("%s:%d: required must be true or false" %
                              (label, line))
            prior_channel = feed_channels.setdefault(
                row["feed_name"], row["channel"])
            if prior_channel != row["channel"]:
                errors.append("%s:%d: feed %r points to more than one channel" %
                              (label, line, row["feed_name"]))
            identity = (row["feed_name"], row["category"], row["field"])
            if identity in mapping_ids:
                errors.append("%s:%d: duplicate feed/category/field mapping" %
                              (label, line))
            mapping_ids.add(identity)
            mappings.append(dict(row))
        elif kind == "rule":
            fields = ("category", "rule_id", "rule_type", "rule_value")
            if not _required(row, fields, label, line, errors):
                continue
            if row["category"] not in categories:
                errors.append("%s:%d: unknown category %r" %
                              (label, line, row["category"]))
            if row["rule_id"] in rule_ids:
                errors.append("%s:%d: duplicate rule_id %r" %
                              (label, line, row["rule_id"]))
            rule_ids.add(row["rule_id"])
            if row["rule_type"] != "price_floor_multiplier":
                errors.append("%s:%d: unrecognized rule_type %r" %
                              (label, line, row["rule_type"]))
                continue
            multiplier = _number(
                row["rule_value"], label, line, errors, minimum=0.000001)
            if multiplier is not None:
                rules.append({
                    "category": row["category"], "rule_id": row["rule_id"],
                    "multiplier": multiplier,
                })
        else:
            errors.append("%s:%d: unrecognized record_type %r" %
                          (label, line, kind or "(blank)"))

    if errors:
        raise ImportError("\n".join(errors))
    return {
        "products": products, "listings": listings,
        "mappings": mappings, "rules": rules, "categories": categories,
        "catalog_sha256": catalog_hash,
        "relationships_sha256": relationships_hash,
    }


def _completeness(data):
    products = data["products"]
    active = [p for p in products if p["status"] in {"active", "pending"}]
    listing_skus = {row["product_sku"] for row in data["listings"]}
    mapped_categories = {row["category"] for row in data["mappings"]}
    ruled_categories = {row["category"] for row in data["rules"]}
    complete = [
        p for p in active
        if p["sku"] in listing_skus
        and p["category"] in mapped_categories
        and p["category"] in ruled_categories
    ]
    return {
        "definition": (
            "Share of active/pending products with a category, at least one "
            "channel listing, a feed mapping and a price rule for that category."
        ),
        "active_products": len(active),
        "products_with_category": len(products),
        "active_products_with_channel_listing": sum(
            p["sku"] in listing_skus for p in active),
        "categories_with_feed_mapping": len(
            data["categories"] & mapped_categories),
        "categories_with_price_rule": len(
            data["categories"] & ruled_categories),
        "categories_total": len(data["categories"]),
        "complete_active_products": len(complete),
        "complete_context_percent": (
            round(100 * len(complete) / len(active), 1) if active else None
        ),
        "note": (
            "Structural coverage only; it is not proof of a complete business "
            "graph, valid marketplace policy or feed readiness."
        ),
    }


def _digest(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _existing_import(path):
    import relate

    try:
        conn = relate.connect(str(path), read_only=True)
    except Exception as error:
        raise ImportError(
            "refusing to replace an existing store not created by Cascade CSV import"
        ) from error
    try:
        try:
            rows = conn.execute(
                "MATCH (b:ImportBatch {tool: 'cascade_csv_import'}) "
                "RETURN b.catalog_sha256 AS catalog_sha256, "
                "b.relationships_sha256 AS relationships_sha256, "
                "b.received_at AS received_at, b.source_name AS source_name, "
                "b.source_url AS source_url"
            ).fetchall()
        except Exception as error:
            raise ImportError(
                "refusing to replace an existing store not created by "
                "Cascade CSV import") from error
    finally:
        conn.close()
    if len(rows) != 1:
        raise ImportError(
            "refusing to replace an existing store not created by Cascade CSV import")
    return rows[0]


def _write_store(path, data, metadata):
    try:
        import relate
    except ImportError as error:
        raise ImportError("embedded Relate client is missing; run make venv") \
            from error
    conn = relate.connect(str(path))
    conn.autocommit = False
    try:
        for statement in SCHEMA_STATEMENTS:
            conn.execute(statement)
        for category in sorted(data["categories"]):
            conn.execute(
                "MERGE (:Category {name: $name})", {"name": category})
        for product in data["products"]:
            conn.execute(
                "CREATE (p:Product {sku: $sku, name: $name, cost: $cost, "
                "price: $price, stock: $stock, status: $status, gtin: $gtin}) "
                "WITH p MATCH (c:Category {name: $category}) "
                "CREATE (p)-[:IN_CATEGORY]->(c)",
                product,
            )
        for row in data["listings"]:
            conn.execute(
                "MATCH (p:Product {sku: $sku}) "
                "MERGE (m:Marketplace {name: $channel}) "
                "CREATE (l:Listing {id: $listing_id, platform: $channel, "
                "status: $status}) "
                "CREATE (l)-[:OFFERS]->(p), (l)-[:PUBLISHED_ON]->(m)",
                {"sku": row["product_sku"], "channel": row["channel"],
                 "listing_id": row["listing_id"],
                 "status": row["listing_status"]},
            )
        for row in data["mappings"]:
            conn.execute(
                "MERGE (mkt:Marketplace {name: $channel}) "
                "MERGE (f:Feed {name: $feed_name}) "
                "SET f.platform = $channel "
                "MERGE (f)-[:PUBLISHES_TO]->(mkt) "
                "MATCH (c:Category {name: $category}) "
                "CREATE (f)-[:HAS_MAPPING]->"
                "(m:Mapping {id: $mapping_id, source_field: $field, "
                "target_field: $field, required: $required})"
                "-[:APPLIES_TO]->(c)",
                {"channel": row["channel"], "feed_name": row["feed_name"],
                 "category": row["category"], "field": row["field"],
                 "required": row["required"].lower() == "true",
                 "mapping_id": hashlib.sha256(
                     ("\x1f".join((row["feed_name"], row["category"],
                                  row["field"]))).encode("utf-8")
                 ).hexdigest()},
            )
        for rule in data["rules"]:
            conn.execute(
                "MATCH (c:Category {name: $category}) "
                "CREATE (r:Rule {id: $rule_id, name: $rule_id, type: 'price', "
                "expression: 'cost * minimum_multiplier', "
                "minimum_multiplier: $multiplier})-[:APPLIES_TO]->(c)",
                rule,
            )
        conn.execute(
            "CREATE (:ImportBatch {tool: 'cascade_csv_import', "
            "source_name: $source_name, source_url: $source_url, "
            "received_at: $received_at, catalog_sha256: $catalog_sha256, "
            "relationships_sha256: $relationships_sha256, "
            "context_completeness_json: $context_completeness_json})",
            metadata,
        )
        conn.execute(
            "MATCH (b:ImportBatch {tool: 'cascade_csv_import'}) "
            "MATCH (p:Product) CREATE (b)-[:IMPORTED]->(p)"
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def import_csv(catalog, relationships, database, source_name=None,
               source_url=None, replace=False):
    data = _validate(catalog, relationships)
    raw_target = Path(database).expanduser()
    if raw_target.is_symlink():
        raise ImportError("destination must not be a symbolic link")
    target = raw_target.resolve()
    if target == DEMO_STORE.resolve():
        raise ImportError(
            "refusing to import over store/catalog.rl; choose store/imported/*.rl")
    if target in {Path(catalog).expanduser().resolve(),
                  Path(relationships).expanduser().resolve()}:
        raise ImportError("destination must not overwrite an input CSV")
    if source_url and not source_url.startswith(("https://", "http://")):
        raise ImportError("source URL must use http:// or https://")

    old_hash = None
    previous = None
    same_source = False
    if target.exists():
        old_hash = _digest(target)
        previous = _existing_import(target)
        same_source = (
            previous["catalog_sha256"] == data["catalog_sha256"]
            and previous["relationships_sha256"] ==
            data["relationships_sha256"]
        )
        if not same_source and not replace:
            raise ImportError(
                "input CSVs differ from this imported store; pass --replace "
                "after reviewing the change")

    received_at = (
        previous["received_at"] if same_source else
        datetime.now(timezone.utc).replace(microsecond=0).isoformat()
        .replace("+00:00", "Z")
    )
    metadata = {
        "source_name": source_name or Path(catalog).name,
        "source_url": source_url or None,
        "received_at": received_at,
        "catalog_sha256": data["catalog_sha256"],
        "relationships_sha256": data["relationships_sha256"],
        "context_completeness_json": json.dumps(
            _completeness(data), ensure_ascii=False, sort_keys=True),
    }

    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        with tempfile.TemporaryDirectory(
                prefix=".cascade-import-", dir=target.parent) as directory:
            staging = Path(directory) / target.name
            _write_store(staging, data, metadata)
            if target.exists():
                if _digest(target) != old_hash:
                    raise ImportError(
                        "destination changed during import; refusing to replace it")
            elif old_hash is not None:
                raise ImportError(
                    "destination disappeared during import; refusing to replace it")
            os.replace(staging, target)
    except ImportError:
        raise
    except Exception as error:
        raise ImportError("CSV import failed: %s" % error) from error

    result = {
        "database": str(target),
        "product_count": len(data["products"]),
        "listing_count": len(data["listings"]),
        "mapping_count": len(data["mappings"]),
        "price_rule_count": len(data["rules"]),
        "source": {
            key: value for key, value in metadata.items()
            if key != "context_completeness_json"
        },
        "context_completeness": _completeness(data),
        "idempotent_repeat": same_source,
        "demo_store_unchanged": True,
    }
    return result


def run_import_cli(argv):
    parser = argparse.ArgumentParser(
        prog="relate import-csv",
        description="Validate two CSV files and atomically build a separate store.")
    parser.add_argument("--catalog", required=True)
    parser.add_argument("--relationships", required=True)
    parser.add_argument("--database", default="store/imported/catalog.rl")
    parser.add_argument("--source-name")
    parser.add_argument("--source-url")
    parser.add_argument("--replace", action="store_true",
                        help="replace an existing Cascade-imported store")
    args = parser.parse_args(argv)
    try:
        result = import_csv(
            args.catalog, args.relationships, args.database,
            args.source_name, args.source_url, args.replace)
    except ImportError as error:
        print(json.dumps({"error": {"message": str(error)}},
                         ensure_ascii=False))
        raise SystemExit(2)
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
