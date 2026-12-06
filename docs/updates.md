# Публічні правки після публікації — механізм, статус і готові тексти

**Правило автора (діє для всіх майбутніх хакатонів):** правки вже
опублікованих текстів НЕ вносити тихим редагуванням:

1. **Devpost** — лише **новий** «Post an update»; раніше опубліковані
   оновлення **редагувати не можна** (підтверджено автором 29.11).
2. **dev.to** — **UPD-блок у кінці статті** з датою й часом; наявний UPD
   можна доповнити в редакторі поста (це не переписування статті).

Джерело правила: відповідь автора 29.11.2026; досьє §12.

## Поточний стан (зовнішні read-only перевірки станом на 05.12.2026; локальні правки 06.12)

| Площина | Що висить | Наступна дія |
| --- | --- | --- |
| Devpost Story | Остання успішна зовнішня перевірка 05.12; пізніший read-only fetch повернув 403. Локальну Story оновлено до Problem → Change → Evidence → Decision із двома відтворюваними симуляціями | Перед будь-яким ручним редагуванням звірити Story та gallery; зовнішня форма не змінювалася |
| Devpost updates | Остання успішна перевірка 05.12 засвідчила 5 updates, останній — #5; пізніший fetch повернув 403. Локальний draft #6 тепер містить обидві симуляції та межі доказу | Перед публікацією вручну перевірити, що #5 і досі останній; не публікувати автоматично |
| dev.to | Останній read-only fetch 05.12 підтвердив UPD #4 як останній; основний текст має старе порівняння SQL та старі implementation counts | Локальний UPD #5 із симуляціями, benchmark і уточненням provenance озвучення готовий як чернетка; основний текст і попередні UPD не переписувати |
| YouTube | Остання read-only перевірка 05.12 підтвердила старе 90-секундне відео; глава 00:40 містить ілюстративне SQL-порівняння | Локальний description addendum оновлено; відео й назву не змінювати та не перезаливати без окремого рішення |
| GitHub / local work | Push виконано 06.12.2026: коміт `fae38bc` (85 файлів) на `origin/main`; CI на GitHub зелений — усі 5 етапів, уперше з benchmark-етапом, 42 с. Live README перевірено: усі 18 відносних лінків віддають 200, `476` / `eleven gates` / `five read-only tools` / `12–17 s` / колонка `Median` зникли. Видалено `docs/devpost-registration.md` (особисті нотатки) і 2 мертві query-файли. `store/catalog.rl` = `285a7c38…`, reproducible, 6 constraints; числа 1 667 / 3 735 незмінні. Локальні `verify` / `golden` / `check-claims` / `demo` / `report` / `benchmark` зелені | Зовнішні площини не змінювались: Devpost Story, dev.to й відео досі несуть старі числа; чернетки готові й чекають на окреме рішення автора |
| X | Відомий допис від 28.11 не згадує прогноз feed-sync | Не потребує змін для цього пункту |

Жодних зовнішніх сторінок чи відео не змінювали. Останні read-only перевірки dev.to та YouTube датовані 05.12; пізніший fetch Devpost повернув 403. Перед ручною публікацією обов'язково звірити live-поля та нумерацію. Тексти нижче — локальні чернетки після push; нічого не публікувати автоматично.

---

## 1. Devpost — оновлення #2 (НОВЕ; редагування попереднього немає)

> **✅ ОПУБЛІКОВАНО** — Nov 29, 2026, 07:07 AM EST (перевірено на сторінці 29.11: тіло збігається дослівно).

**Title:** `What "the path is the proof" means — a precision`

**Body:**

```
One more precision, so the slogan is not read as a causal claim: a path proves the connection between two objects — not that the far end will break. The README now reads "a score is a claim; a path is a claim with evidence": the evidence is the route itself, re-runnable in the viewer and citable by an agent. Causality is carried elsewhere — by the typed direct layer the verdict reads (2 listings for PU-1004, not 379) and by the queries that encode feed contracts and dates. Reachability is not causality; the full breakdown stays in docs/limitations.md ("Reachability is not causality").
```

