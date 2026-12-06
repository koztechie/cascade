"""Run Cascade's tests outside the shell harness.

`make verify` passes a disposable store path on the command line and exports
`PARAMS`; the two test files that need those raised
`RuntimeError: pass the disposable store path` when run directly, so
`python3 tests/test_simulation.py` was a dead end for anyone trying to
reproduce one check.

This module supplies the missing context instead:

* `ensure_runtime()` moves execution onto `.venv/bin/python` when `relate_db`
  is not importable, because the ambient interpreter is not the pinned engine
  (`bin/relate` refuses to fall back to it for the same reason).
* `disposable_store()` uses the store the harness passed in, or builds a
  throwaway one from the committed generator.

It never reads, writes or replaces `store/catalog.rl`.
"""
import atexit
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
STORE = ROOT / "store" / "catalog.rl"
_BIN_RELATE = ROOT / "bin" / "relate"

for path in (str(ROOT / "scripts"), str(ROOT)):
    if path not in sys.path:
        sys.path.insert(0, path)


def ensure_runtime():
    """Re-exec under the pinned interpreter if `relate_db` is missing.

    Must be called before importing `relate_lib`: a system-wide `relate`
    package would be a different engine than the one this repository pins.

    The check compares `sys.prefix`, not `sys.executable` — `.venv/bin/python`
    and `python3` are both symlinks to the same interpreter binary, so resolving
    the executable collapses them and the re-exec would silently never happen.
    """
    try:
        import relate  # noqa: F401
        return
    except ImportError:
        pass
    venv_home = ROOT / ".venv"
    venv_python = venv_home / "bin" / "python"
    if not venv_python.is_file():
        sys.stderr.write(
            "relate_db is not installed and .venv is missing; run: make venv\n")
        raise SystemExit(2)
    if Path(sys.prefix).resolve() != venv_home.resolve():
        try:
            os.execv(str(venv_python), [str(venv_python)] + sys.argv)
        except OSError as error:  # execv only ever returns on failure
            sys.stderr.write("could not switch to .venv: %s\n" % error)
            raise SystemExit(2)
    sys.stderr.write("relate_db is not installed; run: make venv\n")
    raise SystemExit(2)


def take_store_argument(argv):
    """Return the harness's store path and remove it from `argv`, or None."""
    if len(argv) == 2 and argv[1] and not str(argv[1]).startswith("-"):
        candidate = Path(argv[1]).expanduser().resolve()
        if candidate.is_file():
            argv.pop()
            return candidate
    return None


def disposable_store(argv, needs_params=False):
    """Return `(store, params, owned)` for a test class.

    `owned` is True only when this call created the store, i.e. when the
    caller is responsible for nothing but letting `atexit` remove the temp dir.
    """
    harness_store = take_store_argument(argv)
    if harness_store is not None:
        params = os.environ.get("PARAMS") or str(ROOT / "data" / "demo_params.json")
        if not Path(params).is_file():
            raise SystemExit("PARAMS does not exist: %s" % params)
        return harness_store, params, False

    tempdir = Path(tempfile.mkdtemp(prefix="cascade-pytest."))
    atexit.register(shutil.rmtree, tempdir, ignore_errors=True)
    store = tempdir / "catalog.rl"
    params = tempdir / "demo_params.json"
    load = tempdir / "load.cypher"
    env = dict(
        os.environ,
        CASCADE_OUT=str(load),
        CASCADE_PARAMS_OUT=str(params),
    )
    subprocess.run(
        [sys.executable, str(SCRIPTS / "generate_data.py")],
        env=env, check=True, stdout=subprocess.DEVNULL)
    if not needs_params:
        # The test does not read the params file; drop it rather than pretend.
        params.unlink(missing_ok=True)
        params = ""
    with load.open("rb") as source:
        subprocess.run(
            [str(_BIN_RELATE), "query", "--database", str(store), "--write"],
            stdin=source, check=True, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL)
    subprocess.run(
        [sys.executable, str(SCRIPTS / "normalize_store.py"), str(store)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return store, params, True
