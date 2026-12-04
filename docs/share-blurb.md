# Share blurb — готовий текст для поширення (D55 · крок 32)

**Призначення:** копі-паст для **однієї** чесної публікації (крок 56) і для статті dev.to (крок 55). Усе звірено з README і з відео — нічого не вигадувати й не переписувати на льоту.

---

## 1. Теглайн (94 символи — ліміт заголовка 140)

```
One Cypher query shows connected context; a separate report identifies modeled direct impacts.
```

Той самий рядок, що в `README.md` і полі *Elevator pitch* на Devpost. Якщо змінюється, синхронізувати ці локальні копії; зовнішні сторінки оновлювати вручну.

---

## 2. Готовий абзац для поширення (~80 слів)

```
What is connected to a discontinued product? Query 01 shows the bounded neighbourhood; `make report` separately identifies modeled direct impacts. A path shows a connection, not a verdict. Cascade runs on Relate as one 1.1 MB file: 1,667 nodes, 3,735 relationships, no server, no signup. It includes an offline browser viewer, eleven self-grading gates (`make verify`) and five read-only MCP tools for agents. Demo, 1:30 (submitted 27 November snapshot) → https://youtu.be/EuO9WT4_lPc · Code → https://github.com/koztechie/cascade
```

---

## 3. Короткий варіант (для соцмереж, ≤280 символів)

```
"What is connected to this product?" — one Cypher query shows graph context; a separate report identifies modeled direct impacts. Cascade runs on Relate as one 1.1 MB file: no server, no signup, offline viewer + 5 read-only MCP tools. 1:30 demo → https://youtu.be/EuO9WT4_lPc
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
| eleven gates · `== verify: OK ==` | `scripts/verify.sh` (11 маркерів), прогін 27.11 exit 0 |
| five read-only MCP tools | `tools/list` живого сервера (`make check-claims`) |
| Demo 1:30 | YouTube `EuO9WT4_lPc`, `duration=90` |
| offline viewer, no server, no signup | `viewer.html` у репо, відкривається файлом |

---

## 6. Готові пости для кроку 56 (додано 28.11) — копі-паст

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
2/ Query 01 returns 476 4-hop neighbourhood rows — context, not a consequence count. For PU-1004, `make report` classifies 2 live listings as offline within the model, classifies the linked page as `CONTEXT` because its stored policy retains it, and shows the attached feed mapping as context—not a proven violation. Missing or unsupported page policies need review. One 1.1 MB file; no server or signup. 1:30 demo → https://youtu.be/EuO9WT4_lPc
```

```
3/ Solo Relate hackathon entry: graph context plus a separate report of modeled direct impacts. Write-up → https://dev.to/koztechie/i-stopped-guessing-what-a-product-change-breaks-and-answered-it-with-one-cypher-question-1j5i · Code → https://github.com/koztechie/cascade
```

**Зображення (одне до поста):** `docs/devto-cover.png` (**1000×420**, той самий
візуал, що й у статті); альтернатива — `video/viewer.gif` (720×406, 1.71 МБ).

**Порядок дій:** обрати A *або* B → вставити текст → прикріпити одне зображення
→ перевірити лічильник у полі (має бути ≥0) → **Опублікувати** → скопіювати
лінк поста і дописати його під крок 56 у `PLAN64.md` (там крок закриється).
