"""Isolated, read-only worker for bounded MCP graph queries."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from relate_lib.graph_walk import bounded_neighbourhood  # noqa: E402
from relate_lib.tools import TOOLS, ToolError  # noqa: E402


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 2 or argv[1] not in {
            "read_cypher", "blast_radius", "neighbourhood"}:
        print(json.dumps({"error": "invalid isolated MCP worker request"}))
        return 2

    try:
        args = json.load(sys.stdin)
        if not isinstance(args, dict):
            raise ToolError("tool arguments must be an object")
        import relate
        conn = relate.connect(argv[0], read_only=True)
        try:
            if argv[1] == "neighbourhood":
                text = json.dumps(
                    bounded_neighbourhood(conn, args.get("sku")),
                    ensure_ascii=False,
                    default=str,
                )
            else:
                text = TOOLS[argv[1]]["fn"](conn, args)
        finally:
            conn.close()
    except ToolError as error:
        print(json.dumps({"error": str(error)}, ensure_ascii=False))
        return 2
    except Exception as error:
        print(json.dumps(
            {"error": "query error: %s" % error}, ensure_ascii=False))
        return 3

    if len(text.encode("utf-8")) > 512_000:
        print(json.dumps({
            "error": "tool response exceeds the 512 KiB result limit"
        }, ensure_ascii=False))
        return 2
    print(json.dumps({"text": text}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
