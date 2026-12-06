# Scenario matrix and independent benchmark

**What this is for.** The queries in `queries/` were written by the same hand
that planted the demo defects they find, so their green results prove the
mechanism, not the value. This matrix records broader e-commerce situations,
including what the current model does not answer. A separate
[20-scenario benchmark](../benchmark/README.md) uses hand-authored CSV data,
pre-recorded expected findings, negative controls, SQLite SQL, and a table
lookup baseline to check the currently modeled change-review rules.

**What independence means here.** The benchmark fixture is a separate,
hand-authored synthetic catalog and relationships file; it is not generated
from the seed-42 demo or from the tested queries. Its expected answers are
recorded before benchmark execution. This removes one source of circularity,
but does not make the fixture real operational data or independently authored
by an e-commerce practitioner. Those checks remain pending; see the benchmark
review notes and `limitations.md`.

## The matrix

| # | Scenario (feed taxonomy) | What Cascade answers | Evidence | Status |
| --- | --- | --- | --- | --- |
| 1 | Product discontinued while its listings stay live | Which live listings the model classifies as offline (`CONFIRMED` within the model), and whether the linked page is unpublished, retained, or needs policy review; the attached feed mapping remains `CONTEXT`, not a modeled violation. Query `01` shows the surrounding four-hop context | report summary + status-bearing typed evidence; attached feed context; query `01` neighbourhood | answered from the stored page policy; external HTTP state is not modeled |
| 2 | Rejected listing also lacks a required identifier in its modeled feed route | Whether it matches that marketplace-routed contract; which field is absent; which backfill would clear the most modeled required-field contract violations | queries `02`, `05`, `07`; report §4, §7 | synthetic contract match only; GTIN eligibility conditions are not modeled; the actual rejection reason requires marketplace diagnostics; remediation does not simulate a backfill or claim that it prevents rejections |
| 3 | Product invisible — no page links to it | Orphan pages and invisible stock instead of silent safety | query `03` | answered |
| 4 | Two categories merge | Every rule, campaign, mapping, segment and page to re-point | query `04`; report §6 | partial — impact inventory, not a state simulation |
| 5 | Promo still advertised after its expiry date | Active vs expired against a fixed reference date | query `06`; report §5 | answered |
| 6 | A new required field is added to a feed contract | The same predicate follows whichever field the contract demands | queries `02`/`05`/`07` (`p[m.target_field]`) | answered (mechanism; the store plants one instance) |
| 7 | Feed price ≠ landing-page price | — | — | not modeled: no price semantics, no page scrape |
| 8 | Wrong or invalid currency | — | — | not modeled |
| 9 | Image missing, too small or unreachable | — | — | not modeled: no image nodes |
| 10 | GTIN present but malformed (checksum/format) | — | — | not modeled: presence, not validity |
| 11 | Landing page returns 404 | — | — | not modeled: an orphan page is not a dead page |
| 12 | Out-of-stock shown as in stock (stale availability) | — | — | not modeled: no history — "No time travel" |
| 13 | Duplicate identifiers across products | — | — | not modeled |
| 14 | Restricted or policy-violating product | — | — | not modeled: policy is platform-side |

## The line this draws

- **Answered (structural/model class):** what is connected, what missing-field
  contracts match in the synthetic status-based risk set, what must be
  re-pointed, what is invisible — findings grounded in stored relationships
  and explicit rules.
- **Next-sync scope:** queries `05` and `07` retain `active`/`pending` products
  and exclude `discontinued` products because the generator fully delists
  them. This is a synthetic status-based scope, not a modeled feed schedule or
  per-product eligibility signal.
- **Not a rejection diagnosis:** a rejected status plus a missing required field
  is a model match, not proof that the field caused the marketplace rejection.
  The actual reason requires the marketplace's own diagnostics, which this
  synthetic graph does not store.
- **Synthetic required-field rules:** `Mapping.required` is a fixture value,
  not live marketplace policy. The model has no conditional, product-level
  GTIN eligibility or exemption rules.
- **Not modeled (content class):** prices, currency, images, format validity,
  HTTP state, history, policy — failures that live in values and time. They
  belong to the feed platform; a graph that guessed them would be inventing
  evidence.

**Practitioner scenarios welcome.** Real incidents from someone who did not
write these queries are the next best input: describe the case (no client
names, no personal data) and it gets a row here — answered or honestly not.
