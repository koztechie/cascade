"""Internal package for Cascade's `relate` compatibility command.

Public entry point stays `scripts/relate_compat.py` (invoked by bin/relate);
this package only organises its internals (pass R4):
  render.py  - output rendering (table/json/csv/markdown)
  query.py   - CLI flags, statement splitting, query execution, usage/version
  tools.py   - MCP tool implementations and the TOOLS registry
  mcp.py     - the stdio JSON-RPC loop

`__version__` is the single source of truth for Cascade's own identity: the MCP
`serverInfo.version` and `relate --version` both read it, and
`scripts/check_claims.sh` fails if the running server reports anything else.
Pre-1.0 signals that the CLI/MCP surface has no stability guarantee yet.
The engine version is a different thing and lives in the Makefile pin.
"""

__version__ = "0.1.0"
