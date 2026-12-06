# Copy-ready evidence summary for Devpost

Cascade was checked on **20 hand-authored synthetic catalog-change scenarios**, each run 3 times against the same separate CSV fixture and a manually recorded expected-answer set. The scenarios cover required-field mappings, multiplier-based price floors, and live listings on discontinued products, including similar-but-unrelated records as negative controls. No query generated the fixture or expected answers.

| Method | Precision | Recall | False positives | False negatives | Exact finding-state sets | Exact action plans | Cold start (ms) | Median machine task-to-plan (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Cascade / Relate | 100.0% | 100.0% | 0 | 0 | 120/120 | 60/60 | 205.939 | 151.169 |
| SQLite SQL | 100.0% | 100.0% | 0 | 0 | 120/120 | 60/60 | 14.814 | 0.307 |
| CSV table lookups | 100.0% | 100.0% | 0 | 0 | 120/120 | 60/60 | 5.555 | 0.066 |

These are local machine timings, not human completion times or a statistical performance study. A typed proposed operation was supplied with each task, so natural-language interpretation was not measured. Cold start measures loading the CSVs and preparing each method's local representation; Python process launch is excluded. SQLite uses direct joins, and the table baseline uses standard-library CSV lookups. The fixture is synthetic: the results do not establish marketplace acceptance or production accuracy. Independent e-commerce practitioner review and real anonymized incident stories have not yet been obtained.
