"""The API of the bundled demo shop: a safe target for API cards.

It keeps everything in memory and forgets it when the demo site stops. The
one account is made up, and its password is no secret.
"""

import json
import secrets
import threading
from collections.abc import Mapping
from dataclasses import dataclass, field
from http.cookies import CookieError, SimpleCookie
from typing import Any

ACCOUNT = {
    "email": "ada@recordshop.example",
    "password": "vinyl-1979",
    "name": "Ada Lovelace",
}
SESSION_COOKIE = "shop_session"
_TITLES: tuple[tuple[str, str, bool], ...] = (
    ("Box of Rain", "Folk", True),
    ("The Black Box", "Jazz", True),
    ("Music Box Dancer", "Pop", False),
    ("Boxer", "Rock", True),
    ("Jukebox Classics", "Rock", True),
    ("Box Set: Volume One", "Classical", False),
    ("Cardboard Box Blues", "Blues", True),
    ("Blue Train", "Jazz", True),
    ("Abbey Road", "Rock", True),
    ("Kind of Blue", "Jazz", False),
)
RECORDS: list[dict[str, Any]] = [
    {"id": number, "title": title, "genre": genre, "in_stock": stock}
    for number, (title, genre, stock) in enumerate(_TITLES, start=1)
]


@dataclass
class Reply:
    """What the shop answers: a status, JSON data and extra headers."""

    status: int = 200
    data: Any = None
    headers: dict[str, str] = field(default_factory=dict)


def _problem(status: int, text: str) -> Reply:
    return Reply(status, {"error": text})


def _number(text: str) -> int | None:
    return int(text) if text.isdigit() else None


class Shop:
    """The record shop behind the demo pages: records, one account, orders."""

    def __init__(self) -> None:
        self._tokens: set[str] = set()
        self._orders: dict[int, dict[str, Any]] = {}
        self._lock = threading.Lock()

    def _signed_in(self, headers: Mapping[str, str]) -> bool:
        """True for a request that carries a token, as a header or a cookie."""
        scheme, _, token = (headers.get("Authorization") or "").partition(" ")
        if scheme.lower() == "bearer" and token.strip() in self._tokens:
            return True
        try:
            cookie = SimpleCookie(headers.get("Cookie") or "").get(SESSION_COOKIE)
        except CookieError:
            return False
        return cookie is not None and cookie.value in self._tokens

    def _sign_in(self, sent: Any) -> Reply:
        sent = sent if isinstance(sent, dict) else {}
        right = all(sent.get(key) == ACCOUNT[key] for key in ("email", "password"))
        if not right:
            return _problem(401, "Wrong email or password")
        token = secrets.token_hex(16)
        self._tokens.add(token)
        user = {"name": ACCOUNT["name"], "email": ACCOUNT["email"]}
        cookie = f"{SESSION_COOKIE}={token}; Path=/; HttpOnly; SameSite=Lax"
        return Reply(200, {"token": token, "user": user}, {"Set-Cookie": cookie})

    @staticmethod
    def _records(query: Mapping[str, str], rest: str) -> Reply:
        if rest:
            found = [record for record in RECORDS if str(record["id"]) == rest]
            return Reply(200, found[0]) if found else _problem(404, "No such record")
        genre = (query.get("genre") or "").lower()
        words = (query.get("q") or "").lower()
        found = [
            record
            for record in RECORDS
            if (not genre or record["genre"].lower() == genre)
            and words in record["title"].lower()
        ]
        return Reply(200, {"count": len(found), "records": found})

    def _place(self, sent: Any) -> Reply:
        sent = sent if isinstance(sent, dict) else {}
        record = [item for item in RECORDS if item["id"] == sent.get("record_id")]
        quantity = sent.get("quantity", 1)
        if not record:
            return _problem(400, "record_id must be the id of a record")
        if not isinstance(quantity, int) or isinstance(quantity, bool) or quantity < 1:
            return _problem(400, "quantity must be a whole number above 0")
        if not record[0]["in_stock"]:
            return _problem(409, f"{record[0]['title']} is not in stock")
        with self._lock:
            number = max(self._orders, default=0) + 1
            order = {
                "id": number,
                "record_id": record[0]["id"],
                "record": record[0]["title"],
                "quantity": quantity,
                "status": "placed",
            }
            self._orders[number] = order
        return Reply(201, order, {"Location": f"/api/orders/{number}"})

    def _orders_of(self, method: str, rest: str, sent: Any) -> Reply:
        if not rest:
            if method == "POST":
                return self._place(sent)
            return Reply(200, {"orders": list(self._orders.values())})
        number = _number(rest)
        if number is None or number not in self._orders:
            return _problem(404, "No such order")
        if method == "DELETE":
            with self._lock:
                self._orders.pop(number, None)
            return Reply(204)
        return Reply(200, self._orders[number])

    def answer(
        self,
        method: str,
        path: str,
        query: Mapping[str, str],
        headers: Mapping[str, str],
        body: bytes = b"",
    ) -> Reply:
        """Answer one request to an address under ``/api/``."""
        try:
            sent = json.loads(body) if body.strip() else None
        except ValueError:
            return _problem(400, "The body is not JSON")
        name, _, rest = path.removeprefix("/api/").strip("/").partition("/")
        allowed = {
            "login": ("POST",),
            "me": ("GET",),
            "records": ("GET",),
            "orders": ("GET", "POST", "DELETE"),
        }.get(name)
        if allowed is None:
            return _problem(404, "No such address")
        if method not in allowed:
            return _problem(405, f"{method} is not allowed here")
        if name == "login":
            return self._sign_in(sent)
        if name == "records":
            return self._records(query, rest)
        if not self._signed_in(headers):
            return _problem(401, "Sign in first")
        if name == "me":
            return Reply(200, {"name": ACCOUNT["name"], "email": ACCOUNT["email"]})
        return self._orders_of(method, rest, sent)
