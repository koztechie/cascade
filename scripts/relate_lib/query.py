"""Query path for Cascade's `relate` compatibility command."""
import json
import sys

from .render import render


def usage(msg):
    print(json.dumps({"error": {"message": msg}}))
    sys.exit(2)


def version():
    from . import __version__
    try:
        import relate  # noqa: F401
    except ImportError:
        print("embedded Python client not installed; run: make venv",
              file=sys.stderr)
        sys.exit(1)
    print("cascade %s (embedded Python client; the engine pin is "
          "RELATE_DB_VERSION in the Makefile)" % __version__)
    sys.exit(0)


def parse_query_args(argv):
    db = None
    mode = "table"
    params = {}
    # Read-only by default, matching `serve --mcp` (which refuses writes whether
    # or not the flag is passed). Without this, `relate query --database
    # store/catalog.rl < queries/01_…` — the usage line printed in the query
    # files themselves — rewrote the committed store's shard ids and left a
    # dirty tree, contradicting "the committed store is opened read-only".
    # `make store` is the single writer and passes --write.
    read_only = True
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--read-only":
            read_only = True
        elif a == "--write":
            read_only = False
        elif a in ("--database", "-d"):
            i += 1
            if i >= len(argv):
                usage("--database needs a path")
            db = argv[i]
        elif a == "--param":
            i += 1
            if i >= len(argv) or "=" not in argv[i]:
                usage("--param needs NAME=VALUE")
            name, _, raw = argv[i].partition("=")
            try:
                params[name] = json.loads(raw)
            except (ValueError, json.JSONDecodeError):
                params[name] = raw
        elif a in ("--mode", "--format"):
            i += 1
            if i >= len(argv):
                usage("--mode needs a value")
            mode = argv[i]
        elif a in ("--json", "--csv", "--markdown"):
            mode = a.lstrip("-")
        elif a.startswith("-"):
            usage("unknown flag '%s' (shim supports: --database, --param, "
                  "--mode, --read-only, --write, --json, --csv, --markdown)"
                  % a)
        else:
            usage("unexpected argument '%s'" % a)
        i += 1
    if db is None:
        usage("missing --database")
    return db, mode, params, read_only


def split_statements(text):
    """Statements are one per line, terminated by ';' (our file convention).

    Comment lines (`// ...`) are dropped so the parser never sees them.
    """
    buf = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("//"):
            continue
        buf.append(line)
        if stripped.endswith(";"):
            stmt = "\n".join(buf).strip()
            if stmt.endswith(";"):
                stmt = stmt[:-1]
            yield stmt
            buf = []
    tail = "\n".join(buf).strip()
    if tail:
        yield tail


def run_query(argv):
    db, mode, params, read_only = parse_query_args(argv)
    script = sys.stdin.read()
    statements = list(split_statements(script))
    if not statements:
        usage("no statements on stdin")

    try:
        import relate
    except ImportError:
        print("embedded Python client not installed; run: make venv",
              file=sys.stderr)
        sys.exit(1)

    try:
        conn = relate.connect(db, read_only=read_only)
    except Exception as e:
        print(json.dumps({"error": {"message": str(e)}}))
        sys.exit(1)

    # Keep the LAST statement's result, not the last non-empty one. The old
    # `if rows:` guard skipped a trailing statement that matched nothing and
    # handed back the previous statement's rows, so a two-statement script whose
    # second query found no match silently reported the first query's answer.
    last_rows, last_cols = [], []
    for stmt in statements:
        try:
            cur = conn.execute(stmt, params or None)
            rows = cur.fetchall()
        except Exception as e:
            print(json.dumps({"error": {"message": str(e)}}))
            sys.exit(6)
        described = [d[0] for d in (cur.description or [])]
        last_rows, last_cols = rows, (list(rows[0].keys()) if rows else described)

    if last_rows:
        render(last_rows, last_cols, mode)
    elif mode == "table":
        print("(ok)")
    else:
        # json/csv/markdown must still produce a parseable empty result rather
        # than nothing at all: `json.load` on an empty string raises.
        render([], last_cols, mode)
    sys.exit(0)
