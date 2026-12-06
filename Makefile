# Cascade — build, verify and demo the Relate store.
# `bin/relate` always uses the pinned embedded Python client (relate_db).
.NOTPARALLEL: # Targets share generated files and stores; make -j stays serial.
RELATE  ?= ./bin/relate
PYTHON  ?= python3
STORE   := store/catalog.rl
# Engine pin (M4): the embedded engine (`relate_db`) version this repository
# is tested against. Bumping it is a dependency change — the procedure lives
# in docs/versions.md (recreate .venv, full verify + golden + check-claims,
# CI green) and `make check-claims` fails while the pin and that page disagree.
RELATE_DB_VERSION := 1.2.0

.PHONY: all setup venv data store check-store check-committed verify demo viewer report simulate-ui import-sample benchmark benchmark-update golden golden-update check-claims check-external clean

all: verify

setup:
	@$(PYTHON) -c 'import sys; sys.exit("Cascade requires Python 3.9 or newer") if sys.version_info < (3, 9) else None'
	@test -x .venv/bin/python || $(MAKE) --no-print-directory venv
	@$(RELATE) --version >/dev/null 2>&1 || { \
	  echo "The embedded Relate client is not usable. Run 'make venv'" >&2; \
	  exit 1; }

venv:
	@$(PYTHON) -m venv .venv
	@.venv/bin/pip install -q relate_db==$(RELATE_DB_VERSION)
	@echo "created .venv with the embedded relate_db client (relate_db $(RELATE_DB_VERSION))" >&2

data:
	$(PYTHON) scripts/generate_data.py

# Refuses to delete a store this repository did not commit: the file must be
# tracked and match HEAD (escape: FORCE=1) — rationale in docs/limitations.md.
store: setup data
	@mkdir -p store
	@if [ -f "$(STORE)" ] && [ "$(FORCE)" != "1" ] && git rev-parse --is-inside-work-tree >/dev/null 2>&1; then \
	  git cat-file -e "HEAD:$(STORE)" 2>/dev/null && git diff --quiet HEAD -- "$(STORE)" 2>/dev/null || { \
	    echo "== store: refusing to delete $(STORE): it is not this repository's committed file =="; \
	    echo "==          a verification run must not destroy data it did not generate. Move =="; \
	    echo "==          your file aside — or re-run with FORCE=1 if replacing it is intentional. =="; \
	    exit 1; \
	  }; \
	fi
	@echo "rebuilding $(STORE) — this replaces whatever is in the file (explicit target)"
	@rm -rf $(STORE)
	$(RELATE) query --database $(STORE) --write < data/load.cypher
	$(PYTHON) scripts/normalize_store.py $(STORE)
	@echo "built $(STORE)"

# Check the committed store read-only before exercising a disposable test store.
check-committed: setup
	@RELATE=$(RELATE) bash scripts/check-committed.sh $(STORE)

# Non-destructive consumption (critique, 29.11): report/demo/viewer used to
# depend on `store`, which deletes and rebuilds store/catalog.rl — a standard
# report command could replace the user's own data with the synthetic catalog.
# Reading must not write: these targets only require the file to exist;
# rebuilding is the explicit `make store` verb.
check-store: setup
	@test -f $(STORE) || { \
	  echo "store/catalog.rl is missing." >&2; \
	  echo "Run 'make store' to build the synthetic catalog." >&2; \
	  exit 1; }

# Build and test only in a disposable store. A failure exits non-zero on the
# first run; repeat explicitly when investigating a suspected transient.
verify: setup check-committed
	@RELATE=$(RELATE) PYTHON=$(PYTHON) bash scripts/with_test_store.sh bash scripts/verify.sh

demo: setup check-store
	@RELATE=$(RELATE) PYTHON=$(PYTHON) bash scripts/demo.sh $(STORE)

viewer: setup check-store
	$(PYTHON) scripts/build_viewer.py

simulate-ui: setup check-store
	$(RELATE) simulate-ui --database $(STORE)

import-sample: setup
	$(RELATE) import-csv \
	  --catalog examples/import/catalog.csv \
	  --relationships examples/import/relationships.csv \
	  --database store/imported/sample.rl \
	  --source-name "CC0 sample catalog with one injected price-floor defect" \
	  --source-url "https://csvtodashboard.com/sample-products-csv"

# Runs the benchmark exactly the way CI does: raw results go outside the tree.
# The committed `results/latest.json` and `DEVPOST-SUMMARY.md` are a snapshot of
# one recorded run — regenerating them on every `make benchmark` dirtied two
# tracked files while README asserts a clean tree.
benchmark: setup
	@.venv/bin/python benchmark/run.py --output "$${TMPDIR:-/tmp}/cascade-benchmark.json"
	@echo "raw results written to $${TMPDIR:-/tmp}/cascade-benchmark.json (tracked snapshot untouched)"

# Deliberately refresh the committed evidence; review `git diff benchmark` after.
benchmark-update: setup
	@.venv/bin/python benchmark/run.py
	@echo "wrote benchmark/results/latest.json and DEVPOST-SUMMARY.md — review 'git diff benchmark' before committing"

report: setup check-store
	@RELATE=$(RELATE) PYTHON=$(PYTHON) bash scripts/report.sh $(STORE)

# --- Golden fixtures (P0.1): the parity anchor for every refactor pass. ---
# `make golden`        — compares fresh outputs against the committed snapshots.
# `make golden-update` — refreshes snapshots (only after an INTENTIONAL change;
#                        review `git diff tests/golden` before committing).
golden: setup
	@RELATE=$(RELATE) PYTHON=$(PYTHON) bash scripts/with_test_store.sh bash scripts/golden.sh check

golden-update: setup
	@RELATE=$(RELATE) PYTHON=$(PYTHON) bash scripts/with_test_store.sh bash scripts/golden.sh update

check-claims: setup check-store
	@RELATE=$(RELATE) PYTHON=$(PYTHON) bash scripts/check_claims.sh "$(STORE)"

# The surfaces git cannot see: Devpost, dev.to, YouTube and the live GitHub
# README. Manual by design — CI must not depend on third-party availability,
# and this has to keep failing until someone pastes the corrected texts.
# See docs/updates.md for those texts.
check-external:
	@bash scripts/check_external.sh

# `clean` removes only what this repository does NOT track. It used to delete
# data/load.cypher, data/demo_params.json and viewer.html — all three are
# committed — which left a fresh clone broken: `make demo`, `make report` and
# `make check-claims` read data/demo_params.json, the README links viewer.html,
# and CI's clean-tree check went red. The same rule `make store` already states
# ("refuses to delete a store this repository did not commit") applies here.
# Regenerate tracked artifacts explicitly: `make data`, `make viewer`.
# `scripts/check_claims.sh` fails while any recipe names a tracked path.
clean:
	rm -rf .venv store/imported
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
	@echo "clean: removed .venv, store/imported/ and __pycache__"
	@echo "clean: tracked files are never deleted; 'make data' / 'make viewer' regenerate them"
