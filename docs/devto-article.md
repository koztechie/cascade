# dev.to article — local working copy and correction draft

**Стан:** поточний read-only fetch підтвердив опублікований UPD #4 як останній. UPD #5 і UPD #6 нижче — локальні сукупні чернетки (CSV import, порівняння, independent benchmark, виправлення старих тверджень; потім нове відео й нова обкладинка); жоден не опублікований. Основний текст і попередні UPD не переписувати тихо. Перед публікацією повторно звірити сторінку та вписати фактичний час за Києвом.
- **Для ручного оновлення:** після push додати UPD #5 і UPD #6 у кінець статті (у цьому порядку); не редагувати попередні блоки.

**Теги (dev.to обмежує4):** `graphdatabase` · `cypher` · `neo4j` · `ai` (запасні: `mcp`, `llm`, `agents`)

**Локальні зображення для виправленої копії:** посилання ведуть у цей репозиторій; сам dev.to-пост не змінювався:
1. `video/devpost-question.png` → **після вступного абзацу** про розпорошений контекст змін (одразу перед *«Why a graph helps.»*);
2. `video/devpost-viewer.png` → **після абзацу** *«The current repository contains **1,667 nodes and 3,735 relationships** …»* (закінчується *«…eligibility or exemptions.»*);
3. `docs/fig-verdict.png` → **після абзацу «The neighbourhood query returns rows, not a consequence count.»**;
4. `docs/fig-agent.png` → **після абзацу «For agents, not just for people.»** (закінчується *«…including yours.»*);
5. `docs/fig-verify.png` → **після абзацу «What keeps it honest.»**;
6. `video/viewer.gif` → **після абзацу** *«Then open `viewer.html` — …»* (тобто між ним і *«**Where this was written.**»*).
**Зображення 1–5:** реальні кадри демовідео. Для нового локального тексту використовуються виправлені `video/devpost-question.png` і `video/devpost-viewer.png`; старі `docs/fig-question.png` і `docs/fig-viewer.png` не перезаписуються, бо їхні raw GitHub URL уже вбудовані в публічну статтю. **Свідомо НЕ ввійшли:** `docs/fig-sql.png` — його неперевірене порівняння з SQL не використовується; старий `02-scale.png` (підписував рядки як наслідки; виправлена версія — `video/devpost-scale.png`) · `08-close.png` (дублює обкладинку). У частині від *«Where this was written.»* і до кінця картинок **немає — навмисно** (особистий текст лишається текстом).

---

## Заголовок (варіанти)

1. **I stopped guessing what a product change touches — and modeled direct impacts separately**
2. Connected context for an e-commerce change, with modeled impacts in a separate report
3. What is connected to a product we stop selling? A graph view in 200 ms

## Текст статті

E-commerce changes can involve product feeds, marketplace listings, price rules, campaigns, landing pages and CRM segments. The relevant context is scattered across spreadsheets and tribal knowledge, so teams have to piece it together by hand.

