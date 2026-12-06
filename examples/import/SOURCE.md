# Import example data

`upstream-products-100.csv` is the CC0 product sample published at
<https://csvtodashboard.com/sample-products-csv> and downloaded from
<https://csvtodashboard.com/datasets/products-100.csv> on 2026-12-05.
The publisher labels the sample dataset “CC0 / public domain”. Downloaded
source SHA-256:

```text
d6acc64a86e684210e23e29ca727a018aef610935c443b60697ddac04e76227c
```

`catalog.csv` is a derived Cascade-format copy: it keeps the SKU, product name,
category, cost, price, stock, and discontinued status, omits the source rating,
maps `discontinued=true` to `status=discontinued` and other rows to
`status=active`, and leaves GTIN blank because the source contains none. The
price for `SKU-30001` is deliberately changed from `157.14` to `100.00` to
exercise a synthetic `cost × 1.35` price-floor finding; this is not an upstream
value or a business recommendation.

`relationships.csv` is synthetic test context, not part of the licensed source:
it associates active products with a sample marketplace, makes GTIN a required
sample-feed field for each source category, and attaches a `cost × 1.35`
synthetic price rule. These rules do not describe any live marketplace or
seller policy. The placeholder GTIN in `compare-remediations.json` is also
synthetic and must never be used as a real product identifier.