---

## 2. dev.to — доповнити наявний UPD

> **✅ ОПУБЛІКОВАНО** — основний варіант: речення вставлене в кінець наявного
> UPD-абзацу перед `Full breakdown:` (перевірено 29.11).

Речення вставити в кінець наявного UPD-абзацу, **перед** `Full breakdown:`:

```
The same limit applies to the slogan: the path proves the connection, not the damage — a score is a claim; a path is a claim with evidence.
```

**Запасний варіант** (якщо редагування поста недоступне) — другий блок у
кінць статті, час заповнити моментом дописування:

```
**UPD — 29 November 2026, __:__ (Kyiv):** One more precision: the path proves the connection, not the damage — "a score is a claim; a path is a claim with evidence". Causality lives in the typed direct layer the verdict reads (2 listings for PU-1004, not 379) and in the queries that encode feed contracts and dates, not in the four-hop walk. Full breakdown: docs/limitations.md, "Reachability is not causality".
```

---

## 3. Попереднє уточнення від 29.11 (історична примітка, не поточна специфікація)

- Тодішній локальний README і `docs/limitations.md` пояснювали, що reachability
  не доводить причинність, і наводили розклад рядків як вузлів. Це було
  **замінено виправленням від 03.12**: query `01` повертає 478 згрупованих
  результатних рядків, але не підтверджує унікальність сутностей і не
  повертає відповідні шляхи;
- `PLAN64`, крок 59: блок **«Якщо запитають про причинність»** — дослівна
  30-секундна відповідь суддям;
- На той час tweet від 28.11 та відео містили старі формулювання. Відео
  виправлено **локально**; опублікований YouTube-файл і публікація X не
  змінювалися.

---

## 4. Пункт 2 — виправлення числа рядків і наслідків

> **ПІДГОТОВЛЕНО 03.12.2026 · УТОЧНЕНО 04.12.2026 · НЕ ОПУБЛІКОВАНО.**
> Ця рання чернетка застаріла й замінена сукупними текстами в розділі 5;
> не використовувати окремо.
> Це знімок стану на 04.12: тоді останній успішний fetch Devpost показав
> виправлений tagline та gallery caption #1, а наступний запит повернув
> HTTP 403. Стан застарів: read-only `curl` 05.12 повернув HTTP 200; див.
> поточну таблицю на початку цього файла. За запитом автора попередні Devpost updates не редагуються;
> потрібне нове update. dev.to отримує окремий новий UPD, не тиху заміну
> основного тексту.

### Devpost — вибірково виправити те, що ще застаріло

Увага: tagline нижче вже збігався з публічною сторінкою під час останнього
успішного fetch. Не змінювати його повторно, якщо він і далі збігається.
Повна виправлена Story підготовлена в `docs/devpost-description.md`; її
локальна версія для вставлення — `/mnt/data/devpost-gallery/about-the-project.md`.
Текст ключових замін для полів, які після повторної перевірки виявляться старими:

**Tagline:**

```
One Cypher query shows connected context; a separate report identifies modeled direct impacts.
```

**Who this is for (останнє речення):**

```
The graph makes connected context inspectable; make report separately identifies modeled direct impacts.
```

**Why it is useful, in numbers:**

```
For one discontinued product, query 01 returns 478 rows from the bounded four-hop neighbourhood in a 600-product catalog. That is a query-result count, not a verified count of unique entities or consequences. For PU-1004, `make report` classifies 2 live listings as offline under the model rule (`CONFIRMED`, not independently verified marketplace outcomes), classifies the linked product page as `CONTEXT` because its stored lifecycle policy retains it after discontinuation, and shows the attached category feed mapping as `CONTEXT`, not a proven contract violation. Pages with an unpublish policy are `CONFIRMED` within the model; missing or unsupported policies need `REVIEW`. The five model-scoped statuses distinguish a rule match (`CONFIRMED`), a named condition (`CONDITIONAL`), a finding that needs validation (`REVIEW`), related context that is not an impact (`CONTEXT`), and insufficient evidence (`UNKNOWN`).
```

