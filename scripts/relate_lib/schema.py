"""Integrity rules for graph keys used by Cascade's queries and importer."""

SCHEMA_STATEMENTS = (
    "CREATE CONSTRAINT product_sku_unique "
    "FOR (p:Product) REQUIRE p.sku IS UNIQUE",
    "CREATE CONSTRAINT product_sku_present "
    "FOR (p:Product) REQUIRE p.sku IS NOT NULL",
    "CREATE CONSTRAINT listing_id_unique "
    "FOR (l:Listing) REQUIRE l.id IS UNIQUE",
    "CREATE CONSTRAINT listing_id_present "
    "FOR (l:Listing) REQUIRE l.id IS NOT NULL",
    "CREATE CONSTRAINT category_name_unique "
    "FOR (c:Category) REQUIRE c.name IS UNIQUE",
    "CREATE CONSTRAINT category_name_present "
    "FOR (c:Category) REQUIRE c.name IS NOT NULL",
)
