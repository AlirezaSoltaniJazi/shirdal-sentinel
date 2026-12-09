"""The network log: what a device asks of the internet, and what comes back.

A proxy stands between a device and the internet and hands every request,
with its answer, to Sentinel. The proxy is ``mitmdump`` of mitmproxy, run as
a program of its own: Sentinel starts it, reads what it writes, and stops it.

A secure request (HTTPS) can only be read when the device trusts the
certificate authority the proxy signs with. Sentinel makes one of its own,
once per person, under ``~/.sentinel/proxy``: a device that trusts it is open
to this computer's proxy and to nothing else.
"""

import hashlib
import json
import os
import shutil
import socket
import subprocess
import sys
import threading
import time
from collections import deque
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, urlsplit

from sentinel.i18n import later
from sentinel.config import DEFAULT_PROXY_PORT
from sentinel.devices import (
    follow_items,
    program_in,
    size_text,
    start_reading,
    stop_program,
)
from sentinel.network_addon import MARK, OWNER_VARIABLE
from sentinel.tokens import hide_tokens

DEFAULT_PORT = DEFAULT_PROXY_PORT
KEPT = 1000  # how many exchanges a proxy remembers
BODY_LIMIT = 64000  # how many characters of a body are kept
START_WAIT_S = 30.0
RUN_FILE = "network.har"  # the file a run keeps its device's network log in
ADDON = Path(__file__).with_name("network_addon.py")
PROGRAM = "mitmdump"
AUTHORITY_NAME = "Sentinel network log"
NOT_INSTALLED = (
    "The network log needs mitmproxy, which is not installed. Install it with "
    "'pip install \"shirdal-sentinel[network]\"' or 'brew install mitmproxy'."
)
UNTRUSTED = (
    "The app does not trust the proxy's certificate, so this request could "
    "not be read."
)
# Which answers a filter lets through, and how each choice reads on the page.
ANSWERS: dict[str, str] = {
    "": later("Every answer"),
    "2xx": later("2xx: went well"),
    "3xx": later("3xx: sent elsewhere"),
    "4xx": later("4xx: the request was wrong"),
    "5xx": later("5xx: the server failed"),
    "failed": later("Everything that went wrong"),
}
METHODS = ("GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS")
Pairs = tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class Exchange:  # pylint: disable=too-many-instance-attributes
    """One request a device sent, and the answer to it."""

    number: int = 0  # counts up as exchanges come in
    started: float = 0.0  # seconds since 1970
    method: str = ""
    url: str = ""
    status: int = 0  # 0: it got no answer
    reason: str = ""
    ms: int = 0
    size: int = 0  # bytes of the answer's body, as they came
    http: str = ""
    client: str = ""  # the address the request came from
    request_headers: Pairs = ()
    request_body: str = ""
    request_size: int = 0
    headers: Pairs = ()
    body: str = ""
    error: str = ""
    # What is known about the bodies: "cut", "binary", "request_cut",
    # "request_binary", and "untrusted" for a request that stayed unread.
    marks: frozenset[str] = field(default_factory=frozenset)

    @property
    def host(self) -> str:
        """The server the request went to."""
        return urlsplit(self.url).netloc

    @property
    def path(self) -> str:
        """The address without the server: the path and what was asked of it."""
        parts = urlsplit(self.url)
        return (parts.path or "/") + (f"?{parts.query}" if parts.query else "")

    @property
    def kind(self) -> str:
        """What the answer holds, in a word: ``json``, ``html``, ``png``."""
        full = self.header("content-type").split(";")[0].strip().lower()
        return full.rsplit("/", 1)[-1].replace("x-", "").split("+")[-1]

    @property
    def time(self) -> str:
        """When it was sent, by this computer's clock: ``14:03:07.512``."""
        return datetime.fromtimestamp(self.started).strftime("%H:%M:%S.%f")[:-3]

    @property
    def failed(self) -> bool:
        """True when it got no answer, or an answer that says it went wrong."""
        return bool(self.error) or self.status == 0 or self.status >= 400

    @property
    def outcome(self) -> str:
        """The status, or what happened in place of one."""
        if self.status:
            return str(self.status)
        return later("unread") if "untrusted" in self.marks else later("failed")

    def header(self, name: str, request: bool = False) -> str:
        """The value of a header of the answer, or of the request."""
        pairs = self.request_headers if request else self.headers
        return next((v for n, v in pairs if n.lower() == name.lower()), "")

    def text(self) -> str:
        """The exchange as one line."""
        took = f"{self.ms} ms" if self.status else self.error or "no answer"
        return (
            f"{self.time}  {self.method or '-':<7} {self.outcome:<6} "
            f"{self.host}{self.path}  {size_text(self.size)}  {took}"
        )

    def as_dict(self) -> dict[str, Any]:
        """The exchange in the shape the page that shows an exchange reads."""
        shown: dict[str, Any] = {
            "method": self.method,
            "url": self.url,
            "request_headers": dict(self.request_headers),
            "request_body": self.request_body,
        }
        if self.status:
            shown |= {
                "status": self.status,
                "reason": self.reason,
                "ms": self.ms,
                "size": self.size,
                "headers": dict(self.headers),
                "body": self.body,
                "cut": "cut" in self.marks,
            }
        return shown