**Archived wording — do not reuse:** this early draft included an unverified
“ten tables” comparison with SQL. The current replacement copy omits that claim;
it is not an established SQL limitation or benchmark.

Якщо вони досі застарілі, замінити cover файлом `video/thumbnail-devpost.png`, а gallery screenshots
1, 2, 3, 6 і 8 — відповідно `video/devpost-question.png`,
`video/devpost-scale.png`, `video/devpost-viewer.png`,
`video/devpost-verdict.png` та `video/devpost-close.png`. Оновлені gallery captions:
caption першого gallery item уже був виправлений в останньому успішному fetch;
перевірити інші підписи перед заміною.

```
01-question.png: The question: "We are discontinuing PU-1004 — what breaks?" The graph adds connected context; make report separately models direct impacts.
02-scale.png: Submitted 27 November snapshot: 600 products · 1,667 nodes · 3,730 relationships. The current repository has 3,735 relationships. Query 01 returns 478 four-hop neighbourhood rows — context, not a consequence count.
03-viewer.png: viewer.html after a real click: 130 nodes · 142 relationships. A path shows connectivity, not proof that a distant object will break.
06-verdict.png: Within the model: 2 live listings CONFIRMED; linked page CONTEXT (retained by policy); feed mapping CONTEXT; no violation assessed.
08-close.png: Graph context; modeled direct impacts in a separate report. github.com/koztechie/cascade · no signup · no server.
```

### Devpost — нове update #4

**Title:**

```
Feed routing narrows matches—not rejection diagnoses
```

**Body:**

```
I added explicit `Feed-[:PUBLISHES_TO]->Marketplace` links. Query `02` now follows each rejected listing's `PUBLISHED_ON` marketplace and checks only required mappings from feeds connected to that destination and the product's category. This removes cross-marketplace matches: in the synthetic store, 8 of 44 rejected listings match a required missing-`gtin` contract on their modeled route — 4 Google Shopping / Google Merchant Center and 4 Facebook Shop / Meta Catalog. The previous category-only join could pair an Amazon listing with Google Merchant Center; it no longer does. These are synthetic contract matches, not diagnosed rejection causes: the graph contains no marketplace diagnostic data, and a missing field alone does not establish why a listing was rejected. The actual reason must be checked in the relevant marketplace diagnostics. Separately, the graph now stores product-page lifecycle policies: PU-1004's `retain_after_discontinuation` page is `CONTEXT`, not a predicted shutdown; missing or unsupported policies need `REVIEW`. These are not verified HTTP outcomes. The current store has 1,667 nodes and 3,735 relationships. Updated query and limits: https://github.com/koztechie/cascade/blob/main/queries/02_rejected_root_cause.cypher · https://github.com/koztechie/cascade/blob/main/docs/limitations.md
```

### dev.to — додати UPD #4 в кінець статті

