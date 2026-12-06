# Devpost "About the project" — готовий текст для чернетки #1314206

**Призначення:** локальна пропозиція замін для поля `* About the project` (сторінка 2 форми, markdown); не внесена на Devpost. Ця версія враховує завершені CSV-імпорт, comparison і Markdown/JSON review. Перед ручним редагуванням повторно звір публічну Story та gallery; оновлюй лише підтверджено застарілі частини.

- Редагування: `https://devpost.com/submit-to/32024-relate-by-neo4j-hackathon/manage/submissions/1314206-cascade/project-overview`
- У агента **немає сесії Devpost** (перевірено: redirect на `secure.devpost.com/users/login`),
  тому вставка — **твоя рука**, за кроком 47/50.
- Дублює **нічого зайвого**: шаблон конкурсу (див. нижче) + обов'язкові заяви §4.

## Шаблон, звірений дослівно зі сторінки конкурсу (23.11.2026)

```
# Project name
One-line pitch.
## Use case
What problem it solves and which relationships matter.
## How it uses Relate
- Mode: in memory | directory | single file
- Why this mode:
- What the graph models:
## Setup and run
Prerequisites, install steps, and the commands to reach a first result.
## Where the data lives
Path to the persistent store in this repo.
```

Чекліст подачі (та сама сторінка): **«Project description: the use case, and what connects to what»** — тому «what connects to what» винесено в окрему секцію, а не сховано в текст.

**Обов'язкові заяви (§4 Submission Requirements):** *«A statement of which Product capabilities, third-party tools, and AI tools the project uses»* — остання секція тексту нижче. §3 дослівно: *«meaningful use of Relate, for example through the CLI, embedded use, WebAssembly, MCP, Bolt or HTTP, hybrid retrieval, or a connection to Neo4j or Aura»* — перелік «for example», тобто **не вичерпний**; ми вживаємо лише ті поверхні, якими справді користуємось, а Bolt/HTTP/Rust подаємо **позитивно** (що вмикається, коли каталог виросте), а не як перелік того, «чого не зробили». Гібридний retrieval / вектор **не згадуємо** (поза обсягом; це не пропуск, якщо мовчати).

---

## ПОЧАТОК ТЕКСТУ ДЛЯ ВСТАВЛЕННЯ

# Cascade

**Review an e-commerce catalog change before release with graph context and model-scoped findings.**

## Use case

### Problem

E-commerce changes can involve product feeds, marketplace listings, price rules, campaigns, landing pages and CRM segments. A catalog manager needs to review a proposal against those stored links before release; the relevant context is often scattered across spreadsheets and tribal knowledge.

### Change

**Primary user:** an **e-commerce catalog manager** responsible for product attributes and marketplace listings.

Before releasing a planned product-field or price change, the manager exports the catalog plus its listing, feed-mapping and category price-rule context. They can import those two CSV files into a separate Cascade store, correct validation errors, check structural context coverage, compare two proposals for the same SKU, and attach a Markdown or JSON review to the change ticket. If a change is approved, they apply it in the system that owns the data and check the next feed result there. Cascade does not connect to or write to those source systems.

Cascade retains seven numbered query files. The main demo uses deterministic four-hop BFS for connected context and six Cypher views for modeled marketplace-route contract matches, missing links, category-merge inventory, a synthetic next-sync risk set, promo dates and modeled required-field matches. The legacy direct-Cypher path query remains available for small stores, but is not used by the main demo, report or viewer. The remediation query changes no data and does not predict or prevent marketplace rejections. `make report` separately computes typed modeled direct impacts. CSV import, two-option comparison and file export are CLI-only; `viewer.html`, `make report` and the optional loopback-only simulation UI provide other ways to inspect the demo. No Cypher is required to follow the review.

**Change review:** a version-1 proposal can discontinue a product or set its `gtin`, `price` or `cost`. Each simulation evaluates the proposal on a temporary store copy, compares stable finding IDs before and after, and rolls back; the committed source store is never written. The CLI can compare exactly two named proposals for the same SKU against the same baseline and export Markdown or JSON. Reports separate pre-existing findings, findings created by a proposal, findings no longer matched, and findings still matched; they include entity identifiers and an ordered review plan. “No longer matched” is a model result, not proof that underlying source data was corrected. Single-proposal simulation is also available through CLI and MCP; the optional local UI searches the demo store and offers discontinuation, GTIN, price and cost proposals.

