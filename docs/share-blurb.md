# Share blurb — готовий текст для поширення (D55 · крок 32)

**Призначення:** локальна чернетка для однієї чесної публікації. Оновлено під
перевірені CSV-імпорт і порівняння; нічого не публікувалося. Старий YouTube
snapshot не показує цих функцій і не має рекламувати їх як демо.

---

## 1. Теглайн (102 символи — ліміт заголовка 140)

```
A bounded graph walk shows connected context; explicit model rules identify direct impacts separately.
```

Це окремий рядок для поширення — **не** дослівний рядок з `README.md` (той
починається з «Review an e-commerce catalog change…») і не текст Devpost
pitch. Публічний Devpost pitch востаннє перевірений 05.12 і відрізняється;
не змінювати його без окремого доручення.

---

## 2. Готовий абзац для поширення (~80 слів)

```
Cascade now imports a product CSV and its listing/feed/rule context into a separate local Relate store. It records provenance and structural coverage, then compares two change proposals and exports Markdown or JSON. The included price-floor case is synthetic; the source store is unchanged by simulation, and nothing syncs to a marketplace. Code → https://github.com/koztechie/cascade
```

---

## 3. Короткий варіант (для соцмереж, ≤280 символів)

```
New in Cascade: import product and listing/rule CSVs into a separate store, then compare two modeled changes and export Markdown/JSON. The price-floor example is synthetic; no live feed sync. Code → https://github.com/koztechie/cascade
```

---

## 4. Правила (крок 56 — читати ДО публікації)

- **Одна** публікація. Без спаму, без повторів, без vote-циклів.
- **⚠️ Devpost ToS:** жодної **автоматизації** голосування (manual *or*
  automated) і жодної **компенсації** виборцям, навіть неявної («ти мені — я тобі») → ризик **дискваліфікації**. Організатори самі заохочують поширення в соцмережах → **одна чесна публікація = безпечно**.
- Посилання на подачу: `https://devpost.com/software/cascade-kys6m8`
  (публічна з 27.11; голосування до **16.12**).
- **Від першої особи**, без натяку на схвалення Neo4j нашого проєкту
  (правила §8 про бренд).
- Не згадувати імен суддівської панелі (рішення **V1**).

---

## 5. Звірка чисел (перечитати перед публікацією)

| Твердження | Де перевірено |
| --- | --- |
| 1.1 MB · 1,667 nodes · 3,735 relationships | README, `make check-claims` ✓ |
| twelve gates · `== verify: OK ==` | `scripts/verify.sh` (12 markers), local run 05.12 exit 0 |
| six MCP tools: five observational + simulation | live `tools/list` and `make check-claims` |
| source unchanged after simulation | `tests/test_simulation.py`, SHA-256 before/after |
| offline viewer; optional local UI | `viewer.html` opens as a file; `make simulate-ui` binds only to `127.0.0.1` |

---

## 6. Попередні варіанти постів (28.11; до change simulation)

> Не копіювати як актуальний анонс: вони описують лише статичний viewer і
> старий 27 November відеознімок. Перед поширенням переписати під нову
> функцію та повторно перевірити публічні сторінки й посилання.

Лічильник звірено під X: **кожен URL рахується як 23 символи**. Обидва варіанти
пройшли §4 вище: одна публікація, без автоматизації й компенсацій, без імен
суддів, без натяку на схвалення Neo4j, посилання на подачу живе
(публічна з 27.11, голосування до 16.12).

**Варіант A — один твіт (222/280 за правилом 23 символи на URL):**

```
Connected context for a discontinued product; modeled direct impacts in a separate report. Cascade: 1.1 MB, no server/signup. Demo → https://youtu.be/EuO9WT4_lPc · Code → https://github.com/koztechie/cascade · Vote → https://devpost.com/software/cascade-kys6m8
```

**Варіант B — тред із трьох (кожен у межах 280):**

```
1/ What is connected to a product we stop selling? A spreadsheet says "ask around". Cascade shows the bounded graph neighbourhood; a separate report identifies modeled direct impacts. Public voting runs to Dec 16 → https://devpost.com/software/cascade-kys6m8
```

```
2/ The bounded BFS for PU-1004 returns 1,158 distinct nodes and 2,753 relationships within four hops — connected context, not a consequence count. Separately, `make report` classifies 2 live listings as offline within the model; the linked page is `CONTEXT` under its stored policy. One 1.1 MB file; no server or signup. 1:30 demo → https://youtu.be/EuO9WT4_lPc
```

```
3/ Solo Relate hackathon entry: graph context plus a separate report of modeled direct impacts. Write-up → https://dev.to/koztechie/i-stopped-guessing-what-a-product-change-breaks-and-answered-it-with-one-cypher-question-1j5i · Code → https://github.com/koztechie/cascade
```

**Зображення (одне до поста):** `docs/devto-cover.png` (**1000×420**, той самий
візуал, що й у статті); альтернатива — `video/viewer.gif` (720×406, 1.71 МБ).

**Порядок дій:** обрати A *або* B → вставити текст → прикріпити одне зображення
→ перевірити лічильник у полі (має бути ≥0) → **Опублікувати** → скопіювати
лінк поста і дописати його під крок 56 у `PLAN64.md` (там крок закриється).