```
**UPD #4 — 4 December 2026, __:__ (Kyiv):** Two linked corrections to my earlier model description. Product pages now carry a synthetic lifecycle policy: PU-1004's `retain_after_discontinuation` policy classifies its page as `CONTEXT`, not as a predicted shutdown; `unpublish_on_discontinuation` is `CONFIRMED` only within the model, while a missing or unsupported policy needs `REVIEW`. These are not verified HTTP outcomes. I also added explicit `Feed-[:PUBLISHES_TO]->Marketplace` links. Query `02` now follows each rejected listing's `PUBLISHED_ON` marketplace and checks only required mappings from feeds connected to that destination and the product's category. That removes cross-marketplace matches: in the synthetic store, 8 of 44 rejected listings match a required missing-`gtin` contract on their modeled route — 4 Google Shopping / Google Merchant Center and 4 Facebook Shop / Meta Catalog. These are synthetic contract matches, not diagnosed rejection causes: the graph contains no marketplace diagnostic data, and a missing field alone does not establish why a listing was rejected. The actual reason must be checked in the relevant marketplace diagnostics. The store now holds 1,667 nodes and 3,735 relationships. Updated query, generator and limitations: https://github.com/koztechie/cascade/blob/main/queries/02_rejected_root_cause.cypher · https://github.com/koztechie/cascade/blob/main/scripts/generate_data.py · https://github.com/koztechie/cascade/blob/main/docs/limitations.md
```

### YouTube — замінити опис, якщо відео не перезаливається

**Title:** keep the verified current title unchanged: `Cascade: connected context and modeled direct impacts`.

**Description:**

```
One Cypher query shows connected context; a separate report identifies modeled direct impacts.

This 90-second video records the submitted 27 November snapshot (1,667 nodes, 3,730 relationships). The current repository has 1,667 nodes and 3,735 relationships after follow-up model corrections. It now includes synthetic `Feed-[:PUBLISHES_TO]->Marketplace` links; query 02 matches a rejected listing only to required category mappings from feeds connected to that listing's marketplace. In this synthetic store, 8 of 44 rejected listings match that modeled condition (4 Google Shopping / Google Merchant Center; 4 Facebook Shop / Meta Catalog). These are not marketplace diagnoses: the graph contains no marketplace rejection diagnostics, and a missing `gtin` alone does not establish why a listing was rejected. Check the relevant marketplace diagnostics to establish an external reason.

Query 01 returns 478 result rows for a bounded four-hop neighbourhood; that is not a count of consequences or a verified count of unique entities. In the current model, PU-1004's two live listings are `CONFIRMED` only under the model rule, and its page is `CONTEXT` because the stored lifecycle policy retains it after discontinuation. The attached feed mapping is `CONTEXT`, not an assessed contract violation. Model-scoped statuses describe evidence, not real-world certainty. Current implementation: https://github.com/koztechie/cascade

Built for the Relate by Neo4j Hackathon.
Repository: https://github.com/koztechie/cascade

Chapters
0:00 The problem — a weekly change nobody can trace
0:10 The four-hop neighbourhood — context, not a consequence count
0:23 A path shows a connection — not proof of damage
0:40 Ten tables and a recursive CTE, or one variable-length pattern
0:51 The agent gets connected context; the separate report models direct results with evidence statuses
1:08 Entity IDs and typed paths; the page is retained by its modeled policy; the attached feed is context, not a violation finding
1:17 Every number comes from a run, not from typing

Accessibility: English subtitles are burned into the video.

AI disclosure: the narration voice is generated with Kokoro-82M (Apache 2.0), run locally. The music is synthesised by this project's own build script. No third-party media is used.
```

Якщо старий ролик лишається публічним, закріплений коментар до нього:

```
Correction: this 27 November video is a snapshot of the submitted store (1,667 nodes, 3,730 relationships); the current repository has 1,667 nodes and 3,735 relationships. The graphic's “475 consequences” wording was wrong: query 01 returns 478 rows for a bounded four-hop neighbourhood, not a consequence count or a verified count of unique entities. The report also described the linked product page as deadened and the attached feed contract as broken, neither of which was modeled. The current synthetic model stores page lifecycle policies: PU-1004's `retain_after_discontinuation` policy makes its page `CONTEXT`, not a predicted shutdown; missing or unsupported policies need `REVIEW`. The report marks 2 live listings `CONFIRMED` only under its model rule and the attached feed mapping as `CONTEXT`, not an assessed violation. A further correction adds synthetic `Feed-[:PUBLISHES_TO]->Marketplace` links. Query 02 now matches a rejected listing only to required category mappings from feeds connected to that listing's marketplace. In the synthetic store, 8 of 44 rejected listings match (4 Google Shopping / Google Merchant Center and 4 Facebook Shop / Meta Catalog). This narrows the modeled contract match; it does not diagnose the marketplace's actual rejection reason. The graph contains no marketplace diagnostics; a missing `gtin` alone is not proof of the reason. These statuses describe model evidence, not external certainty. Corrected query and limits: https://github.com/koztechie/cascade/blob/main/queries/02_rejected_root_cause.cypher · https://github.com/koztechie/cascade/blob/main/docs/limitations.md
```

