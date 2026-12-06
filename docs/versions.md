# Runtime and supported tools

Cascade uses the embedded Python client for every command. `bin/relate` does
not look for or require a separately installed Relate executable.

## Required and tested versions

| Component | Requirement or tested version | Source |
| --- | --- | --- |
| Cascade | **0.1.0** — pre-release, no CLI/MCP stability guarantee claimed | `__version__` in `scripts/relate_lib/__init__.py` |
| Python | **3.9+** required by `relate_db`; CI uses **3.12**; local verification used **3.14.4** | PyPI package metadata; `.github/workflows/ci.yml` |
| `relate_db` | **1.2.0**, pinned | `RELATE_DB_VERSION` in `Makefile` |
| GNU Make | Required; local verification used **4.4.1** | `Makefile`; current Linux environment |
| Bash | Required; local verification used **5.3.9** | `scripts/*.sh`; current Linux environment |
| Git | Required for clone and the committed-store check | `make verify`, `scripts/check-committed.sh` |
| Python `venv` support | Required for the first-run `.venv` setup; some Linux distributions package it separately (for example, `python3-venv`) | `make venv` |

The project is verified on Linux x86_64. PyPI publishes a macOS ARM64 wheel for
`relate_db==1.2.0` ([release files](https://pypi.org/project/relate-db/1.2.0/#files)),
but a macOS ARM64 runtime environment was unavailable for this verification.
No ARM64 runtime test was performed or is claimed. Minimum GNU Make and Bash
versions are not separately claimed; the versions above are the confirmed
local versions.

## Updating the engine

1. Bump `RELATE_DB_VERSION` in the `Makefile`.
2. Recreate the virtual environment using the project's normal environment
   setup, then run `make verify`, `make benchmark`, `make golden` and
   `make check-claims`.
3. If output changes intentionally, run `make golden-update` and review
   `git diff tests/golden`. Do not refresh fixtures to hide an unexplained
   difference.
4. Update this table and wait for CI to pass on the same commit.

Keep dependency updates separate from behavior changes so regressions remain
easy to identify and reverse.
