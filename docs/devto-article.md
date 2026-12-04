# dev.to article — local working copy and correction draft

**Стан:** read-only перевірка 04.12.2026 підтвердила опубліковані UPD #1–#3. Це локальна копія з виправленим основним текстом і чернеткою UPD #4; публічний основний текст і UPD #3 досі містять старий опис наслідку для сторінки.
**Для ручного оновлення:** після появи змін у GitHub додати UPD #4 наприкінці статті, вказавши фактичний час публікації за Києвом. Зовнішній текст цією роботою не змінювався.

**Теги (dev.to обмежує4):** `graphdatabase` · `cypher` · `neo4j` · `ai` (запасні: `mcp`, `llm`, `agents`)

**Локальні зображення для виправленої копії:** посилання ведуть у цей репозиторій; сам dev.to-пост не змінювався:
1. `video/devpost-question.png` → **після вступного абзацу** про розпорошений контекст змін (одразу перед *«Why a spreadsheet cannot answer it.»*);
2. `docs/fig-sql.png` → **після абзацу «Why a spreadsheet cannot answer it.»** (закінчується *«…one variable-length pattern.»*);
3. `video/devpost-viewer.png` → **після абзацу** *«The store holds **1,667 nodes and 3,735 relationships** …»* (закінчується *«…modeled direct impacts.»*);
4. `docs/fig-verdict.png` → **після абзацу «The neighbourhood query returns rows, not a consequence count.»**;
5. `docs/fig-agent.png` → **після абзацу «For agents, not just for people.»** (закінчується *«…including yours.»*);
6. `docs/fig-verify.png` → **після абзацу «What keeps it honest.»** (закінчується *«…rather than typed in.»*);
7. `video/viewer.gif` → **після абзацу** *«Then open `viewer.html` — …»* (тобто між ним і *«**Where this was written.**»*).
**Джерела1–6:** реальні кадри демовідео. Для нового локального тексту використовуються виправлені `video/devpost-question.png` і `video/devpost-viewer.png`; старі `docs/fig-question.png` і `docs/fig-viewer.png` не перезаписуються, бо їхні raw GitHub URL уже вбудовані в публічну статтю. **Свідомо НЕ ввійшли:** старий `02-scale.png` (підписував рядки як consequences; виправлена версія — `video/devpost-scale.png`) · `08-close.png` (дублює обкладинку). У частині від *«Where this was written.»* і до кінця картинок **немає — навмисно** (особистий текст лишається текстом).

---

## Екзистенційні елементи (додано 28.11) — джерела й межі