def _pairs(raw: Any) -> Pairs:
    if not isinstance(raw, list):
        return ()
    return tuple((str(p[0]), str(p[1])) for p in raw if len(p) == 2)


def parse(line: str) -> Exchange | None:
    """One line the proxy wrote, as an exchange; None for any other line."""
    if not line.startswith(MARK):
        return None
    try:
        raw = json.loads(line[len(MARK) :])
    except ValueError:
        return None
    if not isinstance(raw, dict):
        return None
    if raw.get("untrusted"):
        return Exchange(
            started=float(raw.get("started") or 0),
            url=f"https://{raw['untrusted']}/",
            client=str(raw.get("client") or ""),
            error=UNTRUSTED,
            marks=frozenset({"untrusted"}),
        )
    names = ("cut", "binary", "request_cut", "request_binary")
    return Exchange(
        started=float(raw.get("started") or 0),
        method=str(raw.get("method") or ""),
        url=str(raw.get("url") or ""),
        status=int(raw.get("status") or 0),
        reason=str(raw.get("reason") or ""),
        ms=int(raw.get("ms") or 0),
        size=int(raw.get("size") or 0),
        http=str(raw.get("http") or ""),
        client=str(raw.get("client") or ""),
        request_headers=_pairs(raw.get("request_headers")),
        request_body=str(raw.get("request_body") or ""),
        request_size=int(raw.get("request_size") or 0),
        headers=_pairs(raw.get("headers")),
        body=str(raw.get("body") or ""),
        error=str(raw.get("error") or ""),
        marks=frozenset(name for name in names if raw.get(name)),
    )


@dataclass(frozen=True)
class Filter:
    """Which exchanges of a network log are wanted."""

    host: str = ""  # a part of the server's name
    method: str = ""
    answer: str = ""  # a key of ANSWERS
    words: str = ""  # each must be in the address or in a body

    def takes(self, exchange: Exchange) -> bool:
        """True when the exchange passes every part of the filter."""
        if self.host and self.host.lower() not in exchange.host.lower():
            return False
        if self.method and self.method.upper() != exchange.method.upper():
            return False
        if self.answer == "failed" and not exchange.failed:
            return False
        if self.answer and self.answer != "failed":
            if exchange.status // 100 != int(self.answer[0]):
                return False
        if not self.words.strip():
            return True
        searched = "\n".join(
            (exchange.url, exchange.request_body, exchange.body, exchange.error)
        ).lower()
        return all(word in searched for word in self.words.lower().split())


