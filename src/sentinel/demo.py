"""The bundled demo site: a safe target for the example cards."""

import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

DEMO_HOST = "127.0.0.1"
DEMO_PORT = 8765
SITE_DIR = Path(__file__).parent / "demo_site"


class _QuietHandler(SimpleHTTPRequestHandler):
    """Serves the pages without writing a line per request."""

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        """Say nothing."""


def demo_server(
    host: str = DEMO_HOST, port: int = DEMO_PORT, quiet: bool = False
) -> ThreadingHTTPServer:
    """A server for the demo pages, not started yet.

    Raises:
        OSError: When the address is already in use.
    """
    kind = _QuietHandler if quiet else SimpleHTTPRequestHandler
    return ThreadingHTTPServer((host, port), partial(kind, directory=str(SITE_DIR)))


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
