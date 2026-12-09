"""What the proxy loads, to hand every request and its answer to Sentinel.

``mitmdump`` runs this file with a Python of its own, so nothing of Sentinel
is imported here and only the standard library is used. Each exchange is
written as one line: the word ``SENTINEL`` and the exchange as JSON. Sentinel
reads those lines from the program's output.
"""

import json
import os
import signal
import sys
import threading
import time
from typing import Any

MARK = "SENTINEL "
# Names the Sentinel that started the proxy, by the number of its process.
OWNER_VARIABLE = "SENTINEL_PROXY_OWNER"
# What Windows is asked for: leave to wait for a program, and no end to it.
_MAY_WAIT = 0x00100000
_FOR_EVER = 0xFFFFFFFF
BODY_LIMIT = int(os.environ.get("SENTINEL_BODY_LIMIT", "64000"))
# The kinds of content that are text a person can read.
_TEXT = (
    "text/",
    "json",
    "xml",
    "javascript",
    "x-www-form-urlencoded",
    "graphql",
    "html",
    "csv",
    "yaml",
)


def wait_until_gone(owner: int) -> bool:
    """Wait until the program with this number has ended; False when it
    cannot be watched, and so nothing is known about it.

    Elsewhere a program whose parent has ended gets another parent, which is
    seen by asking who the parent is. On Windows the answer never changes, so
    Windows itself is asked to say when the program ends.
    """
    if os.name != "nt":
        while os.getppid() == owner:
            time.sleep(2)
        return True
    import ctypes  # pylint: disable=import-outside-toplevel

    kernel = getattr(ctypes, "windll").kernel32
    kernel.OpenProcess.restype = ctypes.c_void_p
    kernel.OpenProcess.argtypes = (ctypes.c_uint32, ctypes.c_int, ctypes.c_uint32)
    kernel.WaitForSingleObject.argtypes = (ctypes.c_void_p, ctypes.c_uint32)
    kernel.CloseHandle.argtypes = (ctypes.c_void_p,)
    handle = kernel.OpenProcess(_MAY_WAIT, False, owner)
    if not handle:
        return False
    kernel.WaitForSingleObject(handle, _FOR_EVER)
    kernel.CloseHandle(handle)
    return True


def _leave_with(owner: int) -> None:
    """Stop when the program that started this one is gone: nobody reads on.

    Without this a proxy would outlive a Sentinel that was killed, and keep
    its port.
    """
    if wait_until_gone(owner):
        os.kill(os.getpid(), signal.SIGTERM)


def owner_pid() -> int:
    """The Sentinel this proxy reads for: the program that started it.

    On Windows the proxy is started by a small program of its own, which is
    its parent, so there Sentinel names itself.
    """
    named = os.environ.get(OWNER_VARIABLE, "")
    return int(named) if os.name == "nt" and named.isdigit() else os.getppid()


def load(loader: Any) -> None:
    """The proxy has loaded this file."""
    del loader
    threading.Thread(target=_leave_with, args=(owner_pid(),), daemon=True).start()


def _write(record: dict[str, Any]) -> None:
    sys.stdout.write(MARK + json.dumps(record, default=str) + "\n")
    sys.stdout.flush()


def _body(message: Any) -> tuple[str, bool, bool]:
    """A body as text, whether it was cut, and whether it is not text at all."""
    raw = message.raw_content or b""
    if not raw:
        return "", False, False
    kind = str(message.headers.get("content-type", "")).lower()
    try:
        if not kind:
            text = raw.decode("utf-8")
        elif any(part in kind for part in _TEXT):
            text = message.get_text(strict=False) or ""
        else:
            return "", False, True
    except ValueError:
        return "", False, True
    return text[:BODY_LIMIT], len(text) > BODY_LIMIT, False


def _headers(message: Any) -> list[list[str]]:
    return [[str(name), str(value)] for name, value in message.headers.items(True)]


def _client(connection: Any) -> str:
    """The address a request came from: which device asked."""
    peer = getattr(connection, "peername", None) or ("",)
    return str(peer[0])


def _record(flow: Any) -> dict[str, Any]:
    asked, answer = flow.request, flow.response
    body, cut, binary = _body(asked)
    record: dict[str, Any] = {
        "started": asked.timestamp_start,
        "method": asked.method,
        "url": asked.pretty_url,
        "http": asked.http_version,
        "client": _client(flow.client_conn),
        "request_headers": _headers(asked),
        "request_body": body,
        "request_cut": cut,
        "request_binary": binary,
        "request_size": len(asked.raw_content or b""),
    }
    if answer is not None:
        body, cut, binary = _body(answer)
        ended = answer.timestamp_end or answer.timestamp_start or time.time()
        record |= {
            "status": answer.status_code,
            "reason": answer.reason,
            "headers": _headers(answer),
            "body": body,
            "cut": cut,
            "binary": binary,
            "size": len(answer.raw_content or b""),
            "ms": max(0, round((ended - asked.timestamp_start) * 1000)),
        }
    if flow.error is not None:
        record["error"] = str(flow.error)
    return record


def response(flow: Any) -> None:
    """A request was answered."""
    _write(_record(flow))


def error(flow: Any) -> None:
    """A request got no answer: the server was not reached, or it hung up."""
    _write(_record(flow))


def tls_failed_client(data: Any) -> None:
    """A device refused the proxy's certificate, so its request stayed unread."""
    context = data.context
    host = context.client.sni or str((context.server.address or ("",))[0])
    _write(
        {
            "started": time.time(),
            "untrusted": host,
            "client": _client(context.client),
            "error": str(getattr(data.conn, "error", "") or ""),
        }
    )
