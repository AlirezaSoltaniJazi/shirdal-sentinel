"""The bundled demo site: a safe target for the example cards.

It serves the pages of a small record shop and, under ``/api/``, the shop's
API, so web cards, API cards and cards that use both have something to run
against.
"""

import json
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, urlsplit

from sentinel.demo_api import Shop

DEMO_HOST = "127.0.0.1"
DEMO_PORT = 8765
SITE_DIR = Path(__file__).parent / "demo_site"
_API = "/api/"


class _ShopHandler(SimpleHTTPRequestHandler):
    """Serves the pages, and answers the requests to the shop's API."""

    def _api(self) -> bool:
        """Answer a request to the API; False when the address is a page's."""
        parts = urlsplit(self.path)
        if not parts.path.startswith(_API):
            return False
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length) if length > 0 else b""
        shop: Shop = getattr(self.server, "shop")
        reply = shop.answer(
            self.command, parts.path, dict(parse_qsl(parts.query)), self.headers, body
        )
        content = b"" if reply.data is None else json.dumps(reply.data).encode()
        self.send_response(reply.status)
        if content:
            self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        for name, value in reply.headers.items():
            self.send_header(name, value)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(content)
        return True

    def do_GET(self) -> None:  # pylint: disable=invalid-name
        """A page, or an answer of the API."""
        if not self._api():
            super().do_GET()

    def do_POST(self) -> None:  # pylint: disable=invalid-name
        """An answer of the API; pages take no POST."""
        if not self._api():
            self.send_error(405)

    def do_DELETE(self) -> None:  # pylint: disable=invalid-name
        """An answer of the API; pages cannot be deleted."""
        self.do_POST()


class _QuietHandler(_ShopHandler):
    """Serves the same without writing a line per request."""

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        """Say nothing."""


def demo_server(
    host: str = DEMO_HOST, port: int = DEMO_PORT, quiet: bool = False
) -> ThreadingHTTPServer:
    """A server for the demo pages and the shop's API, not started yet.

    Raises:
        OSError: When the address is already in use.
    """
    kind = _QuietHandler if quiet else _ShopHandler
    server = ThreadingHTTPServer((host, port), partial(kind, directory=str(SITE_DIR)))
    setattr(server, "shop", Shop())
    return server


def start_demo_site(
    host: str = DEMO_HOST, port: int = DEMO_PORT
) -> ThreadingHTTPServer | None:
    """Serve the demo site in the background until the program ends.

    Returns None when the address is taken, which is the case when the demo
    site, or anything else, already runs there.
    """
    try:
        server = demo_server(host, port, quiet=True)
    except OSError:
        return None
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server
