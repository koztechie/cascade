#!/usr/bin/env bash
# Golden fixtures (P0.1) — the parity anchor for every refactor pass.
#
#   scripts/golden.sh check    compare fresh outputs against tests/golden/
#   scripts/golden.sh update   refresh the snapshots (only after an
#                              INTENTIONAL change; review `git diff tests/golden`)
#
# Design notes:
# - Fixtures are captured through the same command substitution used for
#   comparison, so trailing-newline handling is identical on both sides.
set -euo pipefail

RELATE="${RELATE:-./bin/relate}"
MODE="${1:-check}"
STORE="${2:-${STORE:-store/catalog.rl}}"
PARAMS="${PARAMS:-data/demo_params.json}"
LOAD_SCRIPT="${LOAD_SCRIPT:-data/load.cypher}"
GOLDEN=tests/golden

case "$MODE" in
  check|update) ;;
  *) echo "usage: golden.sh [check|update] [store-path]" >&2; exit 2 ;;
esac

# Capturing with `$(...)` under `set -e` used to abort this script before the
# captured output was printed: the `FAIL nn:` lines live on stdout, they were
# stored in a variable, and the non-zero exit killed the script — so a failing
# gate surfaced as a bare `make: *** [Makefile:98: golden] Error 1` with no
# cause at all. Capture the status explicitly and print the captured output
# when the sub-command fails, so the gate that broke is visible.
capture() { # <variable-name> <command...>
  local __var="$1" __status=0 __out=""
  shift
  __out=$("$@") || __status=$?
  if [ "$__status" -ne 0 ]; then
    printf '%s\n' "$__out"
    echo "== golden: FAILED while running: $* ==" >&2
    exit "$__status"
  fi
  printf -v "$__var" '%s' "$__out"
}

capture demo_out   env RELATE="$RELATE" PARAMS="$PARAMS" bash scripts/demo.sh "$STORE"
capture report_out env RELATE="$RELATE" PARAMS="$PARAMS" bash scripts/report.sh "$STORE"
capture verify_out env RELATE="$RELATE" PARAMS="$PARAMS" LOAD_SCRIPT="$LOAD_SCRIPT" \
  bash scripts/verify.sh "$STORE"

if [ "$MODE" = "update" ]; then
  mkdir -p "$GOLDEN"
  printf '%s\n' "$demo_out" > "$GOLDEN/demo.txt"
  printf '%s\n' "$report_out" > "$GOLDEN/report.md"
  printf '%s\n' "$verify_out" > "$GOLDEN/verify.txt"
  echo "golden fixtures updated — review 'git diff tests/golden' before committing"
  exit 0
fi

fail=0
check() { # golden-file-name, actual-output
  if ! printf '%s\n' "$2" | diff -u "$GOLDEN/$1" -; then
    echo "GOLDEN FAIL: $1 output drifted"
    fail=1
  fi
}
check demo.txt "$demo_out"
check report.md "$report_out"
check verify.txt "$verify_out"

if [ "$fail" -ne 0 ]; then
  echo "== golden: FAILED =="
  exit 1
fi
echo "== golden: OK =="
