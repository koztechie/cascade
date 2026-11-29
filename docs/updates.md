# Публічні правки після публікації — механізм (правило від 29.11.2026)

**Правило автора (діє для всіх майбутніх хакатонів):** правки вже
опублікованих текстів НЕ вносити тихим редагуванням. Натомість:

1. **Devpost** — функція проєкту **«Post an update»** (оновлення в стрічці
   проєкту; бачать ті, хто стежить за проєктом).
2. **dev.to** — **UPD-блок у КІНЦЬ статті** з датою й часом.

Джерело: відповідь автора 29.11.2026; записано в досьє (§12, Conditions).
Самі тексти правок — нижче, копі-паст. Дата/час у UPD — момент дописування:
якщо постиш пізніше за час у шаблоні — онови його.

---

## 1. Devpost — текст оновлення (копі-паст у «Post an update»)

**Title:** `What "476" means: direct breakage vs the four-hop neighbourhood`

**Body:**

```
A clarification on the headline number, in the project's own vocabulary.

The one-line verdict is the direct breakage — for PU-1004: 2 listings offline, 1 page deadened, 1 feed contract broken. That is what stopping the sale actually breaks.

The 476 figure is the bounded four-hop neighbourhood: every Listing, Page, Rule, Campaign, Segment and Feed reachable from the product. Measured on the shipped store: 381 listings (379 of them belong to other products sharing the category) plus 95 shared objects. That layer is context, not breakage — the MCP tool says so in its own label: "direct = real breakage; neighbourhood = context, not breakage".

Reachability is not causality: two products in one category do not break each other's listings — a path proves the link, not the damage. The same limit applies to the slogan used in the demo: a score is a claim; a path is a claim with evidence. The full breakdown lives in docs/limitations.md ("Reachability is not causality"); the query is queries/01_blast_radius.cypher.
```

---

## 2. dev.to — UPD-блок (дописати в КІНЦЬ статті, після всього тексту)

```
**UPD — 29 November 2026, 13:35 (Kyiv):** One clarification on "476 rows": each row is an object reachable from the discontinued product within four hops — the neighbourhood, not a proven causal consequence. On the shipped store, 379 of those rows are listings of other products in the same category; PU-1004's own direct breakage is the verdict above — 2 listings, 1 page, 1 feed contract. The MCP tool labels the layers itself: *"direct = real breakage; neighbourhood = context, not breakage."* Reachability is not causality — presence at four hops is not proof of breakage, and the path in the demo proves the connection, not the damage: **a score is a claim; a path is a claim with evidence.** Full breakdown: docs/limitations.md, section "Reachability is not causality".
```

---

## 3. Що вже виправлено в репо (29.11.2026, без тихого правлення публічного)

- `README.md` — прибрано узагальнення «every answer arrives as a path» /
  «every why-question answers with a path»: тепер proof-питання (02) і
  bounding-сусідство (01) описані окремо, з підписом шарів;
- `docs/limitations.md` — новий розділ **«Reachability is not causality»**
  з повним розкладом 476 = 381 (379 чужих + 2 свої) + 95 спільних.
