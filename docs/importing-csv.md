# CSV import and change review

**Vision:** Cascade helps an e-commerce catalog manager review modeled
consequences of a catalog change against its linked products, channels and
rules before applying anything to a source system.

## Persona and operating procedure

The primary persona is one **e-commerce catalog manager** who owns product
attributes and marketplace listings.

A representative procedure is the manager's pre-release review of a planned
price or product-attribute update:

1. Export the product catalog and the related listing, feed-field and category
   price-rule context from the systems that own those records.
2. Import both CSVs into a separate Cascade store. Fix any reported duplicate
   identifiers, missing references or unknown record types before reviewing
   results.
3. Check the context-coverage score, then simulate the proposed change or
   compare two named proposals. Read the baseline findings, findings introduced
   by each proposal, findings no longer matched, and the ordered review steps.
4. Attach the Markdown or JSON report to the change ticket. After a human
   approves a real change, update the source system and check its next feed
   result separately.

Cascade does not connect to those systems or apply the proposed change. The
procedure is a concrete intended use, not a claim about a live customer
workflow.

## CSV files and required fields

Use UTF-8 CSV with one header row. Column names are case-sensitive. Column order
may vary, but missing and unrecognized columns are errors. Blank lines are
ignored; nonblank rows are validated and reported.

### `catalog.csv`

Start from [`examples/import/catalog.template.csv`](../examples/import/catalog.template.csv).

| Column | Required value | Meaning |
| --- | --- | --- |
| `sku` | Yes; unique | Product identifier and relationship reference |
| `product_name` | Yes | Product name |
| `category` | Yes | Exact category identity used by relationship rows |
| `cost` | Yes; finite number ≥ 0 | Product cost, in the same unit/currency as `price` |
| `price` | Yes; finite number ≥ 0 | Product price |
| `stock` | Yes; integer ≥ 0 | On-hand quantity |
| `status` | Yes: `active`, `pending`, or `discontinued` | Product lifecycle scope |
| `gtin` | Column required; value may be blank | The importer does not invent or validate identifiers |

### `relationships.csv`

Start from [`examples/import/relationships.template.csv`](../examples/import/relationships.template.csv).
Each row has a `record_type`; fields for other row types stay blank.

| `record_type` | Required fields | What it links or creates |
| --- | --- | --- |
| `listing` | `product_sku`, `listing_id`, `listing_status`, `channel` | Product listing on a marketplace/channel. Status: `live`, `pending`, `rejected`, or `inactive`. |
| `mapping` | `channel`, `feed_name`, `category`, `field`, `required` | Feed-to-marketplace assignment and category mapping. The supported field is `gtin`; `required` is `true` or `false`. |
| `rule` | `category`, `rule_id`, `rule_type`, `rule_value` | A category price floor. The supported type is `price_floor_multiplier`; `rule_value` is a positive multiplier, e.g. `1.35`. |

`product_sku` must identify a catalog SKU. Mapping and rule categories must
match catalog categories exactly. Listing IDs, rule IDs, and each
feed/category/field mapping must be unique. A feed name must point to one
channel. Unknown record types, duplicate keys, invalid values, and broken
references stop the import with row numbers; they are never silently skipped.

This first importer intentionally supports only this small schema: catalog
products, channel listings, required-GTIN mappings, and multiplier-based price
rules. It does not infer missing links, validate marketplace policy, convert
currency, or import campaigns, variants, orders, or arbitrary Cypher.

## Import without replacing the demo store

The importer writes to `store/imported/catalog.rl` by default. That directory is
ignored by Git to reduce the chance of accidentally committing an imported
customer catalog. Keep appropriate local backups and file permissions; this is
a local, single-process tool, not an encrypted or multi-tenant data service.

```bash
./bin/relate import-csv \
  --catalog path/to/catalog.csv \
  --relationships path/to/relationships.csv \
  --database store/imported/catalog.rl \
  --source-name "Weekly catalog export" \
  --source-url "https://example.invalid/export"
```

`--source-url` is optional; if supplied, it must use HTTP or HTTPS. The
imported store records the source name and URL, UTC receipt date, SHA-256 of
both CSV inputs, and a link from the import batch to every imported product.
The source files are read locally and are not uploaded. Do not include
credentials, access tokens, signed URLs or private identifiers in
`--source-url`: Cascade stores the value verbatim in the graph and exported
review.

Repeating the same two files rebuilds the same graph without duplicate
products, relationships or batches, and preserves the original receipt date.
The importer refuses to overwrite the committed demo store or an unrelated
existing file. If a prior Cascade-imported store exists but either CSV changed,
review the difference and pass `--replace` explicitly.

The included licensed sample can be built with:

```bash
make import-sample
```

It produces `store/imported/sample.rl`; `store/catalog.rl` remains untouched.
The upstream license and the deliberate sample-data transformations are
recorded in [`examples/import/SOURCE.md`](../examples/import/SOURCE.md).

## Context-coverage assessment

The import result reports a structural percentage, not a readiness verdict.
Its numerator is the number of `active` or `pending` products that have a
category, at least one channel listing, a feed mapping for their category, and
a price rule for that category. Its denominator is all `active` or `pending`
products. The result also includes component counts. With no active or pending
products, the percentage is `null`.

This score measures only the supplied graph shape. A high score does not prove
that exports are current, the graph contains every real dependency, a GTIN is
valid, a marketplace accepts a listing, or a feed is ready to publish.

## Simulate, compare, and export a review

The imported store can be used as the input to the existing simulation command.
For example, the sample contains a missing-GTIN finding and a deliberately
lowered-price finding for `SKU-30001`:

```bash
./bin/relate simulate-change \
  --database store/imported/sample.rl \
  --proposal '{"version":1,"sku":"SKU-30001","operation":{"type":"set_product_field","field":"price","value":120}}' \
  --format markdown \
  --output reports/price-review.md
```

To compare exactly two named proposals against the same baseline:

```bash
./bin/relate compare-changes \
  --database store/imported/sample.rl \
  --proposals-file examples/import/compare-remediations.json \
  --format markdown \
  --output reports/remediation-review.md
```

Use `--format json` for a machine-readable report. `--output` creates a new
file; replacing an existing report requires `--overwrite`. Reports identify
baseline findings, findings newly matched by the change, findings no longer
matched, unchanged findings, the ordered review plan, rollback status,
import provenance and context coverage.

“No longer matched” describes the model result only. Discontinuing a product
can remove it from active-product checks without correcting its missing data;
the example comparison exposes the resulting live-listing finding. The sample
GTIN proposal contains an explicitly synthetic placeholder, not a usable GTIN.
Never apply an example value to a real catalog.