@dataclass(frozen=True)
class Authority:
    """The certificate authority the proxy signs with, kept in one folder.

    The names of the files are the ones mitmproxy looks for in its folder.
    """

    folder: Path

    @property
    def certificate(self) -> Path:
        """The certificate a device has to trust. It holds nothing secret."""
        return self.folder / "mitmproxy-ca-cert.pem"

    @property
    def key(self) -> Path:
        """The private key with the certificate. It never leaves this computer."""
        return self.folder / "mitmproxy-ca.pem"

    def ensure(self) -> str:
        """Make the authority when there is none; returns why it could not."""
        if self.certificate.is_file() and self.key.is_file():
            return ""
        try:
            key, certificate = _new_authority()
            self.folder.mkdir(parents=True, exist_ok=True)
            self.key.touch(mode=0o600)
            self.key.write_bytes(key + certificate)
            self.certificate.write_bytes(certificate)
        except (OSError, ValueError) as error:
            return f"The proxy's certificate could not be made: {error}"
        return ""

    def _loaded(self) -> Any:
        from cryptography import x509

        return x509.load_pem_x509_certificate(self.certificate.read_bytes())

    def fingerprint(self) -> bytes:
        """The SHA-256 of the certificate: what an iOS device knows it by."""
        from cryptography.hazmat.primitives import hashes

        return bytes(self._loaded().fingerprint(hashes.SHA256()))

    def android_name(self) -> str:
        """The file name Android keeps this certificate under: ``2fab5006.0``.

        Android names a trusted certificate by a short hash of its subject,
        the one ``openssl x509 -subject_hash_old`` prints.
        """
        subject = self._loaded().subject.public_bytes()
        # Not for security: this is the naming scheme Android's store uses.
        digest = hashlib.md5(subject, usedforsecurity=False).digest()
        return f"{int.from_bytes(digest[:4], 'little'):08x}.0"


def _new_authority() -> tuple[bytes, bytes]:
    """A new private key and its own certificate, both as PEM."""
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name(
        [
            x509.NameAttribute(NameOID.COMMON_NAME, AUTHORITY_NAME),
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Sentinel"),
        ]
    )
    now = datetime.now(UTC)
    usage = x509.KeyUsage(
        digital_signature=False,
        content_commitment=False,
        key_encipherment=False,
        data_encipherment=False,
        key_agreement=False,
        key_cert_sign=True,
        crl_sign=True,
        encipher_only=False,
        decipher_only=False,
    )
    certificate = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(days=2))
        .not_valid_after(now + timedelta(days=3650))
        .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
        .add_extension(usage, critical=True)
        .add_extension(
            x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False
        )
        .add_extension(
            x509.SubjectKeyIdentifier.from_public_key(key.public_key()), critical=False
        )
        .sign(key, hashes.SHA256())
    )
    return (
        key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.TraditionalOpenSSL,
            serialization.NoEncryption(),
        ),
        certificate.public_bytes(serialization.Encoding.PEM),
    )


def default_authority(home: Path | None = None) -> Authority:
    """This person's authority: one for every project on this computer."""
    return Authority((home or Path.home()) / ".sentinel" / "proxy")


def find_program() -> str | None:
    """Where ``mitmdump`` is: beside Sentinel's own Python first, then anywhere."""
    beside = program_in(Path(sys.executable).parent, PROGRAM)
    return str(beside) if beside else shutil.which(PROGRAM)


def port_free(port: int, host: str = "127.0.0.1") -> bool:
    """True when nothing listens at this port of this computer."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            probe.bind((host, port))
        except OSError:
            return False
    return True


def free_port() -> int:
    """A port of this computer that nothing listens at right now."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


def answers(port: int, host: str = "127.0.0.1") -> bool:
    """True when something listens at this port of this computer."""
    try:
        with socket.create_connection((host, port), timeout=0.5):
            return True
    except OSError:
        return False


