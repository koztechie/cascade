"""Optional loopback-only browser UI for safe change simulations."""
import argparse
import errno
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from .simulation import (
    SimulationError,
    describe_store,
    search_products,
    simulate_change,
)

ROOT = Path(__file__).resolve().parents[2]
PAGE = ROOT / "templates" / "simulation.template.html"
MAX_BODY_BYTES = 16_384


def make_server(database, port):
    class Handler(BaseHTTPRequestHandler):
        def _send(self, status, payload, content_type):
            body = payload.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'none'; script-src 'unsafe-inline'; "
                "style-src 'unsafe-inline'; connect-src 'self'; "
                "form-action 'self'; base-uri 'none'; frame-ancestors 'none'; "
                "object-src 'none'")
            self.end_headers()
            self.wfile.write(body)

        def _send_json(self, status, payload):
            self._send(
                status, json.dumps(payload, ensure_ascii=False),
                "application/json; charset=utf-8")

        def _valid_origin(self):
            port = self.server.server_port
            expected_hosts = {
                "127.0.0.1:%d" % port,
                "localhost:%d" % port,
            }
            if self.headers.get("Host") not in expected_hosts:
                return False
            origin = self.headers.get("Origin")
            return not origin or origin in {
                "http://127.0.0.1:%d" % port,
                "http://localhost:%d" % port,
            }

        def do_GET(self):
            if not self._valid_origin():
                self._send(403, "Invalid local origin",
                           "text/plain; charset=utf-8")
                return
            path = urlsplit(self.path)
            if path.path == "/":
                try:
                    page = PAGE.read_text(encoding="utf-8")
                except OSError:
                    self._send(500, "UI template is unavailable",
                               "text/plain; charset=utf-8")
                    return
                self._send(200, page, "text/html; charset=utf-8")
                return
            if path.path == "/api/store":
                try:
                    self._send_json(200, describe_store(database))
                except SimulationError as error:
                    self._send_json(500, {"error": {"message": str(error)}})
                except Exception:
                    self.log_error("could not read local store metadata")
                    self._send_json(500, {
                        "error": {
                            "message": "The local store could not be read."
                        }
                    })
                return
            if path.path == "/api/products":
                query = parse_qs(path.query, keep_blank_values=True).get(
                    "q", [""])[0]
                try:
                    products = search_products(database, query)
                    self._send_json(200, {"products": products, "limit": 50})
                except SimulationError as error:
                    self._send_json(400, {"error": {"message": str(error)}})
                except Exception:
                    self.log_error("could not search local products")
                    self._send_json(500, {
                        "error": {
                            "message": "The local store could not be searched."
                        }
                    })
                return
            self._send(404, "Not found", "text/plain; charset=utf-8")

        def do_POST(self):
            if urlsplit(self.path).path != "/simulate":
                self._send(404, "Not found", "text/plain; charset=utf-8")
                return
            if not self._valid_origin():
                self._send(403, "Invalid local origin",
                           "text/plain; charset=utf-8")
                return
            if self.headers.get_content_type() != "application/json":
                self._send(415, "Expected application/json",
                           "text/plain; charset=utf-8")
                return
            try:
                length = int(self.headers.get("Content-Length", ""))
            except ValueError:
                length = 0
            if length < 1 or length > MAX_BODY_BYTES:
                self._send(413, "Request body must be 1–16 KiB",
                           "text/plain; charset=utf-8")
                return
            try:
                body = self.rfile.read(length)
                if len(body) != length:
                    raise SimulationError("request body ended unexpectedly")
                proposal = json.loads(body)
                result = simulate_change(database, proposal)
            except (UnicodeDecodeError, json.JSONDecodeError,
                    SimulationError) as error:
                self._send_json(400, {"error": {"message": str(error)}})
                return
            self._send_json(200, result)

        def log_message(self, format_string, *args):
            super().log_message(format_string, *args)

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def run_simulation_ui(argv):
    parser = argparse.ArgumentParser(
        prog="relate simulate-ui",
        description="Serve the change simulator on 127.0.0.1 only.")
    parser.add_argument("--database", "-d", required=True)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args(argv)
    if not 1 <= args.port <= 65535:
        parser.error("--port must be between 1 and 65535")
    try:
        server = make_server(args.database, args.port)
    except OSError as error:
        if error.errno == errno.EADDRINUSE:
            raise SystemExit(
                "simulate-ui: port %d is already in use.\n"
                "Another Cascade UI (or an old one) is still running. Pick a "
                "different port:\n"
                "  ./bin/relate simulate-ui --database %s --port %d"
                % (args.port, args.database, args.port + 100))
        raise
    print("Cascade simulation UI: http://127.0.0.1:%d/ (Ctrl-C to stop)" %
          server.server_port, flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