**Що увійшло в абзац «Where this was written» (усе — правдиве):**
- **Київ, ніч, перший коміт `6139b57` о 00:10**, **42 з 140 комітів** за перший день — звірено з git;
- сірий листопадовий дощ, **«без пальм»** — твої власні фрази з листування (*«Palm trees don't grow in Kyiv»*, *«the sky is always gray and cloudy»*);
- **нічні тривоги** як фон і привітання *«мирного неба»* — з твоїх задокументованих висловлювань (досьє, розділ здоров'я/контекст) + загальновідомий контекст;
- **статус із твоєї власної заяви** — `zayava_BPD_2026-11-26.html`: **внутрішньо переміщена особа** + **особа з інвалідністю III групи** + війна як реальність («ризики під час пересування містом») → спочатку в чернетці було *internally displaced person with a third-group disability*, **але при публікації 28.11 автор сам прибрав «internally displaced»** — у живому тексті: **a person with a third-group disability**; **без адреси, паспорта, телефону, e-mail, номера справи та деталей ТЦК/поліції**;
- **тіло й машина** — *«епізодичні спазми, слабкість, біль від погоди»* (досьє) і **старий компʼютер, що обмежує працю** (твоє формулювання 20.11) → *walking is hard* / *old enough to refuse heavy loads*;
- **госпіталізація** — твоє власне повідомлення в чаті *«Інна»* (**25.11, 10:14**: *«Привіт! В лікарні»*) + досьє (курс вдень-госпіталю, виписка 25.11) → речення *«There were hospital visits of my own in the middle of this build»*. **Без батька, без діагнозів, без ліків.**
- **повітряні тривоги, що переносять ранок** — з `TG/files/План.md` (твій власний операційний план від 22.11: *«загрозлива обстановка/тривога — виходити з запасом часу»*) → речення *«An air-raid alert moves a morning, a commute, a night's sleep»*. **З того самого плану НЕ взято:** ліки й дози, номер справи `К-3719/108`, бюджет/цінни сигарет, ім'я клієнта, прийоми в лікарів, статус ТЦК — усе це залишилось поза публікацією.
- **ставки** — твої датовані формулювання (досьє, 20.11 і 22.11): зламаний компʼютер сильно обмежує працю, а приз хакатону — **реальний шлях його замінити** → речення *«a real route out, not a fantasy»* і *«I did not enter to be voted for»* (**§9**: без жодних закликів голосувати чи «просити бали»).
- **два дослівні цитування твого власного ПУБЛІЧНОГО тексту** — твій артикл на dev.to *«One person, one project, one month: Building Svitlogics from Kyiv»* (12.07.2025): *«Because of my health, office life is impossible for me. So my home became my studio»* і *«a city that has learned to live by the sound of sirens»* → **звірив дослівно з оригіналом** (завантажив сторінку, `curl` 96 КБ) ✓; це твої власні раніше опубліковані слова, тож §9/§11 їх не зачіпають.

**Свідомо НЕ ввійшло:**
- **Чуже приватне** — тека `Тимчасове/TG` (перевірено **сім разів**, тека оновлювалась щоразу: чати *«Victoria»* → *«Лєна»* → *«Віка»* → *«Олександр»* → *«Інна»* → *«Ксюша»* (3 повідомлення, останній стан 14:55 — теки `files/` і `stickers/` зникли); **21 фото** — побут, київський двір, цінові таблиці, рамкова ПОДЯКА, стікер; голосове 51 с розпізнане **локально**, нікуди не відправлялось). Скан ключових слів: **війна 0 · інвалідність 0** у всьому; два збіги «втома» виявились підрядком слова *автоматично/автоматом*. Чужі обставини («difficult week», «new computer для кожного з нас», тиск «Розетки», **госпіталізація батька**) — **сторонні дані** (правила §11) → не публікуються.
- **Клінічні/юридичні деталі** — діагнози, ліки, паспорт/адреса/телефон, номер справи, обставини ТЦК і поліції, стосунки, гроші, чужі імена — **навіть попри наявність у досьє і в тій самій заяві**: публікації вони не потрібні, а ризик (незворотність публікації + активна юридична справа) великий.

**⚠️ Перед публікацією (4–5.12) — перечитай абзац сам:** це твоє життя, формулювання стиснуті мною. **Статус ВПО та III групу вже вкладено** — якщо хочеш прибрати, змінити чи додати власне речення (дослівно) — скажи, підправлю до публікації.

---

## Заголовок (варіанти)

1. **I stopped guessing what a product change touches — and modeled direct impacts separately**
2. Connected context for an e-commerce change, with modeled impacts in a separate report
3. What is connected to a product we stop selling? A graph view in 200 ms

## Текст статті

E-commerce changes can involve product feeds, marketplace listings, price rules, campaigns, landing pages and CRM segments. The relevant context is scattered across spreadsheets and tribal knowledge, so teams have to piece it together by hand.

![The question in business words: We are discontinuing PU-1004 — what breaks? The graph shows connected context; the direct-impact report is separate.](https://raw.githubusercontent.com/koztechie/cascade/main/video/devpost-question.png)

**Why a spreadsheet cannot answer it.** The question is not "where did I write this down", it is "what is connected to this". A vector store finds text that *looks like* the question; it does not show the stored relationships, which have to be traversed: listing → marketplace → feed → category contract. A path shows connectivity, not that a distant object will break or why an external marketplace rejected a listing; the separate `make report` applies the modeled direct-impact rules. In SQL, the neighbourhood query is **ten tables** and a recursive CTE; in a graph, it is one variable-length pattern.

![The same question twice: ten tables plus a recursive CTE in SQL, one variable-length pattern in Cypher](https://raw.githubusercontent.com/koztechie/cascade/main/docs/fig-sql.png)

**What I built: Cascade.** A change-impact graph for e-commerce operations, running on Relate as a **single file** — `store/catalog.rl`, 1.1 MB, committed to the repository. No server, no signup, no directory to reconcile: the whole interface is one command.

The store holds **1,667 nodes and 3,735 relationships** over a synthetic 600-product catalog (seed 42, generator included, deliberate defects planted so they can be asserted rather than assumed). Seven query views inspect connected and operational context: what is connected to a product, which rejected listings match a missing-required-field contract on their marketplace route, what is invisible right now, what a category merge touches (an inventory, not a simulation), which active/pending products match a missing-field contract in the synthetic next-sync risk set (actual sync eligibility is not modeled), whether a promo is in force, and which field backfill would clear the most modeled required-field contract violations. The remediation query ranks current synthetic matches; it changes no data and does not predict or prevent marketplace rejections. `make report` separately summarizes modeled direct impacts. The `required` GTIN mappings are synthetic fixtures, not live marketplace policy; the graph does not model conditional GTIN eligibility or exemptions.

![viewer.html after a real click: 130 nodes and 142 relationships, showing connected context](https://raw.githubusercontent.com/koztechie/cascade/main/video/devpost-viewer.png)

**The neighbourhood query returns rows, not a consequence count.** Query `01` returns **476 rows** in about **0.2 s** on a 2013 laptop without AVX2. Each row contains an impact type, selected display value and minimum hop count for a result group; query `01` does not return matched paths or consistently expose a stable node ID. So 476 is neither a verified count of unique entities nor a consequence count. For `PU-1004`, `make report` marks 2 live listings `CONFIRMED` only under its model rule, not as verified marketplace outcomes; classifies the linked product page as `CONTEXT` because its stored lifecycle policy retains it after discontinuation; and shows the attached category feed mapping as `CONTEXT`, not an assessed contract violation. Pages with a missing or unsupported lifecycle policy need `REVIEW`.

![make report opens with a one-line verdict you can paste into a ticket](https://raw.githubusercontent.com/koztechie/cascade/main/docs/fig-verdict.png)

**For agents, not just for people.** The store serves MCP over stdio with five read-only tools — `read_cypher`, `get_schema`, `blast_radius`, `rejection_causes`, `remediation` — so an agent can inspect connected context and the relationships behind it. The server refuses every write: it cannot delete anyone's graph, including yours.

![The MCP server over stdio: five read-only tools returning connected context and inspectable relationships](https://raw.githubusercontent.com/koztechie/cascade/main/docs/fig-agent.png)

**What keeps it honest.** `make verify` runs **eleven gates** end to end from a fresh clone in about **14 seconds**: committed store first, seven query results, the MCP surface with CLI/MCP parity, baseline counts, an injection test and a determinism check. `make golden` freezes demo, report and verify output byte for byte, CI re-runs all of it on every push, and every number in the README is checked against the store rather than typed in.

![make verify grades itself: eleven gates over queries, MCP, baselines and determinism — verify: OK](https://raw.githubusercontent.com/koztechie/cascade/main/docs/fig-verify.png)

**What it is not.** No vector or hybrid retrieval, no live integrations, no production data — the catalog is synthetic and disclosed as such, because publishing a real one is not an option. Blast radius stops at four hops, and absence of impact is not proof of safety.

**Try it in sixty seconds:**

```bash
curl -sSfL https://relatedb.ai/install.sh | bash   # one binary
git clone https://github.com/koztechie/cascade.git
cd cascade && make verify                          # == verify: OK ==
```

Then open `viewer.html` — the connected neighbourhood is already built, offline, no query written — or give the repo to your agent through `.mcp.json`.

![The offline viewer in motion: click a node to inspect its connected neighbourhood, no query written](https://raw.githubusercontent.com/koztechie/cascade/main/video/viewer.gif)

**Where this was written.** Kyiv, after midnight — the first commit in this repository is stamped **00:10**, and the day it was born carries **42 of its 140 commits**. November here supplies the framing for free: gray sky, rain, no palm trees, and nights that are not always quiet — which is why people here greet each other with *«мирного неба»*: a peaceful sky. An air-raid alert moves a morning, a commute, a night's sleep; you learn to plan the work around the sky rather than the clock.

I write this as a **person with a third-group disability**, on a machine old enough to refuse heavy loads, on days when walking is hard. None of that is a plea — it is the reason the tool asks as little as possible of whatever it runs on: **one file, no server, eleven gates in fourteen seconds, no cloud to depend on.** When the week around you is already unpredictable, knowing **exactly** what your next change touches stops being optimisation and becomes a small, readable piece of control.

**The week did not pause for it.** There were hospital visits of my own in the middle of this build, which is a second reason it had to stay small: small enough to finish on the days that are not good, and honest enough to trust on the ones that are.

**Most of this was written where I write everything else.** In my own earlier words: *«Because of my health, office life is impossible for me. So my home became my studio»* — in *«a city that has learned to live by the sound of sirens»*. So the answer here is built for exactly that studio: no server, no account, a graph in one file you can open locally, and a check you can run in fourteen seconds when the night is already long.

**Why this entry exists at all.** The machine I build on is failing, and it is the machine everything else in my life runs through — a new one is a real route out, not a fantasy. I did not enter to be voted for; I entered to show that a small, honest, verifiable answer is what careful work looks like when the tools are scarce.

**Links**

- Code: https://github.com/koztechie/cascade
- Demo, 1:30 with voice and subtitles: https://youtu.be/EuO9WT4_lPc
- Submission page: https://devpost.com/software/cascade-kys6m8

---

*Built with AI assistance under the owner's direction — design, code, tests and docs — while no AI runs at runtime: every answer is deterministic Cypher against the store. The narration voice in the demo video is AI-generated (Kokoro-82M, Apache-2.0), generated locally. Enter published as part of the Relate by Neo4j Hackathon.*

---

**UPD #3 — 4 December 2026, 14:00 (Kyiv):** One more correction to my earlier copy: query 01 returns 476 rows for PU-1004's bounded four-hop neighbourhood, not a count of consequences or a verified count of unique entities. Each row groups an impact type, selected display value and minimum hop count; the query does not return matched paths or consistently expose stable node IDs. Reachability is context, not proof of downstream impact. I also described the linked product page as deadened and an attached feed contract as broken; neither outcome is modeled. The report marks 2 live listings `CONFIRMED` only under its model rule, not as externally verified outcomes; the linked page is `REVIEW` because lifecycle policy is not modeled; and the attached feed mapping is `CONTEXT`, not an assessed violation. The five model-scoped statuses are `CONFIRMED` (rule matched, not external proof), `CONDITIONAL` (depends on a named condition), `REVIEW` (needs validation), `CONTEXT` (related evidence, not an impact) and `UNKNOWN` (insufficient evidence, not proof of safety). In this example only `CONFIRMED`, `REVIEW` and `CONTEXT` are assigned. Full breakdown: [https://github.com/koztechie/cascade/blob/main/docs/limitations.md](https://github.com/koztechie/cascade/blob/main/docs/limitations.md) ("Reachability is not causality").

**UPD #4 — 4 December 2026, __:__ (Kyiv):** A clarification about the feed-field rules and remediation count: `Mapping.required` (including the GTIN mappings) is synthetic fixture data, not a statement of live marketplace policy. The generator marks GTIN required for every Google Merchant Center demo category and for Audio, Wearables, Skincare and Haircare in Meta Catalog. The graph has no product/category-specific GTIN eligibility or exemption conditions, so it cannot say whether a real product must have a GTIN.

Queries `05` and `07` include active/pending products and exclude discontinued products, which the generator fully delists. In this fixture, 47 products lack `gtin`; 6 are discontinued, leaving 41 products and 59 current product/feed-mapping matches under those synthetic rules. A `gtin` backfill would clear these modeled required-field contract violations; query `07` does not apply a backfill, simulate a sync, or predict or prevent marketplace rejections. Actual feed schedules and per-product sync eligibility are not modeled. Query `02` follows each rejected listing's modeled marketplace to its feed route and category mapping; 8 of 44 rejected listings match the synthetic condition. These are not rejection diagnoses—the graph has no marketplace rejection diagnostics. Filling a field also does not re-approve an already-rejected listing; it still needs resubmission.

Product pages now carry a synthetic lifecycle policy: PU-1004's `retain_after_discontinuation` policy classifies its page as `CONTEXT`; an unpublish policy is `CONFIRMED` only within the model; and a missing or unsupported policy needs `REVIEW`. These are not verified HTTP outcomes. The current store has 1,667 nodes and 3,735 relationships. Details: https://github.com/koztechie/cascade/blob/main/queries/02_rejected_root_cause.cypher · https://github.com/koztechie/cascade/blob/main/queries/05_rejection_risk.cypher · https://github.com/koztechie/cascade/blob/main/queries/07_remediation.cypher · https://github.com/koztechie/cascade/blob/main/docs/limitations.md
