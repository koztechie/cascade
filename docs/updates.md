# Публічні правки після публікації — механізм, статус і готові тексти

**Правило автора (діє для всіх майбутніх хакатонів):** правки вже
опублікованих текстів НЕ вносити тихим редагуванням:

1. **Devpost** — лише **новий** «Post an update»; раніше опубліковані
   оновлення **редагувати не можна** (підтверджено автором 29.11).
2. **dev.to** — **UPD-блок у кінці статті** з датою й часом; наявний UPD
   можна доповнити в редакторі поста (це не переписування статті).

Джерело правила: відповідь автора 29.11.2026; досьє §12.

## Поточний стан (read-only перевірка 04.12.2026)

| Площина | Що висить | Наступна дія |
| --- | --- | --- |
| Devpost Story | Read-only fetch показує старі “why is this listing rejected” / “which products will be rejected next” та “what single fix clears the most risk”; у story також застарілий опис lifecycle. На сторінці 6 updates; останній уточнює query 01 | Story тихо не редагувати. Після push повторно звірити та додати нове update **#7** із чітким значенням remediation-лічильника й сукупними потрібними уточненнями |
| Devpost updates | Публічна сторінка показує 6 записів; наступний номер — **#7** | Попередні записи не редагувати; опублікувати підготовлений нижче новий update |
| dev.to | Read-only fetch показує UPD #1–#3; основний текст говорить про майбутні відхилення й “clears the most risk”, а UPD #3 застаріло каже, що lifecycle не моделюється | Після push додати коригувальний UPD **#4** наприкінці; час за Києвом заповнити перед публікацією |
| YouTube | `yt-dlp` підтвердив title та description: опис каже, що lifecycle не моделюється, і не пояснює remediation-лічильник. Ролик — snapshot від 27.11 | Після push замінити лише description підготовленим нижче текстом; сам ролик не редагувати й не перезаливати |
| GitHub | Зміни README, запиту й MCP remediation ще локальні до push; public README звірити після push | Після push перевірити README read-only; зовнішні сторінки не редагувати разом із GitHub |
| X | Відомий допис від 28.11 не згадує прогноз feed-sync | Не потребує змін для цього пункту |

Жодних зовнішніх сторінок чи відео не змінювали. Devpost і dev.to перевірено read-only через публічні сторінки; YouTube title/description отримано через `yt-dlp`. Готові тексти нижче — пропозиції для ручного застосування після push; перед будь-якою публікацією ще раз звірити живі поля.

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
  **замінено виправленням від 03.12**: query `01` повертає 476 згрупованих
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
> Dev.to перевірено read-only 04.12; останній успішний fetch Devpost показав виправлений tagline та gallery caption #1, але новий запит повернув HTTP 403. За запитом автора попередні Devpost updates не редагуються;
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
For one discontinued product, query 01 returns 476 rows from the bounded four-hop neighbourhood in a 600-product catalog. That is a query-result count, not a verified count of unique entities or consequences. For PU-1004, `make report` classifies 2 live listings as offline under the model rule (`CONFIRMED`, not independently verified marketplace outcomes), classifies the linked product page as `CONTEXT` because its stored lifecycle policy retains it after discontinuation, and shows the attached category feed mapping as `CONTEXT`, not a proven contract violation. Pages with an unpublish policy are `CONFIRMED` within the model; missing or unsupported policies need `REVIEW`. The five model-scoped statuses distinguish a rule match (`CONFIRMED`), a named condition (`CONDITIONAL`), a finding that needs validation (`REVIEW`), related context that is not an impact (`CONTEXT`), and insufficient evidence (`UNKNOWN`).
```

**Why a graph:**

```
A vector store finds text that looks like the question; it cannot show which objects are connected, because those relationships have to be traversed (listing → product → category → feed contract → rule), not found by similarity. A path shows that a connection exists; it does not prove the far end will break. The separate make report verdict evaluates the modeled direct impacts. In SQL the same question is ten tables and a recursive CTE; here the neighbourhood query is one pattern.
```

Якщо вони досі застарілі, замінити cover файлом `video/thumbnail-devpost.png`, а gallery screenshots
1, 2, 3, 6 і 8 — відповідно `video/devpost-question.png`,
`video/devpost-scale.png`, `video/devpost-viewer.png`,
`video/devpost-verdict.png` та `video/devpost-close.png`. Оновлені gallery captions:
caption першого gallery item уже був виправлений в останньому успішному fetch;
перевірити інші підписи перед заміною.

```
01-question.png: The question: "We are discontinuing PU-1004 — what breaks?" The graph adds connected context; make report separately models direct impacts.
02-scale.png: Submitted 27 November snapshot: 600 products · 1,667 nodes · 3,730 relationships. The current repository has 3,735 relationships. Query 01 returns 476 four-hop neighbourhood rows — context, not a consequence count.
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

