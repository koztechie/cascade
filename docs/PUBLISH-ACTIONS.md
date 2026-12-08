# Publication actions — the surfaces git cannot fix

**Status: nothing below has been published.** The repository is correct; the
published pages are not. This file is the complete, ordered list of what has to
be done by hand, what text to use, and how to prove each step afterwards.

**Materials are ready; publication is yours.** Every text below is committed in
this repository and current as of `a86eb72`+ — nothing here still needs writing,
review or approval, only the paste. Where a step needs a file (an image), the
file is committed too.

| # | surface | what it needs | source in repo | status |
| --- | --- | --- | --- | --- |
| 1 | Devpost elevator pitch | paste 1 line | `README.md` line 5 | ready, **not published** |
| 2 | Devpost Story | paste block | `docs/devpost-description.md` | ready, **not published** |
| 3 | Devpost gallery | 6 captions, optionally 1 image | this file §3, `video/viewer-current.png` | ready, **not published** |
| 3a | Devpost project cover (thumbnail) | replace 1 image | this file §3a, `video/thumbnail-devpost.png` | ready, **not published** |
| 4 | Devpost update #6 | paste block | `docs/updates.md` | ready, **not published** |
| 5 | dev.to UPD #5 | append block | `docs/devto-article.md` lines 108–124 | ready, **not published** |
| 6 | YouTube addendum | append block | `docs/updates.md` | ready, **not published** |
| 7 | GitHub + Pages | nothing — verify only | §7 | already correct |
| — | `video/viewer.gif` | nothing: replaces itself on the next push (same URL) | `video/render_gif.py` | **no action** |

Run `make check-external` before you start and again after. It fetches the live
pages and fails while any of them still carries a retracted statement — it
cannot be satisfied by editing anything in this repository.

Deadline: **11 December 2026, 18:00 PST (≈ 04:00 12 December Kyiv).**

---

## 0. Verification of this kit — recorded, so you do not compare versions

All four ready blocks were checked against commit **`61c5401`** (7 Dec 2026):

| block (where to copy from) | current values it carries | stale values stated as current |
| --- | --- | --- |
| Story — `docs/devpost-description.md` between the two markers | 1,667 · 3,735 · 655/806 · twelve gates · twenty-second worker | none |
| Update #6 — `docs/updates.md`, body under `### Devpost — повний draft нового update #6` | + 478 · ten-second traversal | none |
| UPD #5 — `docs/devto-article.md`, from `**UPD #5 — 6 December 2026 (Kyiv):**` | + 478 · twelve gates | `eleven gates`, `install.sh` appear **only as quoted retractions** — intentional |
| YouTube addendum — `docs/updates.md`, from `**Current repository update:**` | + 478 · twelve gates | none |

The elevator-pitch line is README line 5 without its bold markers (it is the
same sentence, not a byte copy — the earlier wording of this note was wrong).
Ten stale timeout claims in the two Devpost/YouTube blocks were corrected in
this pass (four-second → ten-second, five-second → twenty-second).

Re-check yourself in one command if you edit any text:

```bash
for t in "1,667" "3,735" "655" "806" "478" "twelve gates" "twenty-second" "ten-second"; do
  printf '%-16s ' "$t"
  grep -lF -- "$t" docs/devpost-description.md docs/updates.md docs/devto-article.md | wc -l
done   # every line must be >= 1
for t in "four-second" "five-second" "Python 3.8" "12–17 seconds"; do
  printf '%-24s stale lines: ' "$t"
  grep -nF -- "$t" docs/devpost-description.md docs/updates.md docs/devto-article.md | wc -l
done   # every line must be 0 — quoted retractions ("eleven gates", "3,730",
       # "install.sh") are allowed: they appear as corrections, not as claims
```

## Ground rules

- **Never rewrite a published block.** Corrections go through Devpost's
  *Post an update* and a dated `UPD` at the end of the dev.to article. This is
  the project's own standing rule and it is what makes the corrections
  auditable.
- **Paste from the markers below**, never from memory. The texts live in this
  repository and are gated by `make check-claims`; copying them from here is
  what keeps the published page and the repository identical.
