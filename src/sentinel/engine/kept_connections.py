"""Connections that stay open between requests, for the users of a load run.

Python's own opener asks for a new connection with every request. A browser or
an app does not: it keeps one open and asks again over it. With the handlers
here an opener does the same. Each belongs to one virtual user, which sends one
request at a time, so one connection to each server is enough.
"""

import ssl
import socket
from http.client import HTTPConnection, HTTPResponse, HTTPSConnection
from typing import Any
from urllib.error import URLError
from urllib.request import HTTPHandler, HTTPSHandler, Request

# Asked twice, these do what they do asked once, so they can be sent again
# when a server closed the connection just as they were sent.
_SAFE_TWICE = ("GET", "HEAD", "PUT", "DELETE", "OPTIONS")


class _Reply(HTTPResponse):
    """An answer that knows whether all of it was read.

    What is left unread would be taken for the start of the next answer.
    """

    left = False  # something of it may still be on its way

    def read(self, amt: int | None = None) -> bytes:
        """Read, and remember when that went wrong half-way."""
        try:
            return super().read(amt)
        except Exception:
            self.left = True
            raise

    def close(self) -> None:
        """Close, and remember when that was before the end."""
        self.left = self.left or not self.isclosed()
        super().close()

    def done(self) -> bool:
        """True when the connection is free for the next request.

        A status below 200 only announces the answer, which is still to come.
        """
        return self.status >= 200 and self.isclosed() and not self.left


def _still_open(connection: HTTPConnection) -> bool:
    """Whether a connection that is waiting can be used again.

    Nothing is to be read from it: an end means that the server closed it, and
    anything else is no answer to a request that was not sent yet.
    """
    sock = connection.sock
    if sock is None:
        return False
    try:
        sock.settimeout(0)
        # The plain socket under a secured one: only a look, nothing is taken.
        socket.socket.recv(sock, 1, socket.MSG_PEEK)
    except BlockingIOError:
        return True
    except OSError:
        return False
    return False


class KeptConnections:
    """The open connections of one user, one to each server."""

    def __init__(self, context: ssl.SSLContext | None = None) -> None:
        self._context = context
        self._open: dict[tuple[Any, ...], tuple[HTTPConnection, _Reply]] = {}
        # Requests sent a second time: the server may have had the first one
        # and dropped it, which one who tests it wants to know.
        self.resent = 0

    def handlers(self) -> list[Any]:
        """What an opener needs to use these connections."""
        return [_Http(self), _Https(self, self._context)]

    def close(self) -> None:
        """Close all of them."""
        for connection, _ in self._open.values():
            connection.close()
        self._open.clear()

    def ask(self, kind: Any, request: Request, **options: Any) -> _Reply:
        """Send a request over the open connection to its server, or a new one."""
        # Set by a proxy: the server behind it, and what the proxy is told.
        behind = getattr(request, "_tunnel_host", None)
        headers = dict(request.unredirected_hdrs)
        headers |= {k: v for k, v in request.headers.items() if k not in headers}
        headers = {name.title(): value for name, value in headers.items()}
        to_proxy = {}
        if behind and "Proxy-Authorization" in headers:
            to_proxy["Proxy-Authorization"] = headers.pop("Proxy-Authorization")
        server = (kind, request.host, behind)
        connection, before = self._open.pop(server, (None, None))
        if connection is not None and before is not None:
            if before.done() and _still_open(connection):
                try:
                    reply = self._send(connection, request, headers)
                    self._keep(server, connection, reply)
                    return reply
                except ConnectionError:
                    # Closed by the server at this very moment.
                    if request.get_method() not in _SAFE_TWICE:
                        raise
                    self.resent += 1
            connection.close()
        connection = kind(request.host, timeout=request.timeout, **options)
        connection.response_class = _Reply
        if behind:
            connection.set_tunnel(behind, headers=to_proxy)
        reply = self._send(connection, request, headers)
        self._keep(server, connection, reply)
        return reply

    def _keep(
        self, server: tuple[Any, ...], connection: HTTPConnection, reply: _Reply
    ) -> None:
        # Without a socket the server said that this was the last answer over
        # it: the answer reads what is left, and closes it.
        if connection.sock is not None:
            self._open[server] = (connection, reply)

    @staticmethod
    def _send(
        connection: HTTPConnection, request: Request, headers: dict[str, str]
    ) -> _Reply:
        try:
            if connection.sock is not None:
                connection.sock.settimeout(request.timeout)
            connection.request(
                request.get_method(),
                request.selector,
                request.data,  # type: ignore[arg-type]
                headers,
                encode_chunked=request.has_header("Transfer-encoding"),
            )
            reply: Any = connection.getresponse()
        except BaseException:
            connection.close()
            raise
        # As Python's own opener leaves an answer for the handlers after it.
        reply.url = request.full_url
        reply.msg = reply.reason
        return reply


def _asked(
    kept: KeptConnections, kind: Any, request: Request, **options: Any
) -> _Reply:
    try:
        return kept.ask(kind, request, **options)
    except OSError as error:
        raise URLError(error) from error


class _Http(HTTPHandler):
    def __init__(self, kept: KeptConnections) -> None:
        super().__init__()
        self._kept = kept

    def http_open(self, req: Request) -> Any:
        """Open an http address."""
        return _asked(self._kept, HTTPConnection, req)


class _Https(HTTPSHandler):
    def __init__(self, kept: KeptConnections, context: ssl.SSLContext | None) -> None:
        context = context or secured()
        super().__init__(context=context)
        self._kept, self._secured = kept, context

    def https_open(self, req: Request) -> Any:
        """Open an https address."""
        return _asked(self._kept, HTTPSConnection, req, context=self._secured)


def secured() -> ssl.SSLContext:
    """What https connections are checked with. Reading the certificates takes
    a while, so the users of a run share one."""
    context = ssl.create_default_context()
    # As Python's own opener has them.
    context.set_alpn_protocols(["http/1.1"])
    context.post_handshake_auth = True
    return context