Query 01 returns 476 result rows for a bounded four-hop neighbourhood; that is not a count of consequences or a verified count of unique entities. In the current model, PU-1004's two live listings are `CONFIRMED` only under the model rule, and its page is `CONTEXT` because the stored lifecycle policy retains it after discontinuation. The attached feed mapping is `CONTEXT`, not an assessed contract violation. Model-scoped statuses describe evidence, not real-world certainty. Current implementation: https://github.com/koztechie/cascade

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
Correction: this 27 November video is a snapshot of the submitted store (1,667 nodes, 3,730 relationships); the current repository has 1,667 nodes and 3,735 relationships. The graphic's “475 consequences” wording was wrong: query 01 returns 476 rows for a bounded four-hop neighbourhood, not a consequence count or a verified count of unique entities. The report also described the linked product page as deadened and the attached feed contract as broken, neither of which was modeled. The current synthetic model stores page lifecycle policies: PU-1004's `retain_after_discontinuation` policy makes its page `CONTEXT`, not a predicted shutdown; missing or unsupported policies need `REVIEW`. The report marks 2 live listings `CONFIRMED` only under its model rule and the attached feed mapping as `CONTEXT`, not an assessed violation. A further correction adds synthetic `Feed-[:PUBLISHES_TO]->Marketplace` links. Query 02 now matches a rejected listing only to required category mappings from feeds connected to that listing's marketplace. In the synthetic store, 8 of 44 rejected listings match (4 Google Shopping / Google Merchant Center and 4 Facebook Shop / Meta Catalog). This narrows the modeled contract match; it does not diagnose the marketplace's actual rejection reason. The graph contains no marketplace diagnostics; a missing `gtin` alone is not proof of the reason. These statuses describe model evidence, not external certainty. Corrected query and limits: https://github.com/koztechie/cascade/blob/main/queries/02_rejected_root_cause.cypher · https://github.com/koztechie/cascade/blob/main/docs/limitations.md
```

Сам відеофайл не можна замінити на YouTube без нового завантаження. Локально
оновлений `video/cascade-demo.mp4`, обидві обкладинки та gallery replacement
images підготовлені; згідно з поточним обмеженням, нічого не завантажувалося
й не публікувалося.

---

## 5. Пункти 9–12 — уточнення меж синтетичної моделі

> **НЕ ОПУБЛІКОВАНО.** Read-only перевірка 04.12.2026: dev.to API підтверджує
> UPD #1–#3, а основний текст досі питає «what collides if we merge two
> categories»; уточнення додано до чернетки UPD #4 нижче. Devpost під час
> останньої перевірки повернув 403 (попередня доступна перевірка показувала
> 6 updates); локальна копія опису вже каже «inventory, not a simulation».
> YouTube description і доступні англійські автосубтитри не згадують merge.
> Зовнішні сторінки та відео не редагувалися.

### Devpost — нове update #7

**Title:**

```
What the remediation count measures—and what it cannot promise
```

**Body:**

```
A clarification about Cascade's feed rules and remediation count: `Mapping.required`, including the GTIN mappings, is synthetic fixture data—not a statement of live marketplace policy. The generator marks GTIN required for every Google Merchant Center demo category and for Audio, Wearables, Skincare and Haircare in Meta Catalog. The graph has no product/category-specific GTIN eligibility or exemption conditions, so it cannot say whether a real product must have a GTIN.

Queries 05 and 07 include active/pending products and exclude discontinued products, which the generator fully delists. In this fixture, 47 products lack `gtin`; 6 are discontinued, leaving 41 products in the modeled set. Query 07 counts 59 current product × feed-mapping matches with a missing required field. A backfill would clear these modeled contract violations under the synthetic rules; the query does not apply a fix, simulate a sync, or predict or prevent marketplace rejections. Actual feed schedules and per-product sync eligibility are not modeled.

Query 02 follows each rejected listing's modeled marketplace to its feed route and category mapping; 8 of 44 rejected listings match the synthetic condition. These are not rejection diagnoses—the graph has no marketplace rejection diagnostics. Filling a field also does not re-approve an already-rejected listing; it still needs resubmission.

Product pages carry a synthetic lifecycle policy: PU-1004's `retain_after_discontinuation` policy classifies its page as `CONTEXT`; an unpublish policy is `CONFIRMED` only within the model; and a missing or unsupported policy needs `REVIEW`. These are not verified HTTP outcomes. Current queries and model limits: https://github.com/koztechie/cascade/blob/main/queries/02_rejected_root_cause.cypher · https://github.com/koztechie/cascade/blob/main/queries/05_rejection_risk.cypher · https://github.com/koztechie/cascade/blob/main/queries/07_remediation.cypher · https://github.com/koztechie/cascade/blob/main/docs/limitations.md
```

### dev.to — append UPD #4

```
**UPD #4 — 4 December 2026, __:__ (Kyiv):** A clarification about Cascade's synthetic feed rules, remediation count and category-merge query: `Mapping.required` (including the GTIN mappings) is synthetic fixture data, not a statement of live marketplace policy. The generator marks GTIN required for every Google Merchant Center demo category and for Audio, Wearables, Skincare and Haircare in Meta Catalog. The graph has no product/category-specific GTIN eligibility or exemption conditions, so it cannot say whether a real product must have a GTIN.

