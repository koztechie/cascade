#!/usr/bin/env python3
"""Cascade's `relate` command, backed by the embedded Python client.

Cascade deliberately uses one pinned engine through `relate_db`; a separately
installed `relate` executable is not required.

Supported surface (all Cascade needs):

    relate query --database PATH [--param NAME=VALUE]... [--mode MODE]
        [--read-only | --write]
        < script.cypher        # statements separated by ';' at end of line
        # read-only is the default; `--write` exists for `make store` only
     relate serve --mcp stdio --database PATH [--read-only]
     relate simulate-change --database PATH [--proposal JSON | --proposal-file PATH]
     relate compare-changes --database PATH [--proposals-file PATH]
      relate import-csv --catalog PATH --relationships PATH [--database PATH]
      relate neighbourhood --database PATH --sku SKU [--mode MODE]
     relate simulate-ui --database PATH [--port PORT]
    relate --version

Exit codes: 0 ok, 2 usage error, 6 statement rejected.

Public entry point (pass R4): this file stays the stable entry point that
`bin/relate` execs; the implementation now lives in the relate_lib package
(render / query / tools / mcp). The public flags, exit codes and JSON shapes
above are kept; `--write` was added as the explicit opt-in for the one writer
(`make store`), and `query` now defaults to read-only. Each is asserted by the
verify gates and the golden fixtures.
"""
import sys

from relate_lib.mcp import mcp_loop, parse_serve_args
from relate_lib.import_csv import run_import_cli
from relate_lib.graph_walk import run_neighbourhood_cli
from relate_lib.query import run_query, usage, version
from relate_lib.simulation import run_compare_cli, run_simulate_cli
from relate_lib.web import run_simulation_ui


def main():
    argv = sys.argv[1:]
    if not argv:
        usage("missing command")
    cmd = argv[0]
    if cmd in ("--version", "-V", "version"):
        version()
    elif cmd == "query":
        run_query(argv[1:])
    elif cmd == "serve":
        db = parse_serve_args(argv[1:])
        mcp_loop(db)
    elif cmd == "simulate-change":
        run_simulate_cli(argv[1:])
    elif cmd == "compare-changes":
        run_compare_cli(argv[1:])
    elif cmd == "import-csv":
        run_import_cli(argv[1:])
    elif cmd == "neighbourhood":
        run_neighbourhood_cli(argv[1:])
    elif cmd == "simulate-ui":
        run_simulation_ui(argv[1:])
    else:
        usage("unsupported command '%s' (this shim supports: query, serve, "
              "simulate-change, compare-changes, import-csv, neighbourhood, "
              "simulate-ui)" % cmd)


if __name__ == "__main__":
    main()