![The question in business words: We are discontinuing PU-1004 — what breaks? The graph shows connected context; the direct-impact report is separate.](https://raw.githubusercontent.com/koztechie/cascade/main/video/devpost-question.png)

**Why a graph helps.** The question is not just "where did I write this down", but "what is connected to this". A graph query makes stored relationships inspectable: listing → marketplace → feed → category mapping. That path shows connectivity, not that a distant object will break or why an external marketplace rejected a listing. A separate `make report` applies the model's direct-impact rules.

**What I built: Cascade.** A graph for inspecting e-commerce context and modeled direct impacts, running on Relate as a **single file** — `store/catalog.rl`, 1.1 MB, committed to the repository. No server or signup is required.

The current repository contains **1,667 nodes and 3,735 relationships** over a synthetic 600-product catalog (seed 42, generator included, deliberate defects planted so they can be asserted rather than assumed). The submitted 27 November video snapshot had 3,730 relationships. Seven query views inspect connected context, marketplace-scoped synthetic contract matches, missing links, category-merge inventory, a synthetic next-sync risk set, promo dates, and modeled contract violations a backfill would clear. They do not all predict outcomes: the merge query is an inventory, actual feed-sync eligibility is not modeled, and remediation does not predict marketplace rejections. The `required` GTIN mappings are synthetic fixtures, not live marketplace policy; the graph does not model conditional GTIN eligibility or exemptions.

![viewer.html after a real click: 130 nodes and 142 relationships, showing connected context](https://raw.githubusercontent.com/koztechie/cascade/main/video/devpost-viewer.png)

**The neighbourhood query returns rows, not a consequence count.** Query `01` returns **478 rows** for a bounded four-hop neighbourhood. Each row groups an impact type, selected display value and minimum hop count; the query does not return a matched path for each row or consistently expose a stable node ID. So 478 is neither a verified count of unique entities nor a consequence count. For `PU-1004`, `make report` classifies 2 live listings as `CONFIRMED` only under its model rule, the linked page as `CONTEXT` because the stored lifecycle policy retains it after discontinuation, and the attached feed mapping as context—not an assessed violation.

![make report opens with a one-line verdict you can paste into a ticket](https://raw.githubusercontent.com/koztechie/cascade/main/docs/fig-verdict.png)

**For agents, not just for people.** The store serves MCP over stdio with five read-only tools — `read_cypher`, `get_schema`, `blast_radius`, `rejection_causes`, `remediation` — so an agent can inspect connected context and the relationships behind it. The server refuses every write: it cannot delete anyone's graph, including yours.

![The MCP server over stdio: five read-only tools returning connected context and inspectable relationships](https://raw.githubusercontent.com/koztechie/cascade/main/docs/fig-agent.png)

**What keeps it honest.** `make verify` checks the committed store read-only, then runs **twelve gates** against a generated store in a disposable temporary directory. It covers query results, MCP/CLI parity, read-only mutation probes, simulation rollback and CSV-import checks; failures are not automatically retried. `make golden` checks demo, report and verify output byte for byte, and CI runs the checks on pushes and pull requests.

![Historical screenshot from the earlier 11-gate verifier; the current make verify runs twelve gates](https://raw.githubusercontent.com/koztechie/cascade/main/docs/fig-verify.png)

**What it is not.** No vector or hybrid retrieval, no live integrations, no production data — the catalog is synthetic and disclosed as such, because publishing a real one is not an option. Blast radius stops at four hops, and absence of impact is not proof of safety.

**Try it:**

```bash
git clone https://github.com/koztechie/cascade.git
cd cascade && make verify                          # == verify: OK ==
```

Requires Python 3.9+, GNU Make, Bash and Git; some Linux distributions also
need `python3-venv`. On first run, `make verify` installs the pinned
`relate_db` client into `.venv`; no separate Relate executable is required.
It checks the committed store read-only and runs the gates against a
disposable generated store, leaving `store/catalog.rl` untouched.

Then open `viewer.html` — the connected neighbourhood is already built, offline, no query written — or give the repo to your agent through `.mcp.json`.

![The offline viewer in motion: click a node to inspect its connected neighbourhood, no query written](https://raw.githubusercontent.com/koztechie/cascade/main/video/viewer.gif)

**Where this was written.** Kyiv, after midnight — the first commit in this repository is stamped **00:10**, and the day it was born carries **42 of its 140 commits**. November here supplies the framing for free: gray sky, rain, no palm trees, and nights that are not always quiet — which is why people here greet each other with *«мирного неба»*: a peaceful sky. An air-raid alert moves a morning, a commute, a night's sleep; you learn to plan the work around the sky rather than the clock.

I write this as a **person with a third-group disability**, on a machine old enough to refuse heavy loads, on days when walking is hard. None of that is a plea — it is the reason the tool asks as little as possible of whatever it runs on: **one file, no server, twelve reproducible gates, no cloud to depend on.** The screenshot above is from an earlier eleven-gate run. When the week around you is already unpredictable, knowing **exactly** what your next change touches stops being optimisation and becomes a small, readable piece of control.

**The week did not pause for it.** There were hospital visits of my own in the middle of this build, which is a second reason it had to stay small: small enough to finish on the days that are not good, and honest enough to trust on the ones that are.

**Most of this was written where I write everything else.** In my own earlier words: *«Because of my health, office life is impossible for me. So my home became my studio»* — in *«a city that has learned to live by the sound of sirens»*. So the answer here is built for exactly that studio: no server, no account, a graph in one file you can open locally, and a reproducible check you can run when the night is already long.

**Why this entry exists at all.** The machine I build on is failing, and it is the machine everything else in my life runs through — a new one is a real route out, not a fantasy. I did not enter to be voted for; I entered to show that a small, honest, verifiable answer is what careful work looks like when the tools are scarce.

**Links**

- Code: https://github.com/koztechie/cascade
- Demo, 1:30 with voice and subtitles: https://youtu.be/EuO9WT4_lPc
- Submission page: https://devpost.com/software/cascade-kys6m8

---

*Built with AI assistance under the owner's direction — design, code, tests and docs — while no AI runs at runtime: every answer is deterministic Cypher against the store. The narration voice in the demo video is AI-generated (Kokoro-82M, Apache-2.0), generated locally. Enter published as part of the Relate by Neo4j Hackathon.*

---

**UPD #3 — 4 December 2026, 14:00 (Kyiv):** One more correction to my earlier copy: query 01 returns 478 rows for PU-1004's bounded four-hop neighbourhood, not a count of consequences or a verified count of unique entities. Each row groups an impact type, selected display value and minimum hop count; the query does not return matched paths or consistently expose stable node IDs. Reachability is context, not proof of downstream impact. I also described the linked product page as deadened and an attached feed contract as broken; neither outcome is modeled. The report marks 2 live listings `CONFIRMED` only under its model rule, not as externally verified outcomes; the linked page is `REVIEW` because lifecycle policy is not modeled; and the attached feed mapping is `CONTEXT`, not an assessed violation. The five model-scoped statuses are `CONFIRMED` (rule matched, not external proof), `CONDITIONAL` (depends on a named condition), `REVIEW` (needs validation), `CONTEXT` (related evidence, not an impact) and `UNKNOWN` (insufficient evidence, not proof of safety). In this example only `CONFIRMED`, `REVIEW` and `CONTEXT` are assigned. Full breakdown: [https://github.com/koztechie/cascade/blob/main/docs/limitations.md](https://github.com/koztechie/cascade/blob/main/docs/limitations.md) ("Reachability is not causality").

**UPD #4 — 5 December 2026, 10:27 (Kyiv):** A clarification about Cascade's synthetic feed rules, remediation count and category-merge query: `Mapping.required` (including the GTIN mappings) is synthetic fixture data, not a statement of live marketplace policy. The generator marks GTIN required for every Google Merchant Center demo category and for Audio, Wearables, Skincare and Haircare in Meta Catalog. The graph has no product/category-specific GTIN eligibility or exemption conditions, so it cannot say whether a real product must have a GTIN.

Queries `05` and `07` include active/pending products and exclude discontinued products, which the generator fully delists. In this fixture, 47 products lack `gtin`; 6 are discontinued, leaving 41 products in the modeled set. Query `07` counts 59 current product × feed-mapping matches with a missing required field. A backfill would clear these modeled contract violations under the synthetic rules; the query does not apply a fix, simulate a sync, or predict or prevent marketplace rejections. Actual feed schedules and per-product sync eligibility are not modeled.

Query `02` follows each rejected listing's modeled marketplace to its feed route and category mapping; 8 of 44 rejected listings match the synthetic condition. These are not rejection diagnoses—the graph has no marketplace rejection diagnostics. Filling a field also does not re-approve an already-rejected listing; it still needs resubmission.

Product pages carry a synthetic lifecycle policy: PU-1004's `retain_after_discontinuation` policy classifies its page as `CONTEXT`; an unpublish policy is `CONFIRMED` only within the model; and a missing or unsupported policy needs `REVIEW`. These are not verified HTTP outcomes.

Query `04` is a merge impact inventory, not a simulation. For `Sneakers` → `Boots`, it lists stored links to either category (rules, campaigns, feed mappings, segments and pages). It does not apply the merge, identify rule conflicts in the merged state, or calculate changed prices. The current store has 1,667 nodes and 3,735 relationships.

`blast_radius` and `make report` also expose a separate current-state `required_field_assessment`. `NO_DATA` means no Product matches the SKU; `MISSING_LINK` means the Product has no `IN_CATEGORY` relationship; `NOT_ASSESSED` means the product is outside the active/pending scope or required-rule coverage/data is incomplete; `MODELED_RISK` means a checked required target is absent; and `CLEAR_WITHIN_MODEL` means every linked category has a complete stored required-field rule and all stored required targets are present. This is not an impact of discontinuation. A clear result does not prove that the graph contains every intended relationship, establish live feed eligibility, or rule out external risk. The check covers only the synthetic rules stored in this graph.

Details: https://github.com/koztechie/cascade/blob/main/queries/02_rejected_root_cause.cypher · https://github.com/koztechie/cascade/blob/main/queries/04_merge_impact_inventory.cypher · https://github.com/koztechie/cascade/blob/main/queries/05_rejection_risk.cypher · https://github.com/koztechie/cascade/blob/main/queries/07_remediation.cypher · https://github.com/koztechie/cascade/blob/main/queries/parts/required_field_assessment.cypher · https://github.com/koztechie/cascade/blob/main/docs/limitations.md

**UPD #5 — 6 December 2026 (Kyiv):** One correction to my original article: “ten tables and a recursive CTE” was illustrative, not measured evidence that SQL is harder or slower. A narrow same-data benchmark is now available; it does not show that graphs are faster.

The current version also includes a deliberately narrow two-file CSV import for products, listings, required-GTIN feed mappings and category price-floor rules. It builds a separate Git-ignored store, records source name/URL, receipt time and input hashes, and reports structural context coverage. The included 100-product sample starts from a publisher-labeled CC0 product dataset; its relationships and one deliberately lowered price are synthetic. The example has both a modeled missing-field finding and a multiplier-based price-floor finding. The committed demo store remains separate and unchanged.

The CLI can compare exactly two proposals for the same SKU and export a change-review report as Markdown or JSON. Reports distinguish findings present before a proposal, findings it creates, findings no longer matched, and findings still matched. A finding that no longer matches can reflect a changed status or scope; it does not prove source data was corrected. Each simulation runs on a temporary store copy and rolls back. Import, comparison and report export are CLI-only; the MCP source connection remains read-only, with simulation confined to a disposable copy. The optional UI binds only to `127.0.0.1` and offers discontinuation, GTIN, price and cost proposals.

In the browser UI, a proposed discontinuation of `PU-1004` changed the modeled count from 0 to 2 findings, both for live listings. A second proposal set `BR-1343`'s missing `gtin` to the clearly synthetic value `DEMO-GTIN-0011`; two findings no longer matched. Both simulations reported rollback complete and the source store unchanged. These are model results, not marketplace outcomes or evidence that source data was updated.

One disclosure in the earlier article names Kokoro as the narrator's source. The current repository does not include the voice-generation source needed to verify that attribution. The new local review-video candidate has no voice-over; it uses on-screen captions and a locally synthesized score. The previously uploaded video remains unchanged.

For evidence, I created a separate hand-authored CSV fixture with 20 synthetic catalog-change scenarios and 22 products, including similar-but-unrelated negative controls. Expected full finding sets and action dependencies were recorded before running the queries. Across three repetitions, Cascade, direct SQLite joins and CSV-table lookups each matched all 120 before/after finding sets and all 60 action plans: 100% precision/recall, zero false positives and zero false negatives.

I am deliberately publishing no benchmark timings here. Cold-start and task-to-plan numbers move between runs on this machine, and the figures I first wrote into this update matched no recorded run — a timing nobody can re-run is not evidence, which is also why the README dropped its per-query timing column. The correctness result is what the benchmark establishes: 100% precision and recall, zero false positives and false negatives, on all 120 finding sets and 60 action plans across three repetitions. The recorded snapshot and raw results are in `benchmark/DEVPOST-SUMMARY.md` and `benchmark/results/latest.json`. The fixture is synthetic, not production validation; an e-commerce practitioner review and real anonymized incident stories remain outstanding.

Corrections to other old article details: **the published UPD #3 above still prints 476, and that number is wrong — the query returns 478 rows**, which `make check-claims` now re-reads from the committed store on every run. The related phrase "476 rows in about 0.2 s" is withdrawn: no command in this project reproduces that timing, which is the same reason the README dropped its per-query timing column. The sentence in the original body that says delisting "deadens 1 page, breaks 1 feed contract" is not the model either — UPD #3 retracts it, and the current report marks two live listings `CONFIRMED` under its own rule, the linked page `CONTEXT` under its stored `retain_after_discontinuation` policy, and the attached feed mapping `CONTEXT`, not an assessed violation. The original setup block tells readers to run `curl -sSfL https://relatedb.ai/install.sh | bash` first. That step is not needed and the repository does not use it: Cascade runs on the pinned embedded `relate_db` client, which `make venv` installs on the first run, and requires Python 3.9 or newer. The original also states `make verify` runs eleven gates in about fourteen seconds; it now runs twelve gates, and a fresh clone here needs roughly 16 seconds plus 77 seconds once for the virtual environment, not fourteen. Two more stale figures: the repository has 206 commits today (the "42 of its 140 commits" line kept the 42 and lost the 140), and the offline viewer now ships **59 nodes and 68 relationships**, not the 130 and 142 in the screenshot. The current demo contains 1,667 nodes and 3,735 relationships; MCP has five read-only tools plus one isolated simulation tool; and `make verify` runs twelve gates. The main context view is now deterministic BFS, separate from typed model findings. For PU-1004 it returns 655 distinct nodes and 806 relationships within four hops, below its 2,000-node and 6,000-relationship caps. One synthetic scale run also tried 10,000 and 100,000 products; both walks stopped at the 2,000-node cap, because the ten-second traversal budget is checked between database queries rather than during one, and the twenty-second CLI/MCP worker timeout was not exercised by that run. The generated SKU differed by store size and the run was not a statistical comparison. Its harness does not ship with the repository, so I am not quoting a wall-clock figure for it either. The 478 rows from legacy query 01 are not a count of consequences or a verified count of unique entities. `read_cypher` accepts one 16 KiB statement, returns at most 200 rows and runs in a twenty-second worker; this does not bound all scan or sort work. The 90-second video is an earlier snapshot. Cascade does not connect to a live catalog, validate GTIN format, run a feed sync or establish marketplace acceptance.

Details: https://github.com/koztechie/cascade/blob/main/benchmark/README.md · https://github.com/koztechie/cascade/blob/main/benchmark/results/latest.json · https://github.com/koztechie/cascade/blob/main/docs/importing-csv.md · https://github.com/koztechie/cascade/blob/main/docs/limitations.md

**UPD #6 — 8 December 2026 (Kyiv):** Two presentation updates; the article text above is untouched.

First, a new demo video: https://youtu.be/v94j70F7m9k — 110 seconds, narrated, recorded against the current build. It shows two real simulations rather than slides: discontinuing `PU-1004` moves the modeled count from 0 to 2 (two live listings), and a synthetic GTIN backfill for `BR-1343` moves it from 2 to 0; both runs report rollback completed and the source store unchanged. Then the interactive viewer, six MCP tools, the twelve verification gates, and the 20-scenario benchmark in which Cascade, direct SQL joins and CSV lookups each matched all 120 finding sets and 60 action plans. Recorded at commit `4b1986b032c07e8cea0f083e8efa6ec69c93f96e`. The 90-second video linked below stays published as an earlier snapshot; its corrections remain in this thread.

Second, this article's cover was replaced: it now carries the current slogan, "Know what breaks before you change it.", with an illustrative one-change/two-modeled-findings motif in the same dark palette. Only the cover image changed.

Details: https://youtu.be/v94j70F7m9k · https://github.com/koztechie/cascade
