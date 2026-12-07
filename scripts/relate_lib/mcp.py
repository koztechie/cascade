"""stdio JSON-RPC loop for `relate serve --mcp stdio` (moved verbatim)."""
import json
import os
import subprocess
import sys
from pathlib import Path

from . import __version__
from .query import usage
from .tools import TOOLS, ToolError

SUPPORTED_PROTOCOL_VERSION = "2024-11-05"
MAX_MESSAGE_BYTES = 65_536
MAX_RESPONSE_BYTES = 1_048_576
# Budget for the isolated worker process, not just query time: it also absorbs
# interpreter boot, module import and opening the store. Measured on this
# machine (2 CPUs): readiness alone reaches 2.87 s at loadavg 15 and the walk
# itself reaches 6.32 s, so a 5 s budget could not hold a legitimately bounded
# call and killed it mid-run — the gate then reported that timeout as a data
# failure. 20 s is 2.5x the worst measured whole-worker wall time (8.14 s).
# The walk keeps its own, separate work bound (graph_walk.MAX_SECONDS).
TOOL_TIMEOUT_SECONDS = 20

ROOT = Path(__file__).resolve().parents[2]


def send(msg):
    sys.stdout.write(json.dumps(msg, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def send_error(message_id, code, message):
    send({
        "jsonrpc": "2.0",
        "id": message_id,
        "error": {"code": code, "message": message},
    })


def _request_lines(stream):
    """Read one bounded JSON-RPC line at a time and drain oversized lines."""
    read_size = MAX_MESSAGE_BYTES + 3
    while True:
        line = stream.readline(read_size)
        if not line:
            return
        oversized = len(line.rstrip(b"\r\n")) > MAX_MESSAGE_BYTES
        while not line.endswith(b"\n") and len(line) == read_size:
            oversized = True
            line = stream.readline(read_size)
            if not line:
                break
        yield None if oversized else line.rstrip(b"\r\n")


def _send_tool_result(message_id, text, is_error=False):
    result = {
        "jsonrpc": "2.0",
        "id": message_id,
        "result": {
            "content": [{"type": "text", "text": text}],
        },
    }
    if is_error:
        result["result"]["isError"] = True
    encoded = json.dumps(result, ensure_ascii=False)
    if len(encoded.encode("utf-8")) > MAX_RESPONSE_BYTES:
        result["result"]["content"] = [{
            "type": "text",
            "text": "tool response exceeds the 1 MiB protocol limit",
        }]
        result["result"]["isError"] = True
    send(result)


def _validate_tool_arguments(name, args):
    schema = TOOLS[name]["inputSchema"]
    properties = schema.get("properties", {})
    unknown = sorted(set(args) - set(properties))
    if unknown:
        raise ToolError("unknown argument(s): " + ", ".join(unknown))
    missing = sorted(set(schema.get("required", ())) - set(args))
    if missing:
        raise ToolError("missing argument(s): " + ", ".join(missing))


def _isolated_tool(database, name, args):
    worker = Path(__file__).with_name("mcp_worker.py")
    scripts = str(ROOT / "scripts")
    env = os.environ.copy()
    env["PYTHONPATH"] = os.pathsep.join(
        item for item in (scripts, env.get("PYTHONPATH", "")) if item)
    try:
        completed = subprocess.run(
            [sys.executable, str(worker),
             str(Path(database).expanduser().resolve()), name],
            input=json.dumps(args, ensure_ascii=False),
            capture_output=True,
            text=True,
            timeout=TOOL_TIMEOUT_SECONDS,
            cwd=str(ROOT),
            env=env,
        )
    except subprocess.TimeoutExpired as error:
        raise ToolError(
            "tool exceeded the %d-second execution limit"
            % TOOL_TIMEOUT_SECONDS) from error
    try:
        result = json.loads(completed.stdout)
    except json.JSONDecodeError as error:
        raise ToolError("isolated query worker returned invalid JSON") from error
    if not isinstance(result, dict):
        raise ToolError("isolated query worker returned an invalid result")
    if completed.returncode != 0:
        raise ToolError(result.get("error", "isolated query worker failed"))
    if not isinstance(result.get("text"), str):
        raise ToolError("isolated query worker returned an invalid result")
    return result["text"]


def mcp_loop(db):
    try:
        import relate
    except ImportError:
        print("embedded Python client not installed; run: make venv",
              file=sys.stderr)
        sys.exit(1)
    try:
        # The MCP interface is read-only by construction. The optional CLI
        # flag is accepted for compatibility, but never controls this guard.
        conn = relate.connect(db, read_only=True)
    except Exception as e:
        print(json.dumps({"error": {"message": str(e)}}))
        sys.exit(1)

    tool_names = ["read_cypher", "get_schema", "blast_radius",
                  "rejection_causes", "remediation", "simulate_change"]
    # The source connection is read-only; simulate_change writes only to its
    # own disposable copy and rolls that transaction back.

    try:
        for raw_line in _request_lines(sys.stdin.buffer):
            if raw_line is None:
                send_error(None, -32600,
                           "Request exceeds the 64 KiB limit")
                continue
            if not raw_line:
                continue
            try:
                msg = json.loads(raw_line.decode("utf-8"))
            except (UnicodeDecodeError, ValueError):
                send_error(None, -32700, "Parse error")
                continue
            if not isinstance(msg, dict):
                send_error(None, -32600, "Invalid Request")
                continue

            mid = msg.get("id")
            has_id = "id" in msg
            method = msg.get("method")
            if (msg.get("jsonrpc") != "2.0"
                    or not isinstance(method, str) or not method
                    or (has_id and type(mid) not in (str, int, type(None)))):
                send_error(mid if has_id else None, -32600, "Invalid Request")
                continue
            if method.startswith("notifications/"):
                if has_id:
                    send_error(mid, -32600,
                               "Notifications must not include an id")
                continue
            if not has_id:
                continue
            if "params" in msg and not isinstance(msg["params"], dict):
                send_error(mid, -32602,
                           "Invalid params: params must be an object")
                continue
            params = msg.get("params", {})

            if method == "initialize":
                client_version = params.get("protocolVersion",
                                            SUPPORTED_PROTOCOL_VERSION)
                if not isinstance(client_version, str):
                    send_error(mid, -32602,
                               "Invalid params: protocolVersion must be a string")
                    continue
                send({"jsonrpc": "2.0", "id": mid, "result": {
                    "protocolVersion": SUPPORTED_PROTOCOL_VERSION,
                    "capabilities": {"tools": {}},
                    "serverInfo": {"name": "cascade",
                                   "version": __version__},
                }})
            elif method == "ping":
                send({"jsonrpc": "2.0", "id": mid, "result": {}})
            elif method == "tools/list":
                send({"jsonrpc": "2.0", "id": mid, "result": {
                    "tools": [
                        {"name": name,
                         "description": TOOLS[name]["description"],
                         "inputSchema": TOOLS[name]["inputSchema"]}
                        for name in tool_names
                    ],
                }})
            elif method == "tools/call":
                name = params.get("name")
                args = params.get("arguments", {})
                if not isinstance(name, str) or not isinstance(args, dict):
                    send_error(mid, -32602,
                               "Invalid params: name and object arguments are required")
                    continue
                if name not in tool_names or name not in TOOLS:
                    _send_tool_result(
                        mid, "unknown tool: %s" % name, is_error=True)
                    continue
                try:
                    _validate_tool_arguments(name, args)
                    if name in {"read_cypher", "blast_radius"}:
                        text = _isolated_tool(db, name, args)
                    elif name == "simulate_change":
                        text = TOOLS[name]["fn"](db, args)
                    else:
                        text = TOOLS[name]["fn"](conn, args)
                    _send_tool_result(mid, text)
                except ToolError as error:
                    _send_tool_result(mid, str(error), is_error=True)
                except Exception as error:
                    _send_tool_result(
                        mid, "query error: %s" % error, is_error=True)
            else:
                send_error(mid, -32601, "Method not found")
    finally:
        conn.close()


def parse_serve_args(argv):
    transport = None
    db = None
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--mcp":
            i += 1
            if i >= len(argv):
                usage("--mcp needs a transport")
            transport = argv[i]
        elif a in ("--database", "-d"):
            i += 1
            if i >= len(argv):
                usage("--database needs a path")
            db = argv[i]
        elif a == "--read-only":
            pass
        elif a == "stdio":
            transport = transport or "stdio"
        elif a.isdigit():
            usage("the shim serves stdio only; use "
                  "'serve --mcp stdio --database PATH'")
        elif a.startswith("-"):
            usage("unknown serve option '%s' (shim supports: --mcp, "
                  "--database, --read-only)" % a)
        else:
            usage("unexpected argument '%s'" % a)
        i += 1
    if transport != "stdio":
        usage("the shim serves stdio only; use "
              "'serve --mcp stdio --database PATH'")
    if db is None:
        usage("serve requires --database")
    return db