- **Do not re-upload the video.** Reasoning is in §5.

---

## 1. Devpost — elevator pitch

**Where:** `https://devpost.com/submit-to/32024-relate-by-neo4j-hackathon/manage/submissions/1314206-cascade`
→ sign in → step **Project overview** → field `* Elevator pitch`.

**Delete:**

```
One Cypher query shows connected context; a separate report identifies modeled direct impacts.
```

**Paste (96 characters — the same sentence as `README.md` line 5, without its bold markers):**

```
Review an e-commerce catalog change before release with graph context and model-scoped findings.
```

Press **Save & continue**.

**Verify:**

```bash
curl -sL -A "Mozilla/5.0" https://devpost.com/software/cascade-kys6m8 \
  | grep -o 'property="og:description" content="[^"]*"'
```

Expected: the new sentence inside `content="…"`. The gallery card re-reads this
field, so fixing it fixes the card too.

---

## 2. Devpost — About the project (the Story)

**Where:** same wizard → step **Project details** → field `* About the project`
(direct: `…/manage/submissions/1314206-cascade/project-overview`).

**Delete everything in the textarea**, then paste **only the block between these
two markers** in [`docs/devpost-description.md`](devpost-description.md):

- start: `## ПОЧАТОК ТЕКСТУ ДЛЯ ВСТАВЛЕННЯ`
- end: `## КІНЕЦЬ ТЕКСТУ ДЛЯ ВСТАВЛЕННЯ`

(i.e. from the line `# Cascade` through the paragraph ending
`…including the moment the agent corrected its first query.` — do not paste the
Ukrainian markers themselves.)

Two things this fixes, both verified against the live HTML:

1. **`Python 3.8+`, `curl -sSfL https://relatedb.ai/install.sh | bash`,
   `Eleven verification gates`, `Five read-only MCP tools`, `476 rows`,
   `12–17 seconds`, `ten tables and a recursive CTE`, `Kokoro-82M`** — all
   retracted statements still sitting on the judging page.
2. **The schema table renders as raw pipes** (`| Nodes | Meaning |`). Cause: the
   table is indented inside a list item. The block in
   `docs/devpost-description.md` already has those tables at column 0.

Press **Save & continue**, then reload the page once to confirm it stuck.

**Verify:**

```bash
curl -sL -A "Mozilla/5.0" https://devpost.com/software/cascade-kys6m8 > /tmp/devpost.html
for s in "Python 3.8" "relatedb.ai" "Eleven verification gates" \
         "Five read-only MCP tools" "476 rows" "12–17 seconds" \
         "ten tables and a recursive CTE" "Kokoro"; do
  printf '%-34s %s\n' "$s" "$(grep -cF "$s" /tmp/devpost.html)"
done
printf 'tables: %s (expect 2, was 1)\n' "$(grep -o '<table' /tmp/devpost.html | wc -l)"
printf 'raw pipes: %s (expect 0)\n' "$(grep -cF '| Nodes | Meaning |' /tmp/devpost.html)"
```

Every count must be `0` except `tables: 2`.

---

## 3. Devpost — gallery captions

Same **Project details** screen, `Image gallery`. Six captions are stale. Leave
#1, #8 and #9 alone. All replacements are under Devpost's 140-character limit.

**The viewer screenshot (image paired with caption 3) is from 3 December and
shows a graph the repository no longer has.** Two options; the first is
recommended because a flagship demo image should show the shipped product:

- **Replace the image** with `video/viewer-current.png` (regenerated
  7 December from the committed `viewer.html`: 59 nodes, 68 relationships,
  panel open after a real click), and use caption 3a below.
- **Keep the image** and use caption 3b — honest about being a snapshot, but
  it then stays the only surface showing an older store state.

