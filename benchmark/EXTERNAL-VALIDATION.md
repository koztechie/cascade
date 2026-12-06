# External validation protocol

Items 67–68 in `archive/list-of-final-improvements.md` need people and real,
permissioned examples. Do not claim either item complete based on synthetic
fixtures, public documentation alone, or assistant-generated stories.

## A. Independent practitioner review

1. **Find a relevant reviewer.** Ask an e-commerce catalog/feed operator who
   has personally handled product data, listings, or feed releases. Confirm
   their experience is relevant to the scenarios. Do not identify them
   publicly unless they consent.
2. **Agree on a narrow review.** Ask them to assess whether the 20 tasks
   resemble real catalog operations, whether each task is unambiguous, whether
   the model rules and negative controls make sense, and which important
   consequences are missing. This is a review of a synthetic fixture, not a
   request to share employer or customer data.
3. **Run a blind answer check.** Give the reviewer a versioned copy of
   `cases.json`, both fixture CSVs, and the written model scope. Do not show
   `expected.json` or benchmark outputs yet. Ask them to independently write
   the expected before/after findings and safe action dependencies for at
   least a representative subset; preferably all 20 if they have capacity.
4. **Record only agreed, useful facts.** With permission, record date, generic
   role/experience, scope reviewed, cases covered, corrections, and whether
   the reviewer permits public attribution. Keep their identity private by
   default. Do not record employer, customer, account, or personal details.
5. **Reconcile disagreements explicitly.** Compare the blind answers with
   `expected.json`. Classify each difference as an ambiguous task, an oracle
   error, an implementation error, a legitimate alternative plan, or an
   unmodeled business rule. Change the case/oracle only with a written reason;
   do not change expected answers merely to make Cascade pass.
6. **Freeze before rerunning.** Save the revised cases and expected answers as
   a versioned review set and record their hashes before executing the tested
   queries. Keep the prior set and failed results. Then run `make benchmark`,
   inspect all false positives/negatives and plan differences, and ask the
   reviewer to check the reconciled conclusions.
7. **Close the record.** Update the status of item 67 only when the review
   actually occurred. State the review's scope and limitations; one review is
   not proof of broad industry consensus.

## B. Three real anonymized operational-error stories

1. **Ask for consent before collecting details.** Explain that the project
   wants up to three real catalog/feed incidents to assess a synthetic
   change-review model, and ask separately for permission to create an
   anonymized summary and to publish it. A conversation or permission to
   discuss an incident is not automatic permission to publish it.
2. **Use a short structured interview.** For each story, ask:
   - What catalog operation was planned?
   - What was expected to happen, and what actually happened?
   - At what workflow step was the discrepancy found?
   - What evidence establishes the sequence and result?
   - What action resolved it, and what remained unknown?
   - Could the scenario be safely summarized for public use?
3. **Do not request raw data.** Do not accept catalog exports, customer
   records, credentials, private marketplace diagnostics, internal tickets, or
   employer documents. Ask the contributor to paraphrase the minimum facts
   needed. Do not paste private material into the repository or an AI tool.
4. **De-identify conservatively.** Remove names, company and brand names,
   product identifiers, account/channel names, exact dates, locations, order
   values, and other details that could identify the organization or customer.
   Do not invent replacement facts. If changing a detail would change the
   operational truth, omit the detail or do not publish the story.
5. **Keep provenance separate from public copy.** With explicit permission,
   record a generic source role, consent date, permitted use, and a short
   anonymized narrative. Keep any original notes with the contributor or
   authorized data owner; do not retain unnecessary raw material. If permission
   is withdrawn before publication, remove the story.
6. **Turn each story into a new scenario without query-shaped tuning.** Write
   the scenario in the operator's task language. Create a separate synthetic
   reproduction; never copy source rows or unique details. Record what the
   story supports, what is inferred, and what remains unknown. If Cascade does
   not model the actual failure, mark it “not modeled” rather than forcing a
   query to produce a finding.
7. **Set the oracle independently.** Before running revised queries, have the
   reviewer or contributor validate the expected answer where appropriate.
   Freeze the oracle, source/consent note, and fixture hashes. Then run all
   methods on the same data, preserve failures, and report precision, recall,
   false positives, false negatives, and limits separately.
8. **Close item 68 only with real cases.** Count three distinct real
   operational-error stories with permission for the stated use. Synthetic
   variants do not count as additional real stories. If fewer than three are
   safely available, record the number obtained and leave the remainder
   pending; do not pressure contributors or imply broader validation.

## Review record template

```text
Review set/version:
Date:
Reviewer role/experience (generic; public attribution consented?):
Cases reviewed:
Blind expected answers recorded before query execution?:
Corrections and rationale:
Unmodeled cases identified:
Public-summary permission:
Remaining limitations:
```

## Incident record template

```text
Incident ID (non-identifying):
Consent for anonymized internal analysis:
Consent for public summary:
Generic workflow context:
Planned operation:
Expected result:
Observed result:
Evidence basis (no private attachment):
Resolution and remaining uncertainty:
Details removed to prevent re-identification:
Synthetic reproduction and its differences:
Expected answer frozen before query execution?:
```

If no suitable practitioner or safe-to-share stories are available, preserve
that fact in the status record and keep items 67–68 pending.
