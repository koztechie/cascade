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
| Devpost Story | Read-only fetch повернув повну Story та gallery. Tagline і caption #1 уже виправлені; кількісний абзац каже лише «1 page affected», caption #6 — «1 linked page affected» | Після push замінити лише кількісний абзац та caption #6; не дублювати tagline. Свіжий update #3 помилково каже, що lifecycle policy не змодельована |
| Devpost updates | Публічна сторінка показує останнє виправлення 04.12 о 06:59 EST (update #3) | Після push опублікувати новий update **#4**; попередні updates не редагувати |
| dev.to | Read-only сторінка показує UPD #1–#3; UPD #3 від 04.12 каже, що сторінка `REVIEW`, бо policy не змодельована | Після push додати окремий UPD **#4** наприкінці статті; у заголовку вказати фактичний час за Києвом |
| YouTube | oEmbed підтвердив назву відео; description і субтитри не вдалося перевірити. Опублікований ролик не перезаливався | Якщо залишити старий ролик, після push за потреби оновити description і додати pinned comment; не перезавантажувати без окремого рішення |
| GitHub | Публічний `main` усе ще має старий README (`1 page`, `1 feed contract`) і старий tagline | Нові зміни ще локальні; після погоджених commit/push повторно перевірити README, дані й CI |
| X | Відома публікація від 28.11 не містить числа досяжних рядків | Не потребує змін для цього пункту |

Жодних зовнішніх сторінок чи відео цією роботою не змінювали. Devpost, dev.to, GitHub README та YouTube oEmbed перевірено read-only; повний текст YouTube description і субтитри недоступні через ці інтерфейси. Готові тексти нижче — пропозиції для ручного застосування після push; перед змінами звірити живі поля ще раз.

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
02-scale.png: 600 products · 1,667 nodes · 3,730 relationships. Query 01 returns 476 four-hop neighbourhood rows — context, not a consequence count.
03-viewer.png: viewer.html after a real click: 130 nodes · 142 relationships. A path shows connectivity, not proof that a distant object will break.
06-verdict.png: Within the model: 2 live listings CONFIRMED; linked page CONTEXT (retained by policy); feed mapping CONTEXT; no violation assessed.
08-close.png: Graph context; modeled direct impacts in a separate report. github.com/koztechie/cascade · no signup · no server.
```

### Devpost — нове update #4

**Title:**

```
Product-page lifecycle is now modeled explicitly
```

**Body:**

```
A follow-up correction to my 4 December update: page lifecycle was not modeled when that update was written. The synthetic catalog now stores a lifecycle policy on product pages. PU-1004's `retain_after_discontinuation` policy classifies its page as `CONTEXT`, not as a predicted shutdown. `unpublish_on_discontinuation` is `CONFIRMED` only within the model; a missing or unsupported policy remains `REVIEW`. These are synthetic policy classifications, not verified HTTP behavior. The two live listings remain `CONFIRMED` only under the model rule, and the attached feed mapping is `CONTEXT`; contract violations are not assessed. Updated implementation and limits: https://github.com/koztechie/cascade/blob/main/queries/parts/direct_evidence.cypher · https://github.com/koztechie/cascade/blob/main/docs/limitations.md
```

### dev.to — додати UPD #4 в кінець статті

```
**UPD #4 — 4 December 2026, __:__ (Kyiv):** A follow-up correction to UPD #3: page lifecycle was not modeled when that update was written. The synthetic catalog now stores a lifecycle policy on product pages. PU-1004's `retain_after_discontinuation` policy classifies its page as `CONTEXT`, not as a predicted shutdown. `unpublish_on_discontinuation` is `CONFIRMED` only within the model; a missing or unsupported policy remains `REVIEW`. These are synthetic policy classifications, not verified HTTP behavior. The two live listings remain `CONFIRMED` only under the model rule, and the attached feed mapping is `CONTEXT`; contract violations are not assessed. Updated implementation and limits: https://github.com/koztechie/cascade/blob/main/queries/parts/direct_evidence.cypher · https://github.com/koztechie/cascade/blob/main/docs/limitations.md
```

### YouTube — замінити опис, якщо відео не перезаливається

**Proposed title:**

```
Cascade: connected context and modeled direct impacts
```

**Description:**

```
One Cypher query shows connected context; a separate report identifies modeled direct impacts.

Cascade answers "what is connected to this product?" from a single deterministic file — no signup, no server. Query 01 returns 476 result rows for a bounded four-hop neighbourhood; that is not a count of consequences or a verified count of unique entities. For PU-1004, make report marks 2 live listings `CONFIRMED` only under its explicit model rule, not as verified marketplace outcomes; classifies the linked product page `CONTEXT` because its stored policy retains it after discontinuation; and shows the attached feed mapping as `CONTEXT`, not an assessed contract violation. A page with an unpublish policy is `CONFIRMED` within the model; missing or unsupported policies need `REVIEW`. `CONDITIONAL` depends on a named condition; `UNKNOWN` means insufficient evidence, not proof of safety. These model-scoped statuses describe evidence, not real-world certainty.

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
Correction: the old video graphic's “475 consequences” wording was wrong. Query 01 returns 476 rows for a bounded four-hop neighbourhood; that is context, not a count of consequences or a verified count of unique entities. The old report also said the linked product page would be deadened without a lifecycle policy in the model and called an attached feed contract broken without assessing violations. The synthetic model now stores page lifecycle policies: PU-1004's `retain_after_discontinuation` policy means its page is `CONTEXT`, not a predicted shutdown; an unpublish policy is modeled separately, while missing or unsupported policies need `REVIEW`. The corrected report marks 2 live listings `CONFIRMED` only under its model rule, not as verified marketplace outcomes, and shows the attached feed mapping as `CONTEXT`, not an assessed violation. These statuses describe model evidence, not external certainty. Corrected breakdown: https://github.com/koztechie/cascade/blob/main/docs/limitations.md
```

Сам відеофайл не можна замінити на YouTube без нового завантаження. Локально
оновлений `video/cascade-demo.mp4`, обидві обкладинки та gallery replacement
images підготовлені; згідно з поточним обмеженням, нічого не завантажувалося
й не публікувалося.
