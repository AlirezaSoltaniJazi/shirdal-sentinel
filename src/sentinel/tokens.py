"""What is a secret by its name: a header such as ``Authorization``, a field
such as ``password`` or ``access_token``.

A card names its own secrets, and a run hides their values everywhere. A run
also meets secrets no card names: the token a sign-in answers with, the
cookie of a session. Those are known by what they are called. The report of
an API card and the network logs a run keeps both ask here.
"""

import json
import re
from typing import Any
from urllib.parse import parse_qsl, unquote_plus, urlsplit

MASK = "••••••"
# Headers whose value is never written into a report or a kept network log.
HIDDEN_HEADERS = frozenset(
    {
        "authorization",
        "proxy-authorization",
        "cookie",
        "set-cookie",
        "x-api-key",
        "x-auth-token",
    }
)
# A field of a JSON body with such a name holds a secret: a password
# whatever its length, anything else when its value is long, since
# "token_type": "Bearer" is no secret and an access token is.
_PASSWORD_FIELD = re.compile(r"pass(word|wd|phrase|code)$|(^|[_-])pass$", re.IGNORECASE)
_SECRET_FIELD = re.compile(
    r"pass|secret|token|credential|api_?key|private_?key", re.IGNORECASE
)
_SECRET_LENGTH = 16


def names_secret(name: str, value: Any) -> bool:
    """True when a field holds a secret, judged by its name and its value."""
    if not isinstance(value, str) or not value:
        return False
    if _PASSWORD_FIELD.search(name):
        return True
    return len(value) >= _SECRET_LENGTH and bool(_SECRET_FIELD.search(name))


def secret_fields(data: Any) -> list[tuple[str, str]]:
    """The fields of JSON data that hold a secret: each name with its value."""
    found: list[tuple[str, str]] = []
    if isinstance(data, list):
        for item in data:
            found += secret_fields(item)
    elif isinstance(data, dict):
        for name, item in data.items():
            if names_secret(str(name), item):
                found.append((str(name), item))
            else:
                found += secret_fields(item)
    return found


def secret_values(text: str) -> list[str]:
    """The values in a JSON text that are secrets by the name of their field."""
    try:
        return [value for _, value in secret_fields(json.loads(text))]
    except ValueError:
        return []


def form_secrets(text: str) -> list[str]:
    """The values in the body of a form (``user=miles&password=...``) that
    are secrets by the name of their field, each as it is written there and
    as it reads. Empty for a text that is no such body."""
    if "=" not in text or text.lstrip()[:1] in ("{", "[", "<"):
        return []
    found: list[str] = []
    for pair in text.split("&"):
        name, _, written = pair.partition("=")
        value = unquote_plus(written)
        if names_secret(unquote_plus(name), value):
            found += [written, value]
    return found


def _hide_side(side: dict[str, Any], body: str) -> int:
    """Hide the tokens of a request or of its answer; returns how many."""
    hidden = 0
    for header in side.get("headers") or []:
        if str(header.get("name", "")).lower() in HIDDEN_HEADERS and header.get(
            "value"
        ):
            header["value"] = MASK
            hidden += 1
    for cookie in side.get("cookies") or []:
        if cookie.get("value"):
            cookie["value"] = MASK
            hidden += 1
    content = side.get(body)
    text = content.get("text") if isinstance(content, dict) else None
    if isinstance(text, str):
        for value in secret_values(text) + form_secrets(text):
            if value and value in text:
                text = text.replace(value, MASK)
                hidden += 1
        content["text"] = text
    # A form's fields are listed one by one as well, beside its text.
    for field in (content.get("params") if isinstance(content, dict) else None) or []:
        if names_secret(str(field.get("name", "")), field.get("value")):
            field["value"] = MASK
            hidden += 1
    return hidden


def hide_tokens(har: Any) -> int:
    """Write the tokens in a network log as dots, where it stands; returns
    how many were hidden.

    A network log holds what a session is opened with: the ``Authorization``
    of every request, the cookies, the token a sign-in answered with, a token
    in an address. Kept with a run, it would be read by whoever reads the
    run, and in CI that is everyone who can download what a job kept.
    """
    hidden = 0
    entries = (har.get("log") or {}).get("entries") if isinstance(har, dict) else None
    for entry in entries or []:
        asked = entry.get("request") or {}
        hidden += _hide_side(asked, "postData")
        hidden += _hide_side(entry.get("response") or {}, "content")
        address = str(asked.get("url") or "")
        named = parse_qsl(urlsplit(address).query, keep_blank_values=False)
        secret = [value for name, value in named if names_secret(name, value)]
        for item in asked.get("queryString") or []:
            if names_secret(str(item.get("name", "")), item.get("value")):
                secret.append(item["value"])
                item["value"] = MASK
        for value in secret:
            address = address.replace(value, MASK)
            hidden += 1
        if secret:
            asked["url"] = address
    return hidden