def own_address() -> str:
    """The address other devices on the network reach this computer at."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        try:
            # Nothing is sent: this only asks which address would be used.
            probe.connect(("192.0.2.1", 9))
            return str(probe.getsockname()[0])
        except OSError:
            return "127.0.0.1"


class Proxy:  # pylint: disable=too-many-instance-attributes
    """The proxy, and the exchanges it has read.

    The proxy's output is read by a thread of its own, so the page that shows
    the exchanges and the run that keeps them only ever ask for the ones they
    have not seen.
    """

    def __init__(
        self,
        port: int = DEFAULT_PORT,
        authority: Authority | None = None,
        open_to_network: bool = False,
        opener: Callable[..., Any] = subprocess.Popen,
        program: str | None = None,
    ) -> None:
        self.port = port
        self.authority = authority or default_authority()
        # False: only this computer and the devices it runs can use the proxy.
        self.open_to_network = open_to_network
        self.problem = ""
        self._opener = opener
        self._program = program
        self._exchanges: deque[Exchange] = deque(maxlen=KEPT)
        self._lock = threading.Lock()
        self._count = 0
        self._process: Any = None
        self._said: deque[str] = deque(maxlen=20)
        self._unread: dict[str, float] = {}
        self._reader: threading.Thread | None = None

    @property
    def running(self) -> bool:
        """True while the proxy runs."""
        return self._process is not None and self._process.poll() is None

    @property
    def host(self) -> str:
        """The address the proxy listens at."""
        return "0.0.0.0" if self.open_to_network else "127.0.0.1"  # nosec B104

    def command(self, program: str) -> list[str]:
        """The proxy program with everything it is started with."""
        return [
            program,
            "--quiet",
            "--listen-host",
            self.host,
            "--listen-port",
            str(self.port),
            "--set",
            f"confdir={self.authority.folder}",
            "--scripts",
            str(ADDON),
        ]

    def start(self, wait_s: float = START_WAIT_S) -> str:
        """Start the proxy and wait until it listens; returns why it could not."""
        if self.running:
            return ""
        program = self._program or find_program()
        if program is None:
            self.problem = NOT_INSTALLED
            return self.problem
        self.problem = self.authority.ensure()
        if not self.problem and not port_free(self.port):
            self.problem = (
                f"Port {self.port} is taken by another program. Stop that "
                "program, or choose another port for the proxy."
            )
        if self.problem:
            return self.problem
        limit = {
            "SENTINEL_BODY_LIMIT": str(BODY_LIMIT),
            OWNER_VARIABLE: str(os.getpid()),
        }
        try:
            self._process = start_reading(
                self.command(program), self._opener, True, os.environ | limit
            )
        except OSError as error:
            self.problem = f"The proxy could not be started: {error}"
            return self.problem
        self._reader = threading.Thread(target=self._read, daemon=True)
        self._reader.start()
        self.problem = self._wait(wait_s)
        return self.problem

    def _wait(self, wait_s: float) -> str:
        deadline = time.monotonic() + wait_s
        while time.monotonic() < deadline:
            if not self.running:
                if self._reader is not None:
                    self._reader.join(timeout=2)  # its last words are on their way
                said = " ".join(self._said) or "it said nothing"
                return f"The proxy stopped as soon as it was started: {said}"
            if answers(self.port):
                return ""
            time.sleep(0.2)
        self.stop()
        return f"The proxy did not listen at port {self.port} within {wait_s:g} s"

    def _read(self) -> None:
        process = self._process
        for line in process.stdout:
            exchange = parse(line)
            if exchange is not None:
                self.add(exchange)
            elif line.strip():
                self._said.append(line.strip())
        process.wait()

    def add(self, exchange: Exchange) -> None:
        """Take in one exchange that was read."""
        with self._lock:
            if "untrusted" in exchange.marks:
                # An app asks again and again: one line a minute per server.
                last = self._unread.get(exchange.host, 0.0)
                if exchange.started - last < 60:
                    return
                self._unread[exchange.host] = exchange.started
            self._count += 1
            self._exchanges.append(replace(exchange, number=self._count))

    def exchanges_after(self, number: int = 0) -> list[Exchange]:
        """The exchanges that were read after the one with this number."""
        with self._lock:
            return [one for one in self._exchanges if one.number > number]

    def clear(self) -> None:
        """Forget what was read. The count goes on."""
        with self._lock:
            self._exchanges.clear()
            self._unread.clear()

    def stop(self) -> None:
        """Stop the proxy. What was read stays."""
        process, self._process = self._process, None
        stop_program(process)


def _har_headers(pairs: Pairs) -> list[dict[str, str]]:
    return [{"name": name, "value": value} for name, value in pairs]


def _har_entry(exchange: Exchange) -> dict[str, Any]:
    http = exchange.http or "HTTP/1.1"
    asked: dict[str, Any] = {
        "method": exchange.method or "GET",
        "url": exchange.url,
        "httpVersion": http,
        "cookies": [],
        "headers": _har_headers(exchange.request_headers),
        "queryString": [
            {"name": name, "value": value}
            for name, value in parse_qsl(urlsplit(exchange.url).query, True)
        ],
        "headersSize": -1,
        "bodySize": exchange.request_size,
    }
    if exchange.request_body:
        asked["postData"] = {
            "mimeType": exchange.header("content-type", request=True),
            "text": exchange.request_body,
        }
    content: dict[str, Any] = {
        "size": exchange.size,
        "mimeType": exchange.header("content-type"),
    }
    if exchange.body:
        content["text"] = exchange.body
    notes = sorted(exchange.marks)
    entry: dict[str, Any] = {
        "startedDateTime": datetime.fromtimestamp(exchange.started, UTC).isoformat(),
        "time": exchange.ms,
        "request": asked,
        "response": {
            "status": exchange.status,
            "statusText": exchange.reason,
            "httpVersion": http,
            "cookies": [],
            "headers": _har_headers(exchange.headers),
            "content": content,
            "redirectURL": exchange.header("location"),
            "headersSize": -1,
            "bodySize": exchange.size,
        },
        "cache": {},
        "timings": {"send": 0, "wait": exchange.ms, "receive": 0},
    }
    if exchange.client:
        entry["_client"] = exchange.client
    if exchange.error:
        entry["response"]["_error"] = exchange.error
    if notes:
        entry["comment"] = "Sentinel: " + ", ".join(notes)
    return entry


def to_har(exchanges: Iterable[Exchange], version: str = "") -> dict[str, Any]:
    """Exchanges as a HAR file: what browsers and API tools open."""
    return {
        "log": {
            "version": "1.2",
            "creator": {"name": "Sentinel", "version": version or "1"},
            "entries": [_har_entry(exchange) for exchange in exchanges],
        }
    }


def save(
    exchanges: Iterable[Exchange],
    path: Path,
    clean: Callable[[str], str] | None = None,
    tokens: bool = True,
) -> int:
    """Write exchanges to a HAR file; returns how many were written.

    ``clean`` changes the text before it is written, for a run that must keep
    the values of its secrets out of the file. Without ``tokens``, what a
    session was opened with is written as dots too: the ``Authorization`` of
    a request, a cookie, the token a sign-in answered with. A run keeps its
    log that way; a person who saves one by hand gets all of it.
    """
    kept = list(exchanges)
    har = to_har(kept)
    if not tokens:
        hide_tokens(har)
    text = json.dumps(har, indent=1, ensure_ascii=False)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(clean(text) if clean else text, encoding="utf-8")
    return len(kept)


def follow(
    proxy: Proxy,
    wanted: Filter,
    write: Callable[[str], Any],
    seconds: float = 0,
    pause: Callable[[float], None] = time.sleep,
) -> list[Exchange]:
    """Hand every wanted exchange of a proxy to ``write`` as it comes.

    It ends when the proxy does, after ``seconds`` when given, or when a
    person presses Ctrl-C. Returns the exchanges that were written.
    """

    def take(exchange: Exchange) -> bool:
        if wanted.takes(exchange):
            write(exchange.text() + "\n")
            return True
        return False

    return follow_items(
        proxy.exchanges_after, lambda: proxy.running, take, seconds, pause
    )
