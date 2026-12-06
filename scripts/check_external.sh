#!/usr/bin/env bash
# check-external — the surface `check-claims` deliberately cannot cover.
#
# `scripts/check_claims.sh` greps files INSIDE this repository. It has never
# looked at devpost.com, dev.to or YouTube, so every published number drifted
# while CI stayed green: the live Devpost story still says "Python 3.8+",
# "eleven gates", "five read-only tools", "476 rows" and links a
# `curl | bash` install the README forbids; the linked dev.to article still
# says "breaks 1 feed contract" and "3,730 relationships", which
# `check_claims.sh` itself refuses to print anywhere in this repo.
#
# This script closes that gap for the surfaces we do not control from git.
# Run it before every deadline; it is intentionally NOT in CI, because CI must
# not depend on third-party availability or flip red because someone else's
# site is down.
#
#   make check-external
#
# Exit 0 = the published surfaces agree with the repository. Anything else is a
# list of exact strings to fix, not a suggestion.
set -uo pipefail

here=$(cd "$(dirname "$0")/.." && pwd)
cd "$here"
fail=0
UA='Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122 Safari/537.36'

fetch() { # url -> body on stdout, or empty + non-zero
  curl -sSL --compressed --max-time 45 -A "$UA" -H 'Accept-Language: en' "$1" 2>/dev/null
}

say() { printf '%s\n' "$*"; }

# Strings that the repository has retracted. Every one of these still appearing
# on a published page is a contradiction a skeptical judge can print side by
# side with our README.
FORBIDDEN_DEVPOST=(
  'Python 3.8+'
  'relatedb.ai/install.sh'
  'Eleven verification gates'
  'eleven gates'
  'Five read-only MCP tools'
  'five read-only'
  '476 rows'
  '12–17 seconds'
)
FORBIDDEN_DEVTO=(
  'breaks 1 feed contract'
  'deadens 1 page'
  '3,730 relationships'
  'eleven gates'
  'ten tables and a recursive CTE.'
  'every row a route from the change to its consequence'
)

# Values the repository still claims; if a page stops carrying them the link
# or the claim itself has moved.
REQUIRED_DEVPOST=(
  'github.com/koztechie/cascade'
)

declare -a problems=()

check_forbidden() { # label, body-file, then the strings
  local label="$1" file="$2"; shift 2
  local needle
  for needle in "$@"; do
    if grep -qiF -- "$needle" "$file"; then
      problems+=("$label still publishes: “$needle”")
    fi
  done
}

check_reachable() { # url, expectation note
  local url="$1" note="$2" code
  code=$(curl -sSL -o /dev/null -w '%{http_code}' --max-time 45 -A "$UA" "$url" 2>/dev/null)
  if [ "$code" != "200" ]; then
    problems+=("HTTP $code at $url ($note)")
  fi
}

TMP=$(mktemp -d "${TMPDIR:-/tmp}/cascade-external.XXXXXX")
trap 'rm -rf "$TMP"' EXIT

say "== check-external: published surfaces vs this repository =="

say "-- fetching Devpost project page"
fetch 'https://devpost.com/software/cascade-kys6m8' > "$TMP/devpost.html" || true
if [ ! -s "$TMP/devpost.html" ]; then
  problems+=("could not fetch the Devpost project page — verify manually before the deadline")
else
  check_forbidden "Devpost story" "$TMP/devpost.html" "${FORBIDDEN_DEVPOST[@]}"
  for needle in "${REQUIRED_DEVPOST[@]}"; do
    grep -qiF -- "$needle" "$TMP/devpost.html" || \
      problems+=("Devpost story no longer links to $needle")
  done
  # Devpost renders a markdown table indented inside a list item as raw pipes.
  if grep -qF '| Nodes | Meaning |' "$TMP/devpost.html" ||
     grep -qF '| Node | Meaning |' "$TMP/devpost.html"; then
    problems+=("Devpost story renders the schema table as raw pipes (dedent it out of the list item)")
  fi
fi

say "-- fetching dev.to article"
fetch 'https://dev.to/koztechie/i-stopped-guessing-what-a-product-change-breaks-and-answered-it-with-one-cypher-question-1j5i' \
  > "$TMP/devto.html" || true
if [ ! -s "$TMP/devto.html" ]; then
  problems+=("could not fetch the dev.to article — verify manually before the deadline")
else
  check_forbidden "dev.to article" "$TMP/devto.html" "${FORBIDDEN_DEVTO[@]}"
fi

say "-- fetching the GitHub README as a judge sees it"
fetch 'https://raw.githubusercontent.com/koztechie/cascade/main/README.md' > "$TMP/gh-readme.md" || true
if [ ! -s "$TMP/gh-readme.md" ]; then
  problems+=("could not fetch the GitHub README")
else
  # The published README must be the local one: two live versions of this
  # project already coexisted once, and that is invisible to any git gate.
  if ! diff -q "$TMP/gh-readme.md" README.md >/dev/null; then
    problems+=("GitHub's README differs from the local README.md ($(diff -u "$TMP/gh-readme.md" README.md | grep -c '^[-+]') differing lines) — push, or restore the local copy")
  fi
  # Relative links the README relies on must exist upstream too.
  grep -oE '\]\([^)#h][^)]*\)' README.md | tr -d '()]' | sort -u | while read -r rel; do
    case "$rel" in http*) continue ;; esac
    code=$(curl -sSL -o /dev/null -w '%{http_code}' --max-time 45 \
      "https://github.com/koztechie/cascade/blob/main/$rel" 2>/dev/null)
    if [ "$code" != "200" ]; then
      printf '%s\n' "GitHub README link returns $code: $rel" >> "$TMP/linkfail"
    fi
  done
  if [ -s "$TMP/linkfail" ]; then
    while IFS= read -r line; do problems+=("$line"); done < "$TMP/linkfail"
  fi
fi

say "-- reachable media"
check_reachable 'https://youtu.be/EuO9WT4_lPc' 'the submitted demo video'
check_reachable 'https://github.com/koztechie/cascade' 'the repository'
check_reachable 'https://github.com/koztechie/cascade/actions/workflows/ci.yml/badge.svg' 'the CI badge'

say ""
if [ "${#problems[@]}" -eq 0 ]; then
  say "== check-external: OK — published surfaces match the repository =="
  exit 0
fi
say "check-external found ${#problems[@]} problem(s):"
# Distinguish "the published page is wrong and a corrected text already exists"
# from "nobody has prepared a fix". A check that only says FAIL gets ignored;
# each item names where its fix lives.
FIXED_BY_TEXT='docs/devpost-description.md|docs/updates.md|docs/devto-article.md'
for p in "${problems[@]}"; do
  printf '  - %s\n' "$p"
  case "$p" in
    *Devpost*) printf '      fix: paste docs/devpost-description.md (Story) — see docs/devpost-submission-form.md for the field map\n' ;;
    *dev.to*)   printf '      fix: append UPD #5 from docs/devto-article.md — do not rewrite the published body\n' ;;
    *"GitHub's README"*|*"GitHub README link"*) printf '      fix: commit and push, then re-run this script\n' ;;
    *)          printf '      fix: none prepared — decide this manually\n' ;;
  esac
done
say ""
say "Note: a string can be present AND already retracted by a published UPD;"
say "this script lists presence, not absence of a retraction. Read the latest"
say "UPD on the page before deciding anything further is needed."
exit 1
