"""The web app answers only to its own address, and only to its own pages.

The web app has no sign-in: whoever reaches it can run cards, read what the
runs kept and export the secrets. It listens on this computer only, yet a
page from anywhere that is open in the same browser can still send it
requests. Two things are refused here, before any page or file is served:

- A request sent to a name that is not this computer's. A page elsewhere can
  have its own name point at ``127.0.0.1`` a moment after it was loaded, and
  the browser then lets it read everything the web app answers. Such a
  request names the other page's address as its host, never this computer's.
- A request that changes something, or opens the line the pages talk over,
  and says it comes from another address than the one it is sent to. A
  browser says where such a request comes from.
"""

import ipaddress
import socket
from collections.abc import Awaitable, Callable, Iterable, MutableMapping
from typing import Any
from urllib.parse import urlsplit

Scope = MutableMapping[str, Any]
Receive = Callable[[], Awaitable[MutableMapping[str, Any]]]
Send = Callable[[MutableMapping[str, Any]], Awaitable[None]]
App = Callable[[Scope, Receive, Send], Awaitable[None]]

REFUSED = (
    "Sentinel answers only to the address it runs at. To reach it by another "
    "name, start it with: sentinel ui --allow-host <name>"
)
# Requests that only read. Every other one, and the line the pages talk over,
# must come from a page of the web app itself.
_READS = ("GET", "HEAD", "OPTIONS")
# Where that line is: asked for step by step when the browser has no socket.
LINE = "/_nicegui_ws"


def host_name(host: str) -> str:
    """The name in a ``Host`` header, without its port: ``[::1]:8080`` is ``::1``."""
    host = host.strip().lower()
    if host.startswith("["):
        return host[1:].partition("]")[0]
    return host.rpartition(":")[0] if host.count(":") == 1 else host


def own_names(host: str = "", more: Iterable[str] = ()) -> frozenset[str]:
    """The names this computer goes by: ``localhost``, what the system calls
    it, the address the web app was started at, and any that were allowed by
    name."""
    names = {"localhost", host, *more}
    try:
        called = socket.gethostname()
        # The name it has on the network around it, too.
        names |= {called, socket.getfqdn(), f"{called.partition('.')[0]}.local"}
    except OSError:
        pass
    return frozenset(name.strip().lower().rstrip(".") for name in names if name.strip())


def is_own(name: str, names: frozenset[str]) -> bool:
    """True for a name that can only be this computer: a number of the
    network, which no page elsewhere can make its own, or one of its names."""
    name = name.rstrip(".")
    if not name:
        return False
    try:
        ipaddress.ip_address(name)
        return True
    except ValueError:
        return name in names


def refusal(
    method: str, host: str, origin: str, names: frozenset[str], line: bool = False
) -> str:
    """Why a request is refused; empty when it is let through.

    ``line`` says that it asks for the line the pages talk over, which is
    held to the rule of a request that changes something.
    """
    if not is_own(host_name(host), names):
        return REFUSED
    if not origin or (method.upper() in _READS and not line):
        return ""
    sender = urlsplit(origin)
    if origin == "null" or sender.netloc.lower() != host.strip().lower():
        return "Sentinel takes this only from its own pages."
    return ""


class OwnAddressOnly:
    """Refuses, with 403, what ``refusal`` refuses. It stands before the whole
    web app: its pages, its files, and the line its pages talk over."""

    def __init__(self, app: App, names: frozenset[str]) -> None:
        self._app = app
        self._names = names

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] not in ("http", "websocket"):
            await self._app(scope, receive, send)
            return
        headers = {
            name.decode("latin-1").lower(): value.decode("latin-1")
            for name, value in scope.get("headers", [])
        }
        socket_asked = scope["type"] == "websocket"
        line = socket_asked or str(scope.get("path", "")).startswith(LINE)
        why = refusal(
            str(scope.get("method", "GET")),
            headers.get("host", ""),
            headers.get("origin", ""),
            self._names,
            line,
        )
        if not why:
            await self._app(scope, receive, send)
            return
        if socket_asked:
            await send({"type": "websocket.close", "code": 1008})
            return
        body = why.encode()
        await send(
            {
                "type": "http.response.start",
                "status": 403,
                "headers": [
                    (b"content-type", b"text/plain; charset=utf-8"),
                    (b"content-length", str(len(body)).encode()),
                ],
            }
        )
        await send({"type": "http.response.body", "body": body})
