#!/usr/bin/env python3
"""Tiny chat endpoint for the ask-your-docs bot. Stdlib only."""

from __future__ import annotations

import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))

from ask import DEFAULT_DOCS, answer_question

HOST = os.environ.get("ASK_DOCS_HOST", "127.0.0.1")
PORT = int(os.environ.get("ASK_DOCS_PORT", "8787"))
DOCS_DIR = Path(os.environ.get("DOCS_DIR", str(DEFAULT_DOCS)))


class Handler(BaseHTTPRequestHandler):
    def _send(self, code: int, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        if urlparse(self.path).path == "/health":
            self._send(200, {"ok": True})
            return
        self._send(404, {"error": "Use POST /chat"})

    def do_POST(self) -> None:  # noqa: N802
        if urlparse(self.path).path != "/chat":
            self._send(404, {"error": "Use POST /chat"})
            return
        length = int(self.headers.get("Content-Length") or 0)
        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8") or "{}")
            result = answer_question(str(payload.get("question") or ""), DOCS_DIR)
        except Exception as exc:  # keep the sample server easy to debug
            self._send(400, {"error": str(exc)})
            return
        self._send(200, result)

    def log_message(self, format: str, *args) -> None:  # noqa: A003
        sys.stderr.write("%s - %s\n" % (self.address_string(), format % args))


def main() -> None:
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"Ask-your-docs listening on http://{HOST}:{PORT}/chat")
    print(f"Docs folder: {DOCS_DIR}")
    server.serve_forever()


if __name__ == "__main__":
    main()