The committed 600-product demo is synthetic and plants missing-`gtin` cases. A separate import example starts with a publisher-labeled CC0 sample of 100 products; its channel relationships and `cost × 1.35` price-floor rule are synthetic, and one sample price is deliberately lowered to create a second modeled defect category. In that example, supplying a GTIN removes only the missing-field finding; discontinuing the item makes active-product findings no longer match but creates a live-listing finding. Raising its price above the modeled floor removes the price-floor finding. These are counterfactual checks, not feed execution, identifier validation or marketplace outcomes.

### Evidence

On the synthetic demo store, proposing to discontinue `PU-1004` changes the simulation from **0 to 2 findings**: two live listings match the model rule. Its linked page is `CONTEXT` under the stored retain policy; the attached feed mapping is also context, not an assessed violation. The temporary-copy rollback completes and the source store is unchanged.

As a second, different proposal, setting `BR-1343`'s missing `gtin` to the clearly synthetic value `DEMO-GTIN-0011` changes its modeled finding count from **2 to 0**. Two prior findings no longer match on the temporary copy; this does not prove that any source record changed or that a feed would accept the value. Both examples can be reproduced with `make simulate-ui` or `./bin/relate simulate-change`.

On the committed demo, the bounded traversal from `PU-1004` returns **1,158 distinct nodes and 2,753 distinct relationships** within four hops, below caps of 2,000 nodes and 6,000 relationships. These are connected-context objects, not impacts. The imported sample reports **100% structural context coverage**: 90 of 90 active/pending products have a category, at least one listing, a category feed mapping and a category price rule. Neither traversal counts nor coverage prove that data is current, complete or ready to publish.

A separate controlled benchmark uses **20 hand-authored synthetic scenarios and 22 products**, including similar-but-unrelated negative controls. Expected finding sets and action dependencies were recorded before execution. Across three repetitions, Cascade, direct SQLite joins and CSV-table lookups each matched all **120 before/after finding sets and 60 action plans**. This checks agreement with that small hand-authored oracle; it does not show that graphs are faster or validate production accuracy. Practitioner review and real anonymized incident stories remain outstanding.

`blast_radius` and `make report` also expose a separate current-state `required_field_assessment`:

- `NO_DATA`: no Product matches the SKU.
- `MISSING_LINK`: the Product has no `IN_CATEGORY` relationship.
- `NOT_ASSESSED`: the Product is outside the active/pending scope, or required-rule coverage/data is incomplete.
- `MODELED_RISK`: a checked required target field is absent.
- `CLEAR_WITHIN_MODEL`: every linked category has a complete stored required-field rule and all stored required targets are present.

For `PU-1004`, the baseline assessment is `CLEAR_WITHIN_MODEL`; after a proposed discontinuation it becomes `NOT_ASSESSED`, because only active and pending products are in the required-field assessment scope. Neither status proves graph completeness, live feed eligibility or absence of external risk.

### Decision

Use Cascade as a model-scoped review aid, not as a “safe to ship” verdict or an automation that applies changes. Inspect each finding's stored path, validate relevant source data and external diagnostics, then make any approved change in its source system and verify the result there. A connection proves stored reachability, not that a distant object will break; the benchmark is not a measured comparison with SQL.

## What connects to what

