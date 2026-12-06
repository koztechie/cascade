# Submission checklist — Relate by Neo4j Hackathon

Deadline: **11 December 2026, 18:00 PST** (≈ 04:00, 12 December, Kyiv).
Internal target: **submit by 9 December**, leave a 2-day buffer.

**Legend** — every line below is in exactly one state, there are no empty boxes:

- `[x]` — done, with the evidence that proves it
- `⏳` — planned, with its date and plan step
- `✂️` — consciously cut, with the reason (R6 cut order)

Submission baseline audited **28 November 2026** against the live repository,
public submission page and a fresh clone; local claim-correction review
**5 December 2026**; presentation drafts and a separate video candidate
reviewed locally **6 December 2026**. Public pages and the submitted video
remain unchanged.

## Hard requirements (an entry missing any of these may not be scored)

- [x] Public GitHub repository, stays public through judging (16 Dec) and winner announcement (17 Dec) — `gh repo view`: **PUBLIC**, not archived; the obligation runs to 17 Dec (plan step 63)
- [x] GitHub topic `relate` added (required); also `relate-neo4j-hackathon` (recommended) — both present on the repository
- [x] Persistent Relate store committed (`store/catalog.rl`, single-file mode) — tracked, 1,081,344 bytes, sha256 `285a7c38…`; non-destructive checks preserve it, `make store` explicitly rebuilds it, and `make check-claims` proves byte-parity between `store/catalog.rl` and a fresh rebuild from `data/load.cypher`
- [x] Working code with Relate actually running (not prompts only) — twelve gates green on 6 Dec (`make verify`; `.NOTPARALLEL` keeps the gates serial, so `-j` changes nothing); six MCP tools live (five observational plus isolated `simulate_change`), `make report` and `make demo` had exited 0 in the previous verification
- [x] README answers: how are you using Relate, and why? Includes mode, why this mode, what the graph models, setup and run, where the data lives — 6/6 sections found, and the direct answer sits in the first screen (step 34)
- [x] Submitted demo video remains public and playable — **90.000 s** (2,700 frames at 30 fps; `ffprobe` shows duration 90.000000). A separate **38.733 s** local candidate shows two actual UI simulations with captions and local score; it is not uploaded and does not replace the submitted video.
- [x] Devpost submission created and confirmed before 9 Dec — submitted **27 Nov 2026**, public page returns HTTP 200 and shows "Submitted to Relate by Neo4j Hackathon"

## Quality gates (what separates winners from strong entries)

- [x] Revised local pitch is consistent across the README and Devpost Story draft (96 characters); public Devpost/GitHub fields were not changed here. The submitted video remains a historical snapshot.
- [x] Existing cover / GIF confirmed on the submitted Devpost page; a separate cover candidate is prepared locally only and has not been uploaded.
- [x] Fresh-clone dry run: `git clone` → `make verify` → green, with no manual fixes — `== verify: OK ==` (16.1 s measured on the re-run; the first run additionally creates `.venv` and installs `relate_db`), `golden` and `check-claims` green, `git status` clean
- [x] `make verify` passes on the current working tree (6 Dec; 12 gates: committed store, six Cypher views plus bounded BFS context, six MCP tools + CLI/MCP parity, baseline + negative control, temporal, remediation, injection test, simulation diff/rollback/failure recovery); `make golden` and `make check-claims` also pass
- [x] **Триаж транзієнтів:** two green runs in a row before the final submission — the fresh clone and the working tree both green (the clone took 16.1 s on the measured run; the working-tree run was longer because the shared tree was busy), zero FAILs; under the current fail-fast policy, preserve and investigate any future `FAIL`; repeat only explicitly while investigating a suspected transient, and do not treat a green repeat as erasing the first failure
- [x] Numbers measured and in README: node/relationship counts and query row counts are re-read from the store by `make check-claims`; the `Median` timing column has no reproduction command and is not verified
- [x] Limitations section present (`docs/limitations.md`)
- [x] Static viewer built (`viewer.html`, offline, no install) — one local `vendor/cytoscape.min.js` and no network requests; the graph renders into Cytoscape divs (there is no `<canvas>` element, and no 1000×624 asset exists)
- [x] Submitted video’s historical frames were checked previously. The separate local candidate shows real UI interactions, two different proposals, modeled findings, rollback and source-store preservation with on-screen captions; the old file remains untouched.
- [x] dev.to article published; the live page was verified 5 Dec and UPD #4 is published. The corrected local copy and UPD #5 remain drafts only.
- ⏳ Review Devpost/community discussions when access and time permit; no new interaction, independent test or response-time commitment is confirmed in this checklist.

## Final check on 8–9 December

- [x] Repo is public, topic tags present — verified 28 Nov; re-verify on 8 Dec (step 47)
- [x] README renders correctly on GitHub — verified 28 Nov: GIF, all sections, trademark notice
- [x] Video uploaded and playable on Devpost — embedded, 90 s, plays without login
- [x] All checkboxes above ticked or consciously cut (cut order: ontology → vector retrieval → counterfactual extras) — this audit, 28 Nov; the two `⏳` lines are dated, not forgotten
- [x] Submit, then re-open the submission page and confirm it shows as submitted — submitted 27 Nov, page confirms it
