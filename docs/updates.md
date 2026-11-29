# Публічні правки після публікації — механізм, статус і готові тексти

**Правило автора (діє для всіх майбутніх хакатонів):** правки вже
опублікованих текстів НЕ вносити тихим редагуванням:

1. **Devpost** — лише **новий** «Post an update»; раніше опубліковані
   оновлення **редагувати не можна** (підтверджено автором 29.11).
2. **dev.to** — **UPD-блок у кінці статті** з датою й часом; наявний UPD
   можна доповнити в редакторі поста (це не переписування статті).

Джерело правила: відповідь автора 29.11.2026; досьє §12.

## Стан (перевірено по живих сторінках 29.11)

| Площина | Що висить | Дата публікації |
| --- | --- | --- |
| Devpost, оновлення **#1** | «A clarification on the headline number…» (476 = сусідство; вердикт = прямий вплив) | Nov 29, 2026, 06:43 AM EST |
| dev.to, **UPD #1** | «One clarification on "476 rows"…» у кінці статті | 29.11.2026, 13:35 (Kyiv) |
| Обидва | **без речення про гасло** — `score is a claim` відсутній у текстах (звірено) | — |

Отже, лишилось донести **одне речення про межу гасла** — тексти нижче.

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

## 3. Що вже виправлено в репо (29.11.2026)

- `README.md` (2 місця): гасло → **«A score is a claim. A path is a claim
  with evidence.»**; прибрано «consequence is proven, not asserted»;
- `docs/limitations.md`: розділ **«Reachability is not causality»**
  (476 = 381 лістинг, з них **379 чужих** + 2 свої, + 95 спільних об'єктів);
- `PLAN64`, крок 59: блок **«Якщо запитають про причинність»** — дослівна
  30-секундна відповідь суддям;
- **не редагується:** твіт 28.11 («one path as proof» — одна публікація) і
  субтитр відео 0:23 (заморожене) — пояснюються блоком кроку 59.
