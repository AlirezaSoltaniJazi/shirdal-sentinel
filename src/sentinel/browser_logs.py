"""What a browser asked and said while a card ran in it: its network log and
its console.

The network log is the HAR file Playwright writes for a browser. It is made
fit to keep before it stays with the run: the values of the card's secrets
are written as dots, and so are the tokens and cookies the session was
opened with; a body that is not text is noted and not kept, and a long one is
cut, as in the network log of a device.
"""

import json
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from sentinel.i18n import later
from sentinel.network import BODY_LIMIT
from sentinel.tokens import hide_tokens

NETWORK_FILE = "browser.har"
CONSOLE_FILE = "console.log"
NETWORK, CONSOLE, VIDEO, LOG = "network", "console", "video", "log"
# What a run can be told to keep, and what each is called where one chooses.
KEEPS: dict[str, str] = {
    VIDEO: later("Video"),
    NETWORK: later("Network log"),
    CONSOLE: later("Console log of the browser"),
    LOG: later("Log of the app on a device"),
}
NOTHING = "none"
_TEXT_KINDS = ("text/", "json", "xml", "javascript", "x-www-form-urlencoded", "csv")
_SERIOUS = ("error", "exception")
Clean = Callable[[str], str]


def _named(base: str, language: str) -> str:
    stem, _, ending = base.rpartition(".")
    return f"{stem}-{language}.{ending}" if language else base


def network_file(language: str = "") -> str:
    """The file a browser's network log is kept as: one per language of a card."""
    return _named(NETWORK_FILE, language)


def console_file(language: str = "") -> str:
    """The file a browser's console is kept as: one per language of a card."""
    return _named(CONSOLE_FILE, language)


def parse_keep(text: str | None) -> frozenset[str] | None:
    """What a run was told to keep: ``video,network``, or ``none``.

    None when it was told nothing, and the settings and the card decide.

    Raises:
        ValueError: When a word is none of the things a run can keep.
    """
    if text is None:
        return None
    words = [word.strip().lower() for word in text.split(",") if word.strip()]
    if words in ([], [NOTHING]):
        return frozenset()
    unknown = [word for word in words if word not in KEEPS]
    if unknown:
        known = ", ".join([*KEEPS, NOTHING])
        raise ValueError(f"'{unknown[0]}' is not kept by a run; use: {known}")
    return frozenset(words)


def is_text(kind: str) -> bool:
    """True for content that reads as text: a page, JSON, a form."""
    lowered = kind.lower()
    return any(part in lowered for part in _TEXT_KINDS)


def _tidy_body(holder: dict[str, Any], limit: int) -> None:
    """Drop a body that is not text, and cut one that is too long."""
    text = holder.get("text")
    if not isinstance(text, str) or not text:
        return
    kind = str(holder.get("mimeType") or "")
    if holder.get("encoding") == "base64" or not is_text(kind):
        holder.pop("text", None)
        holder.pop("encoding", None)
        holder["comment"] = f"not kept: {kind or 'content'} is not text"
    elif len(text) > limit:
        holder["text"] = text[:limit]
        holder["comment"] = f"cut after {limit} characters"


def tidy_har(path: Path, clean: Clean | None = None, limit: int = BODY_LIMIT) -> int:
    """Make the HAR file a browser wrote fit to keep. Returns how many
    requests it holds; a file that cannot be read is removed, and gives 0."""
    try:
        har = json.loads(path.read_text(encoding="utf-8"))
        entries = har["log"]["entries"]
    except OSError, ValueError, KeyError, TypeError:
        path.unlink(missing_ok=True)
        return 0
    # Before a long body is cut: a token is found in a body that is whole.
    hide_tokens(har)
    for entry in entries:
        _tidy_body(entry.get("response", {}).get("content", {}), limit)
        _tidy_body(entry.get("request", {}).get("postData", {}), limit)
    written = json.dumps(har, ensure_ascii=False, indent=1)
    path.write_text(clean(written) if clean else written, encoding="utf-8")
    return len(entries)


@dataclass
class Console:
    """The console of a browser, written down as its pages speak."""

    lines: list[str] = field(default_factory=list)
    errors: int = 0
    _began: float = field(default_factory=time.monotonic)

    def _add(self, level: str, text: str, where: str = "") -> None:
        after = time.monotonic() - self._began
        place = f"  ({where})" if where else ""
        self.lines.append(f"{after:8.3f}s  {level:<9} {text}{place}")
        if level in _SERIOUS:
            self.errors += 1

    def said(self, message: Any) -> None:
        """A page wrote to the console."""
        try:
            spot = message.location or {}
            where = str(spot.get("url") or "")
            if where and spot.get("lineNumber") is not None:
                where += f":{int(spot['lineNumber']) + 1}"
            self._add(str(message.type), str(message.text), where)
        except Exception:  # pylint: disable=broad-exception-caught  # nosec B110
            # A page that is gone cannot say what it wrote; the run goes on.
            pass

    def threw(self, error: Any) -> None:
        """A script of a page failed with an error nobody caught."""
        self._add("exception", str(error))

    def watch(self, context: Any) -> None:
        """Listen to every page of a browser, those opened later too."""

        def listen(page: Any) -> None:
            page.on("console", self.said)
            page.on("pageerror", self.threw)

        for page in context.pages:
            listen(page)
        context.on("page", listen)

    def save(self, path: Path, clean: Clean | None = None) -> int:
        """Write what was said; returns how many lines. Nothing said, no file."""
        if not self.lines:
            return 0
        text = "\n".join(self.lines) + "\n"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(clean(text) if clean else text, encoding="utf-8")
        return len(self.lines)