| # | Replace this | With this |
| --- | --- | --- |
| 2 | `600 products · 1,667 nodes · 3,730 relationships. Query 01 returns 476 four-hop neighbourhood rows — context, not a consequence count.` | `600 products · 1,667 nodes · 3,735 relationships. Query 01 returns 478 grouped rows — context, not a consequence count.` |
| **3a** (with the new image) | `viewer.html after a real click: 130 nodes · 142 relationships. A path shows connectivity, not proof that a distant object will break.` | `viewer.html: 59 nodes · 68 relationships. A path shows connectivity, not proof that a distant object will break.` |
| **3b** (if the image stays) | same as 3a | `viewer.html: 130 nodes · 142 relationships in this snapshot. A path shows connectivity, not proof that a distant object will break.` |
| 4 | `Same question twice: SQL needs ten tables plus a recursive CTE; Cypher needs one variable-length pattern (query 01).` | `Same neighbourhood, two query languages: a recursive CTE in SQL, one variable-length pattern in Cypher.` |
| 5 | `Live MCP, read-only: five tools, a plain-English question, and read_cypher answers "2 rows · 4 hops" with the path itself.` | `Live MCP: six tools, a plain-English question, and read_cypher answers "2 rows · 4 hops" with the path itself.` |
| 6 | `Report model: 2 live listings offline, 1 linked page affected; the attached category feed is context, not a proven violation.` | `Report model: 2 live listings offline; linked page CONTEXT (retained by policy); attached feed mapping CONTEXT, not a violation.` |
| 7 | `make verify grades itself: eleven gates over queries, MCP, baselines and determinism, ending in "== verify: OK ==".` | `make verify grades itself: twelve gates over queries, MCP, baselines and determinism, ending in "== verify: OK ==".` |

**Verify:**

```bash
curl -sL -A "Mozilla/5.0" https://devpost.com/software/cascade-kys6m8 > /tmp/devpost.html
for s in "3,730 relationships" "eleven gates" "five tools" "1 linked page affected"; do
  printf '%-30s %s\n' "$s" "$(grep -cF "$s" /tmp/devpost.html)"
done
printf 'twelve gates: %s (expect >=1)\n' "$(grep -cF 'twelve gates' /tmp/devpost.html)"
```

---

## 3a. Devpost — project cover (the thumbnail)

**Where:** the same *Project details* screen → `Image gallery` → the image that
is currently set as the cover.

**Use:** `video/thumbnail-devpost.png` — 1800 × 1200 (3:2). Its source is
`video/thumbnail-devpost.html`, regenerated by:

```bash
python3 video/render_thumbnail.py     # asserts 1800x1200, prints the size
```

**Why it is being replaced, not patched:** the old cover's headline was
`476 query rows`, which is both wrong (query 01 returns 478) and a technical
specification rather than a reason to vote. The new board sells the outcome —
`1 proposed change → 2 live listings flagged` — over `Know what breaks before
you change it.`, keeps the dark graphite / `#58A6FF` palette, carries
`Powered by Relate`, and puts `Modeled direct impacts · Illustrative scenario`
on the face of it. The graph on the right is a metaphor (one changed node, two
flagged neighbours), not a product screenshot.

**Verify:** the cover preview is 3:2 and the headline is readable at gallery
size; the number `476` appears nowhere on it.

---

## 4. Devpost — update #6

**Where:** the public project page → **Post an update** (updates cannot be
edited after posting; the last one is **#5**, dated 4 December — confirm this
before posting).

**Title:** `Import, compare, and test catalog change reviews`

**Body:** copy everything under `ПІДГОТОВЛЕНО 03.12.2026 · УТОЧНЕНО 04.12.2026 · НЕ ОПУБЛІКОВАНО`
in [`docs/updates.md`](updates.md), from the paragraph beginning
`One correction to my 4 December update:` through the final `Details:` line.

That update does two things the page needs:

- settles the **`REVIEW` vs `CONTEXT`** conflict between your own 4 December
  update and your 5 December one — the model *does* store lifecycle policies,
  so the page is `CONTEXT`, not `REVIEW`;
- retracts the **Kokoro** narration attribution as unverified.

**Verify:** reload the page; the newest update carries that title and today's
date, and `#5` is no longer last.

---

## 5. dev.to — append UPD #5 and UPD #6, replace the cover

**Where:** `https://dev.to/koztechie/…/edit`.