Сам відеофайл не можна замінити на YouTube без нового завантаження. Локально
оновлений `video/cascade-demo.mp4`, обидві обкладинки та gallery replacement
images підготовлені; згідно з поточним обмеженням, нічого не завантажувалося
й не публікувалося.

---

## 5. D.49–80 — CSV import, independent benchmark та зовнішні матеріали

> **ЧЕРНЕТКА; ЗОВНІШНІЙ СТАН ЗВІРЕНО READ-ONLY 05.12.2026.** dev.to має
> UPD #1–#4; останній успішний fetch Devpost показав п'ять update-постів, але
> новий fetch у цій сесії повернув 403 — номер треба звірити вручну. YouTube
> description досі має ілюстративне SQL-порівняння без вимірювань; ролик —
> старий snapshot. Жодних сторінок чи відео не змінювали.

**Рекомендація:** після того, як зміни будуть у публічному GitHub, розглядати
тільки update **#6** і лише якщо повторна перевірка підтвердить, що #5 досі
останній. Він поєднає коротке correction про lifecycle/SQL із новим
імпортом, structural coverage та двома варіантами change-review. Не
повторювати `required_field_assessment` і число 59, уже наявні у Story. Якщо
#6 з'явиться до перевірки, не створювати #7.

Draft #6 нижче оновлено: він поєднує імпорт/порівняння з 20-сценарним
синтетичним benchmark і пояснює його межі; повну Story заради цього
benchmark переписувати не потрібно.

### Devpost — повний draft нового update #6

**Title:**

```
Import, compare, and test catalog change reviews
```

**Body:**