- `Product` → `Listing` → `Marketplace` — where it is actually sold
- `Feed` → `Marketplace` — which synthetic marketplace route that feed serves
- `Product` → `Category` → `Rule`, `Campaign`, `Segment` — the commercial machinery pointed at it
- `Category` → `Mapping` → `Feed` — synthetic required-field contracts (for example, the demo's `gtin` fixture; live marketplace rules and GTIN eligibility conditions are not modeled)
- `Page` → `Product` / `Category` — what the site shows and links
- Imported stores also connect an `ImportBatch` to its products and retain source metadata; each category price rule models a `cost × multiplier` floor.

The graph makes stored links inspectable; `make report` applies explicit domain rules to summarize modeled direct impacts. Where a link *should* exist and doesn't, the missing edge **is** the answer (orphan pages, invisible stock).

## How it uses Relate

- **Mode:** single file (`store/catalog.rl`) — **1.1 MB**, committed to the repository.
- **Why this mode:** one file *is* the whole database. No database server,
  signup or directory to reconcile; the query interface is
  `relate query --database store/catalog.rl`. The optional simulation UI starts
  a temporary HTTP process on `127.0.0.1` only. Copy or move the file and the
  graph travels with it. CSV imports build a separate, Git-ignored file under
  `store/imported/`; the importer refuses to target the committed demo store.
- **What the graph models:**

  | Node | Meaning |
  | --- | --- |
  | `Product`, `Brand`, `Category`, `Supplier` | the catalog itself |
  | `Listing`, `Marketplace`, `Feed`, `Mapping` | where it is published, and the field contract each feed enforces |
  | `Rule`, `Campaign`, `Segment` | the commercial machinery pointed at the catalog |
  | `Page` | landing / category / product pages on the site |

  Relationships: `IN_CATEGORY`, `HAS_BRAND`, `SUPPLIED_BY` · `OFFERS`, `PUBLISHED_ON`, `PUBLISHES_TO` · `HAS_MAPPING`, `APPLIES_TO` · `TARGETS`, `FILTERS_BY` · `FEATURES`, `COVERS`, `LINKS_TO`. **1,667 nodes and 3,735 relationships.**

## What is verified before you trust a number

Every figure above comes from a run, and each one can be traced to the thing that produced it:

| Claim | Where it is checked |
| --- | --- |
| What the six Cypher views and BFS context return | `make verify` asserts query outputs; `tests/test_graph_walk.py` checks BFS identities, bounds, cycles and convergent paths |
| Twelve gates exist | `scripts/check_claims.sh` counts the gate markers inside `scripts/verify.sh` |
| Six MCP tools, by name | `check-claims` asks the live server for `tools/list` |
| Simulation diff, source preservation and rollback recovery | `scripts/verify.sh` checks MCP source hash; `tests/test_simulation.py` exercises CLI/UI and injected exception, timeout and interruption paths on disposable copies |
| CSV validation, idempotence, provenance, comparison and exports | `tests/test_import_csv.py`, included in `make verify`, exercises valid/rejected imports, repeat imports, two alternatives, output and demo-store protection |
| 1,667 nodes · 3,735 relationships · 600 products · 553 clean | `verify` gate `07` (self-grading), reconciled against the README |
| Outputs cannot drift during a refactor | `make golden` compares demo, report and verify output byte for byte |
| Modeled direct-impact summary | the `**Modeled direct impacts:**` line from `make report` |

The committed demo store is **synthetic** (seed 42, generator in this repository, deliberate defects planted and asserted). The optional import example uses product rows from a publisher-labeled CC0 sample, with a documented transformation and separate synthetic relationship context. No production, regulated or employer data appears in the project.
**No AI runs inside the product:** typed model checks and deterministic
bounded BFS read the store; connected context remains separate from modeled
findings.

## Setup and run

Prerequisites: Python 3.9+, GNU Make, Bash and Git. On some Linux
distributions, install `python3-venv` as well. No separately installed Relate
CLI, server or signup is required.

```bash
git clone https://github.com/koztechie/cascade.git
cd cascade
make verify
```

On first run, `make verify` creates `.venv` and installs the pinned
`relate_db` client from PyPI. It checks the committed store read-only and runs
the gates against a generated store in a disposable temporary directory; it
does not replace `store/catalog.rl`. After setup, a successful run ends with
`== verify: OK ==`; a failed check returns non-zero without an automatic retry.

**From zero to an answer, in this order:**

1. Open [`viewer.html`](https://github.com/koztechie/cascade/blob/main/viewer.html) —
   the connected neighbourhood, already built: offline, no server, **no query written**. `make report` gives the separate modeled direct-impact verdict.
2. `make verify` — twelve gates, ending `== verify: OK ==`.
3. `make report` — a paste-into-a-ticket markdown report that opens with a
   **one-line verdict**, again with no Cypher.
4. For a change preview, run `make simulate-ui` (loopback only), or send a
   version-1 proposal to `./bin/relate simulate-change --database
   store/catalog.rl`. For agents, `.mcp.json`, `opencode.json` and
   `.agents/skills/cascade/SKILL.md` expose six MCP tools, including
   `simulate_change`; the source connection remains read-only and the proposal
   is rolled back on a temporary copy.
5. To use a CSV catalog, read
   [`docs/importing-csv.md`](https://github.com/koztechie/cascade/blob/main/docs/importing-csv.md);
   `make import-sample` builds the separate example store, and
   `compare-changes` exports a two-option review as Markdown or JSON.

## Where the data lives

- `store/catalog.rl` — the persistent Relate demo store, **committed** to this repository.
- `data/load.cypher` — the generated load script (`scripts/generate_data.py`, seed 42).
- `data/demo_params.json` — the demo SKU and category pair used by the queries.
- `store/imported/catalog.rl` — the default local CSV-import destination; Git-ignored.

The committed demo is synthetic: realistic structure, deliberate defects, no real business data — and the generator ships in the repository, so every row can be audited. The optional import sample starts from product rows published as CC0, with its source, license label and transformations documented in [`examples/import/SOURCE.md`](https://github.com/koztechie/cascade/blob/main/examples/import/SOURCE.md); its relationships and price-floor rule are synthetic. Imported stores remain local and are not encrypted.

## Product capabilities, third-party tools and AI tools

**Product capabilities (Relate):** Cascade's `bin/relate` command uses the
pinned embedded `relate_db` Python client and serves **six MCP tools** over
stdio against a single-file `.rl` store, with Cypher as the query language.
Five tools inspect or query the source read-only; `simulate_change` applies a
typed proposal only to a disposable copy and rolls it back. The optional UI
uses a loopback-only Python HTTP server. No separately installed Relate CLI is
required. Separate `import-csv` and `compare-changes` commands validate local
CSV files, build an imported store, compare two proposals and export Markdown
or JSON; they do not connect to external catalog systems or write the committed
demo store. Bolt, remote HTTP and the Rust library are not used by this
submission.

`read_cypher` accepts one statement up to 16 KiB, limits variable paths to four
hops and returned rows to 200, and runs in a five-second isolated worker. It
adds an outer query limit, but that does not bound all scan or sort work.

**Third-party tools:** `cytoscape.js` (MIT, vendored in `vendor/`) for the viewer; Relate and the `relate_db` client (Apache-2.0).

**AI tools:** AI-assisted development — design, code, tests and docs produced with AI under the project owner's direction. **No AI runs at runtime**: typed model checks and deterministic bounded BFS read the store; connected context remains separate from modeled findings. The new local review-video candidate uses on-screen captions and a score synthesized locally by the repository's existing script; it has no voice narration. The previously submitted video is a separate historical snapshot.

**Start date and prompts:** project-specific development began **21 November
2026**, inside the contest window. Third-party components and tools are
disclosed above. The **prompts** are part of the record as well:
[`docs/agent-session.md`](https://github.com/koztechie/cascade/blob/main/docs/agent-session.md)
records the agent session, its Cypher and the results, including the moment
the agent corrected its first query.

## КІНЕЦЬ ТЕКСТУ ДЛЯ ВСТАВЛЕННЯ

---

## Separate Devpost gallery caption (not part of the Story text)

Use only if a read-only check confirms gallery caption #6 is still outdated:

> Within the model: 2 live listings classified as offline; linked page `CONTEXT`
> (retained by policy); attached feed mapping `CONTEXT`, not an assessed
> violation.

---

## Чек-лист перед вставкою

- [ ] Усі **5 заголовків шаблону** на місці і в правильному порядку
      (`Use case` → `How it uses Relate` з `- Mode:` / `- Why this mode:` / `- What the graph models:` → `Setup and run` → `Where the data lives`).
- [ ] Є окрема секція **`What connects to what`** (чекліст подачі).
- [ ] Є **заява §4**: Product capabilities · third-party tools · AI tools.
- [ ] **Пітч однаковий** із README і описом репо (перевірити актуальну довжину; поле
      *Elevator pitch* на сторінці 1 має збігатися з цим пітчем — див. `devpost-submission-form.md`; останній успішний публічний fetch уже показав правильний tagline).
- [ ] **Жодних імен суддівської панелі** — за рішенням **V1** імена не
      зберігаються в репозиторії; шаблон пошуку тримати **поза** ним (у приватних нотатках), а не в цьому файлі.
- [ ] Перевірити числа за актуальним README: 1,667 · 3,735 · 600 · 553 ·
      1.1 MB · BFS 1,158 nodes / 2,753 relationships · 12 gates · 7 numbered
      query files · 6 MCP tools. Keep the legacy Query 01 timing clearly labeled.

## Відкриті нотатки

1. **Аудіо й розкриття §4:** попередню заяву про конкретний голосовий runtime
   прибрано: його вихідний матеріал тут не підтверджений. Новий локальний
   review-video candidate має видимі captions і музику зі скрипта репозиторію,
   без voice-over; старий поданий ролик — окремий історичний snapshot.
2. **Фразеологія §3 уточнена:** у кроці39 перелік був записаний скорочено
   (*CLI, embedded use, MCP, or a connection to Neo4j or Aura*), а в правилах дослівно: *«for example through the CLI, embedded use, WebAssembly, MCP, Bolt or HTTP, hybrid retrieval, or a connection to Neo4j or Aura»*.
   Перелік «for example» = не вичерпний, тож скорочений підмножини достатньо; **WebAssembly і hybrid retrieval навмисно не згадуємо** (перший не використано — M3 відкладено; другий поза обсягом і не є пропуском, якщо мовчати).
3. **Не дублюємо README повністю:** опис = стратегічна історія
   (проблема → чому граф → аудований доказ → шлях адопції); повні таблиці, таймінги та обмеження лишаються в README і `docs/limitations.md`.