**Delete nothing.** Put the cursor at the very end of the body — after the
existing `UPD #4 …` block and its `Details:` line — press Enter twice, and
paste **everything from the line starting `**UPD #5 — 6 December 2026 (Kyiv):**`
to the end of the file** in [`docs/devto-article.md`](devto-article.md)
(UPD #5 = lines 108–124, UPD #6 = lines 126–132; paste both, in that order).

Insert the real Kyiv time when you post; the draft deliberately carries none
rather than a fabricated one.

UPD #5 corrects everything `make check-external` still reports on the article:

- `3,730 relationships`, `476 rows` (**including your own published UPD #3,
  which prints 476 and is wrong**), `eleven gates`, `fourteen seconds`,
  `five read-only tools`, `deadens 1 page / breaks 1 feed contract`,
  `476 rows in about 0.2 s`, `42 of its 140 commits`, `130 nodes / 142
  relationships`;
- the `curl … install.sh` quickstart the README forbids;
- `ten tables and a recursive CTE` as an unmeasured comparison;
- the Kokoro attribution, stated as unverified;
- the benchmark, with correctness numbers only — **no timings**, because they
  move between runs.

**Cover (same session):** in the editor's cover/image slot upload
`docs/devto-cover.png` — **2000×840**, slogan *"Know what breaks before you
change it."*, one change → two modeled findings, same dark palette. Only the
cover image changes; the article body is appended to, never rewritten.

Optional: fix the five image `alt` strings in the editor (they still say
"eleven gates", "five read-only tools", "130 nodes", "blast radius", "ten
tables"). Alt text is not body copy, so editing it does not rewrite the article.

**Verify:**

```bash
curl -sL -A "Mozilla/5.0" https://dev.to/koztechie/i-stopped-guessing-what-a-product-change-breaks-and-answered-it-with-one-cypher-question-1j5i > /tmp/devto.html
printf 'UPD #5: %s (expect 1)\n' "$(grep -cF 'UPD #5' /tmp/devto.html)"
printf 'UPD #6: %s (expect 1)\n' "$(grep -cF 'UPD #6' /tmp/devto.html)"
printf 'UPD #4: %s (expect 1 — nothing rewritten)\n' "$(grep -cF 'UPD #4' /tmp/devto.html)"
printf '478 rows: %s (expect >=1)\n' "$(grep -cF '478 rows' /tmp/devto.html)"
printf 'twelve gates: %s (expect >=1)\n' "$(grep -cF 'twelve gates' /tmp/devto.html)"
printf 'install.sh: %s (expect 0)\n' "$(grep -cF 'relatedb.ai/install.sh | bash' /tmp/devto.html)"
# cover: the uploaded image must be the new board (dev.to may serve a resized
# copy, so a mismatch means "look at it", not "it failed")
COVER=$(grep -oE 'https://media\.dev\.to/[^"]+\.(png|jpg|jpeg|webp)' /tmp/devto.html | head -1)
if [ -n "$COVER" ]; then
  curl -sL "$COVER" -o /tmp/devto-cover-live.png
  python3 -c "from PIL import Image; s=Image.open('/tmp/devto-cover-live.png').size; print('cover:', s, '->', 'OK' if s==(2000,840) else 'check visually: the card must read \"Know what breaks before you change it.\"')"
fi
```

Note: the body text *around* UPD #5 will still contain the old numbers. That is
correct — the article is append-only by design, and UPD #5 says so explicitly.

---

## 6. YouTube — append the addendum, do not replace the description

**Where:** YouTube Studio → the video `Cascade: connected context and modeled
direct impacts` → **Edit** → keep the **Title** exactly as it is → scroll the
**Description** box to the end → press Enter twice → paste.

**Paste:** the block in [`docs/updates.md`](updates.md) under
`### YouTube — рекомендований description addendum`, from the line
`**Current repository update:** Cascade now has a strict two-file CSV import…`
through its final `Details:` line.

Do **not** paste the older full-description draft further up in that file (it
begins `One Cypher query shows connected context…`); the file marks that one as
superseded. Appending is deliberate: the chapter timestamps must survive, and a
dated addendum is what makes the correction auditable.

**Verify:**

```bash
yt-dlp --skip-download --print description "https://youtu.be/EuO9WT4_lPc" > /tmp/yt.txt
grep -c '478 result rows' /tmp/yt.txt   # expect 1
grep -c '476 result rows' /tmp/yt.txt   # expect 0
grep -ci 'unverified'    /tmp/yt.txt    # expect >=1
```

### The video file itself: do not replace it

Evidence-based, not preference:

1. It is a genuine 90.000000 s snapshot (`ffprobe`, 2,700 frames at 30 fps) and
   both the README and the Story label it as one.
2. Every wrong figure on screen — `3,730` at 0:16, `476 query rows` at
   0:16–0:18, `Ten tables in SQL` at 0:40, `5 read-only tools` at 0:51 — is a
   *store-era* number the description corrects without touching the artifact.
3. Re-uploading **cannot replace in place**: it would mint a new URL, breaking
   the link in the README, the Story, the gallery and the dev.to article, and
   discarding the existing views.
4. The replacement candidate (`video/cascade-review-candidate.mp4`, 38.733 s)
   records the **real loopback UI** and asserts its own values while recording
   (`0 → 2 findings`, `Rollback completed: yes`, `Source store unchanged: yes`).
   Its captions carry no numeric claims that the 6 December store rebuild
   changed — the visible totals (1,667 / 3,735) and the demo case (0 → 2) are
   identical before and after; only the store's byte hash moved. What it lacks
   is a frame-by-frame audit, so replacing audited footage with unaudited
   footage would trade a known defect for an unknown one.

If you still decide to replace it: re-record the candidate against the current
store first, upload as a *new* video, then update the `[39-second
current-simulator candidate]` link in the README's **Judge path** line, the
Story, the gallery and the dev.to link — and post a Devpost update saying the
video URL changed. Treat that as a separate decision, not part of this
list.

---

## 7. GitHub — nothing to do by hand, but verify Pages

Verified: the public README is byte-identical to the pushed commit, every
relative link returns 200, the CI badge reads `success`, the repo is public,
not archived, and carries `relate` + `relate-neo4j-hackathon`.

```bash
curl -sL https://raw.githubusercontent.com/koztechie/cascade/main/README.md | cmp - README.md && echo "identical"
```

**GitHub Pages (enabled 2026-12-07, workflow build).** The site publishes
exactly two files — `viewer.html` as `index.html` and its vendored cytoscape
library — and `.github/workflows/pages.yml` fails the build if the file count
ever stops being 2, so nothing else in this repository can leak to the public
URL. Enable it again with
`gh api -X POST repos/koztechie/cascade/pages -f build_type=workflow`
if it is ever turned off.

```bash
# root = the viewer, byte-identical to the committed file
curl -s https://koztechie.github.io/cascade/ | cmp - viewer.html && echo "identical"
# every other path must be 404 — docs, scripts, workflows, README
for p in docs/PUBLISH-ACTIONS.md docs/mutation-testing.md README.md \
         scripts/check_claims.sh .github/workflows/pages.yml; do
  printf '%-42s %s\n' "$p" \
    "$(curl -s -o /dev/null -w '%{http_code}' https://koztechie.github.io/cascade/$p)"
done
# and the library the page loads must be served, not 404
curl -s -o /dev/null -w '%{http_code} %{size_download}B\n' \
  https://koztechie.github.io/cascade/vendor/cytoscape.min.js
```

Expected: `identical`, five `404` lines, `200 372530B`.

Re-run after the next push.

---

## 8. Final sweep

```bash
make check-external
```

Expected: `== check-external: OK — published surfaces match the repository ==`.

If it is not green, read its list — it names the file holding the fix for each
remaining item.

---

## What must NOT be done

- Do not silently edit the published dev.to body or the published Devpost
  updates — append only.
- Do not re-record or re-upload the video to fix on-screen numbers.
- Do not publish the local candidates' Kokoro/voice attribution as fact: the
  repository cannot verify it.
- Do not quote benchmark or scale timings on any external page. Correctness
  metrics only.
- Do not enable, re-run or re-submit `Submit project` while editing; saving a
  wizard step is enough.