```
One correction to my 4 December update: the current synthetic model does store product-page lifecycle policies. For PU-1004, `retain_after_discontinuation` classifies the linked page as `CONTEXT`; an `unpublish_on_discontinuation` policy is `CONFIRMED` only within the model; and a missing or unsupported policy needs `REVIEW`. These are not verified HTTP outcomes. The original “ten tables and a recursive CTE” comparison was illustrative, not measured evidence that SQL is harder or slower.

One correction to the earlier AI disclosure: the current repository does not contain the voice-generation source needed to verify the named narration model. The new local review-video candidate has no voice-over; the submitted video remains an unchanged historical snapshot.

The repository now includes a strict two-file CSV import for products, listings, required-GTIN feed mappings and category price-floor rules. It creates a separate Git-ignored store and records source name/URL, receipt time and input hashes. The included 100-product catalog starts from a publisher-labeled CC0 sample; its relationship context and one deliberately lowered price are synthetic. The committed 600-product demo store remains separate and unchanged. The CLI compares exactly two proposals for one SKU and exports Markdown or JSON; each simulation runs on a temporary copy and rolls back.

The local change-review UI demonstrates two proposals on the synthetic store. Discontinuing `PU-1004` changes the finding count from 0 to 2, both live-listing findings. Setting `BR-1343`'s missing `gtin` to `DEMO-GTIN-0011` changes the count from 2 to 0; that value is a demo placeholder, not a validated GTIN. Both simulations roll back and report the source store unchanged. These model results are not marketplace outcomes or proof that source data changed.

The main context view now uses deterministic bounded BFS, separate from typed model findings. For PU-1004 in the 600-product store it returns 1,158 distinct nodes and 2,753 relationships within four hops, below caps of 2,000 nodes and 6,000 relationships; it also has a four-second query-boundary limit and a separate five-second worker timeout. Legacy query 01 still returns 478 grouped path-query rows, but is not used by the main demo, report or viewer. `read_cypher` accepts one statement up to 16 KiB, limits variable paths to four hops and returned rows to 200, and runs in a five-second worker; its row cap does not bound all scan or sort work.

One synthetic scale run also generated 10,000- and 100,000-product stores. Both walks stopped at the 2,000-node cap; the generated SKU differed by store size, so this is not a controlled same-root comparison. The 100,000-product direct function call took 6.119 seconds because the four-second budget is checked between database queries. The CLI/MCP worker timeout is five seconds, but worker termination was not exercised by this direct-call benchmark.

I also added a controlled benchmark with 20 hand-authored synthetic scenarios and a separate 22-product CSV fixture. The expected full finding sets and action dependencies were recorded before running the queries. Across three repetitions, Cascade, direct SQLite joins, and standard-library CSV-table lookups each matched all 120 before/after finding sets and all 60 action plans: 100% precision and recall, with zero false positives and false negatives. The fixture includes similar-but-unrelated links as negative controls.

One local run measured cold start / median machine task-to-plan time as 222.701/64.703 ms for Cascade, 4.034/0.195 ms for SQLite, and 4.393/0.046 ms for CSV lookups. These are not human completion times or a statistical performance study; each task included a pre-supplied typed operation. This small synthetic benchmark does not show that graphs are faster or validate production accuracy. Practitioner review and real anonymized incident stories remain outstanding.

The article's older counts and interface details also need this correction: the current demo has 1,667 nodes and 3,735 relationships, MCP exposes five read-only tools plus one simulation tool, and `make verify` runs twelve gates. The 90-second video is an earlier snapshot. Cascade does not connect to a live catalog, validate GTIN format, run a feed sync or establish marketplace acceptance.

Details: https://github.com/koztechie/cascade/blob/main/benchmark/README.md · https://github.com/koztechie/cascade/blob/main/benchmark/results/latest.json · https://github.com/koztechie/cascade/blob/main/docs/importing-csv.md · https://github.com/koztechie/cascade/blob/main/docs/limitations.md

```

### dev.to — повний draft нового UPD #5

> Попередній локальний текст UPD #5 про симулятор окремо замінено цією
> сукупною версією. Публічний пост не редагували.

```
**UPD #5 — 6 December 2026, __:__ (Kyiv):** One correction to my original article: “ten tables and a recursive CTE” was illustrative, not a measured SQL comparison. I have now run a narrow, same-data benchmark; it does not show that graphs are faster.

The repository includes a two-file CSV import for products, listings, required-GTIN feed mappings and category price-floor rules. It builds a separate Git-ignored store, records provenance and reports structural context coverage. The included 100-product example starts from a publisher-labeled CC0 sample; its relationships and one deliberately lowered price are synthetic. The committed 600-product demo remains separate. The CLI compares exactly two proposals for one SKU and exports Markdown or JSON; every simulation uses a temporary copy and rolls back. A finding that no longer matches is not proof that source data was corrected.

In the browser UI, proposing to discontinue `PU-1004` changed the modeled finding count from 0 to 2, both for live listings. A separate proposal set `BR-1343`'s missing `gtin` to the clearly synthetic `DEMO-GTIN-0011`; two prior findings no longer matched. Both simulations completed rollback and confirmed that the source store was unchanged. These are bounded model results, not marketplace outcomes.

The earlier article names Kokoro as the narration source. The current repository does not contain the voice-generation source needed to verify that attribution. The new local review-video candidate has no voice-over; it uses on-screen captions and a locally synthesized score. The previously uploaded video remains unchanged.

For evidence, I created a separate hand-authored CSV fixture with 20 synthetic catalog-change scenarios and 22 products, including similar-but-unrelated negative controls. Expected full finding sets and action dependencies were recorded before running the queries. Across three repetitions, Cascade, direct SQLite joins and CSV-table lookups each matched all 120 before/after finding sets and all 60 action plans: 100% precision/recall, zero false positives and zero false negatives.

One local run measured cold start / median machine task-to-plan time: Cascade 222.701/64.703 ms, SQLite 4.034/0.195 ms, CSV tables 4.393/0.046 ms. These are not human completion times or a statistical performance study; each scenario supplied a typed operation. The fixture is synthetic, not production validation. An e-commerce practitioner review and real anonymized incident stories remain outstanding.

Corrections to other old article details: the current demo contains 1,667 nodes and 3,735 relationships; MCP has five read-only tools plus one isolated simulation tool; and `make verify` runs twelve gates. The 90-second video is an earlier snapshot. Cascade does not connect to a live catalog, validate GTIN format, run a feed sync or establish marketplace acceptance.

Methodology and raw results: https://github.com/koztechie/cascade/blob/main/benchmark/README.md · https://github.com/koztechie/cascade/blob/main/benchmark/results/latest.json · https://github.com/koztechie/cascade/blob/main/docs/importing-csv.md · https://github.com/koztechie/cascade/blob/main/docs/limitations.md
```

