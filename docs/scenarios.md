# Independent scenario matrix

**What this is for.** The queries in `queries/` were written by the same hand
that planted the defects they find, so their green results prove the mechanism,
not the value. This file tests the tool from the other side: the scenarios
below are domain-standard feed failures — the kind listed in public
merchant-feed specifications and ordinary e-commerce ops incident reports —
not restatements of this repository's queries. Each row records what Cascade
answers, where the evidence lives, and what it does not answer.

**What independence means here.** Scenario-level only: the runs still execute
against the synthetic store (seed 42). Data-level independence — a real public
feed through an importer — is named in `limitations.md` under "What would come
next", together with scenarios authored by someone who did not write these
queries.

## The matrix

| # | Scenario (feed taxonomy) | What Cascade answers | Evidence | Status |
| --- | --- | --- | --- | --- |
| 1 | Product discontinued while its listings stay live | Which live listings the model classifies as offline (`CONFIRMED` within the model), and whether the linked page is unpublished, retained, or needs policy review; the attached feed mapping remains `CONTEXT`, not a modeled violation. Query `01` shows the surrounding four-hop context | report summary + status-bearing typed evidence; attached feed context; query `01` neighbourhood | answered from the stored page policy; external HTTP state is not modeled |
| 2 | Required identifier missing → the feed rejects the listing | Why it was rejected (listing → exact missing field), what fails at the next sync, which single fix clears the most risk | queries `02`, `05`, `07`; report §4, §7 | answered (field presence only) |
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

- **Answered (structural class):** what is connected, what breaks at the next
  sync, what must be re-pointed, what is invisible — failures that live in
  relationships.
- **Not modeled (content class):** prices, currency, images, format validity,
  HTTP state, history, policy — failures that live in values and time. They
  belong to the feed platform; a graph that guessed them would be inventing
  evidence.

**Practitioner scenarios welcome.** Real incidents from someone who did not
write these queries are the next best input: describe the case (no client
names, no personal data) and it gets a row here — answered or honestly not.