Queries `05` and `07` include active/pending products and exclude discontinued products, which the generator fully delists. In this fixture, 47 products lack `gtin`; 6 are discontinued, leaving 41 products in the modeled set. Query `07` counts 59 current product × feed-mapping matches with a missing required field. A backfill would clear these modeled contract violations under the synthetic rules; the query does not apply a fix, simulate a sync, or predict or prevent marketplace rejections. Actual feed schedules and per-product sync eligibility are not modeled.

Query `02` follows each rejected listing's modeled marketplace to its feed route and category mapping; 8 of 44 rejected listings match the synthetic condition. These are not rejection diagnoses—the graph has no marketplace rejection diagnostics. Filling a field also does not re-approve an already-rejected listing; it still needs resubmission.

Product pages carry a synthetic lifecycle policy: PU-1004's `retain_after_discontinuation` policy classifies its page as `CONTEXT`; an unpublish policy is `CONFIRMED` only within the model; and a missing or unsupported policy needs `REVIEW`. These are not verified HTTP outcomes.

Query `04` is a merge impact inventory, not a simulation. For `Sneakers` → `Boots`, it lists stored links to either category (rules, campaigns, feed mappings, segments and pages). It does not apply the merge, identify rule conflicts in the merged state, or calculate changed prices. The current store has 1,667 nodes and 3,735 relationships. Details: https://github.com/koztechie/cascade/blob/main/queries/02_rejected_root_cause.cypher · https://github.com/koztechie/cascade/blob/main/queries/04_merge_impact_inventory.cypher · https://github.com/koztechie/cascade/blob/main/queries/05_rejection_risk.cypher · https://github.com/koztechie/cascade/blob/main/queries/07_remediation.cypher · https://github.com/koztechie/cascade/blob/main/docs/limitations.md
```

### YouTube — повна заміна description (read-only; не опубліковано)

**Title:** залишити `Cascade: connected context and modeled direct impacts`.

```
One Cypher query shows connected context; a separate report identifies modeled direct impacts.

This 90-second video is a snapshot of the 27 November submission. The current repository has 1,667 nodes and 3,735 relationships. Query 01 returns 476 rows for a bounded four-hop neighbourhood—not a count of consequences or verified unique entities. For PU-1004, the current model classifies 2 live listings as `CONFIRMED` under its rule and its linked product page as `CONTEXT` because the synthetic lifecycle policy retains it after discontinuation. These are model classifications, not verified marketplace or HTTP outcomes.

The feed mappings are synthetic demo contracts, not statements of live marketplace policy. The model marks GTIN required in every Google Merchant Center demo category and in four Meta Catalog categories, but has no product/category-specific GTIN eligibility or exemption conditions. Query 02 follows the modeled feed-to-marketplace route: 8 of 44 rejected listings match a synthetic missing-field contract. This is not a rejection diagnosis; the graph has no marketplace diagnostic data.

Queries 05 and 07 include active/pending products and exclude discontinued products, which the generator fully delists. In the synthetic store, 47 products lack `gtin`; 6 are discontinued, leaving 41 products in the modeled set. Query 07 counts 59 current product × feed-mapping matches with a missing required field. A backfill would clear these modeled contract violations under the synthetic rules; the query does not apply a fix, simulate a sync, or predict or prevent marketplace rejections. Actual feed schedules and per-product sync eligibility are not modeled. Existing rejected listings still need resubmission after a fix.

Details: https://github.com/koztechie/cascade/blob/main/queries/02_rejected_root_cause.cypher · https://github.com/koztechie/cascade/blob/main/queries/05_rejection_risk.cypher · https://github.com/koztechie/cascade/blob/main/queries/07_remediation.cypher · https://github.com/koztechie/cascade/blob/main/docs/limitations.md

Built for the Relate by Neo4j Hackathon.
Repository: https://github.com/koztechie/cascade

Chapters
0:00 The problem — a weekly change nobody can trace
0:10 The four-hop neighbourhood — context, not a consequence count
0:23 A path shows a connection — not proof of damage
0:40 Ten tables and a recursive CTE, or one variable-length pattern
0:51 The agent gets connected context; the separate report models direct impacts
1:08 Entity IDs and typed paths; the attached feed is context, not a violation finding
1:17 Every number comes from a run, not from typing

Accessibility: English subtitles are burned into the video.

AI disclosure: the narration voice is generated with Kokoro-82M (Apache 2.0), run locally. The music is synthesised by this project's own build script. No third-party media is used.
```

**Сам ролик:** не редагувати й не перезаливати; це зафіксований snapshot подачі від 27.11. **X:** корекція не потрібна — відомий допис не обговорює remediation чи ці лічильники.