### YouTube — рекомендований description addendum

> `yt-dlp` read-only fetch у цій сесії підтвердив, що description уже містить
> корекції щодо query 01, lifecycle-політики, feed contract matches,
> `required_field_assessment` та merge inventory, але глава 00:40 і далі
> стверджує непорівняне SQL-твердження. Не замінювати description старою
> чернеткою й не перезаливати відео; додати цей блок після push.

**Title:** залишити `Cascade: connected context and modeled direct impacts`.

```
**Current repository update:** Cascade now has a strict two-file CSV import for products and their channel listings, required-GTIN feed mappings, and multiplier-based category price rules. It builds a separate Git-ignored imported store, records source hashes and receipt time, and reports structural context coverage. The CLI compares exactly two proposals against one baseline and exports Markdown or JSON; each simulation runs on a temporary copy and rolls back. The current demo has 1,667 nodes and 3,735 relationships. MCP exposes five read-only tools plus one isolated simulation tool; `make verify` runs twelve gates.

The local browser UI now shows two actual simulations against the synthetic demo store. Proposing to discontinue `PU-1004` changes the finding count from 0 to 2, both live-listing findings. Setting `BR-1343`'s missing `gtin` to the clearly synthetic `DEMO-GTIN-0011` changes the count from 2 to 0. Both runs report rollback complete and the source store unchanged. The placeholder is not a validated identifier, and neither result predicts feed or marketplace behavior.

The existing description names Kokoro as the narration source, but the current repository does not contain the voice-generation source needed to verify that attribution. The new local review candidate has no voice-over; it uses on-screen captions and a locally synthesized score. The uploaded video remains unchanged.

The main context view now uses deterministic bounded BFS, separately from typed model findings. For PU-1004 it returns 1,158 distinct nodes and 2,753 relationships within four hops, below caps of 2,000 nodes and 6,000 relationships; traversal has a four-second query-boundary limit and a separate five-second worker timeout. Legacy query 01's 478 grouped rows are not the current context result or a consequence count. `read_cypher` accepts one 16 KiB statement, limits variable paths to four hops and returned rows to 200, and has a five-second worker timeout; the row limit does not bound all scan or sort work.

The one-run synthetic scale check also used 10,000- and 100,000-product stores; both walks stopped at the 2,000-node cap. Since the generator selected different SKUs, these runs are not a same-root performance comparison. The 100,000-product direct function call took 6.119 seconds; the five-second worker termination path was not exercised by this benchmark.

A controlled benchmark uses a separate hand-authored synthetic fixture: 20 scenarios, 22 products, and three repetitions per scenario. Expected full findings and action dependencies were recorded before query execution. Cascade, direct SQLite joins, and CSV-table lookups each matched all 120 before/after finding sets and all 60 action plans (100% precision/recall; zero false positives/negatives). One local run measured cold start / median machine task-to-plan: Cascade 222.701/64.703 ms, SQLite 4.034/0.195 ms, and CSV tables 4.393/0.046 ms.

The video's “ten tables and a recursive CTE” chapter is illustrative, not a measured comparison. These timings are a single local machine run, not human task-completion times or a statistical performance study; each task included a structured operation. The fixture is synthetic, and practitioner review and real anonymized incident stories have not been obtained. The 90-second video remains an earlier snapshot; no live catalog, feed sync, marketplace policy, or external updates are involved.

Details: https://github.com/koztechie/cascade/blob/main/benchmark/README.md · https://github.com/koztechie/cascade/blob/main/benchmark/results/latest.json · https://github.com/koztechie/cascade/blob/main/docs/importing-csv.md · https://github.com/koztechie/cascade/blob/main/docs/limitations.md
```

Нове відео не потрібне лише для згадки функції; старий snapshot лишається
неперезавантаженим. Допис X корекції не потребує: він не обговорює ці
можливості.

---

## 6. External material decision — local drafts only

- **Devpost:** local Story follows Problem → Change → Evidence → Decision; update
  #6 draft includes both verified UI simulations and the benchmark limits. Before
  any manual edit, re-check the live Story, gallery and update count; the current
  read-only fetch returned 403. The new candidate cover/video are separate local
  files and have not been uploaded.
- **dev.to:** append only the dated UPD #5 draft after push; do not rewrite the
  existing article or earlier updates. Re-check the live article and fill in the
  actual Kyiv time immediately before posting.
- **YouTube:** add the prepared description note only after review. Keep the
  existing 90-second video and title; its SQL chapter remains a historical
  snapshot. Do not re-upload or overwrite it without a separate decision.
- **Neo4j Community:** category **Projects & Collaboration** is appropriate; a
  technical-post draft is below. Account access, posting permission and current
  community rules have not been confirmed; do not publish until those are.
- **Independent review / feedback:** no independent tester or practitioner
  review is confirmed. H.125, H.127 and final freeze/tag H.128 remain open.

No Devpost, dev.to, YouTube, Neo4j Community or X content has been edited or
published. These texts remain drafts for review; no external action is
authorized here.

### Neo4j Community — technical post draft (Projects & Collaboration)

**Status:** local draft only. Confirm account access, posting permission, and
the community's current rules before using it.

**Title:** A small Relate-backed review of proposed catalog changes

```text
I built Cascade as a local review aid for an e-commerce catalog manager. The
graph keeps connected catalog context inspectable; typed rules report modeled
findings separately. The committed 600-product store is synthetic.

Two browser demonstrations run against temporary copies. Proposing to
discontinue PU-1004 changes the model's finding count from 0 to 2, both for
live listings. A separate proposal sets BR-1343's missing gtin to the
placeholder DEMO-GTIN-0011; two existing findings no longer match. Both
simulations roll back and report that the source store is unchanged. The
placeholder is not a validated GTIN, and neither result predicts a feed sync
or marketplace outcome.

The context view is a deterministic bounded BFS; for PU-1004 it returns 1,158
distinct nodes and 2,753 relationships within four hops. Those are connected
objects, not a count of impacts. A separate 20-scenario synthetic benchmark
checks agreement with hand-authored expected findings; it is not production
validation or evidence that graphs are faster than SQL.

Cascade uses Relate's single-file mode, a local CSV importer, and six MCP
tools. Five inspect the source read-only; the simulation evaluates a typed
proposal on a disposable copy. The code, benchmark method, and model
limitations are public in the repository. Practitioner review has not yet
been obtained.
```
