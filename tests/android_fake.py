"""A stand-in for a device that runs the demo app, and for the Appium in front of it.

The tests of Android cards need no phone and no emulator: ``FakeShop`` gives
the screen of the Record Shop app as the XML a device gives, and reacts to a
touch, a typed text or a key as the app does. ``fake_appium`` puts it behind
an HTTP server that speaks the part of Appium's protocol Sentinel uses.
"""

import base64
import json
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from xml.sax.saxutils import quoteattr

from sentinel.demo_api import RECORDS
from sentinel.engine.appium import AppiumError

PACKAGE = "dev.sentinel.recordshop"
WIDTH, ROW = 1080, 120
# A one-pixel picture: all a test needs of a screenshot.
PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA"
    "60e6kgAAAABJRU5ErkJggg=="
)
WIDGET = "android.widget."
# What a recording of the screen is, as far as a test can tell.
VIDEO = b"\x00\x00\x00\x18ftypmp42"


class FakeShop:
    """The Record Shop app on a device, as far as a test can tell."""

    def __init__(self, shown_rows: int = 20, ios: bool = False) -> None:
        self.shown_rows = shown_rows  # how many records fit on the screen
        self.ios = ios  # the screen is described the way an iPhone does it
        self.installed = True
        self.calls: list[tuple[Any, ...]] = []
        self.refuse_install = ""  # the error an install is refused with, once
        self.other_app = ""  # another app that was brought to the front
        # The box Android shows over everything: whose turn it is not to answer.
        self.not_responding = ""
        self.filming = False  # the screen is being recorded
        self.reads = 0  # how often the screen was described
        self.waits: list[dict[str, Any]] = []  # what the driver was told
        self.clear()

    def clear(self) -> None:
        """Start as the app does after it was installed."""
        self.screen = "list"
        self.typed = ""
        self.query: str | None = None
        self.stock_only = False
        self.focused = False
        self.record: dict[str, Any] | None = None
        self.added = False
        self.offset = 0  # how far the list of records is scrolled

    # ── the screen ────────────────────────────────────────────────────────

    def found(self) -> list[dict[str, Any]]:
        """The records the list shows for what was searched."""
        if self.query is None:
            return []
        return [
            record
            for record in RECORDS
            if self.query in record["title"].lower()
            and (record["in_stock"] or not self.stock_only)
        ]

    def views(self) -> list[dict[str, Any]]:
        """Every view on the screen, top to bottom, with what a touch does."""
        if self.not_responding:
            return [
                {"class": "TextView", "id": "", "text": ""}
                | {"text": f"{self.not_responding} isn't responding"},
                {"class": "Button", "id": "android:id/aerr_close", "text": "Close app"}
                | {"touch": "wait", "system": True},
                {"class": "Button", "id": "android:id/aerr_wait", "text": "Wait"}
                | {"touch": "wait", "system": True},
            ]
        if self.other_app:
            return [{"class": "TextView", "text": "Another app", "id": ""}]
        if self.screen == "detail" and self.record is not None:
            stocked = bool(self.record["in_stock"])
            # An iPhone has no Back key: the screen has a button for it.
            back = [
                {"class": "Button", "id": "BackButton", "text": "Record Shop"}
                | {"touch": "back", "bar": True}
            ]
            return (back if self.ios else []) + [
                {"class": "TextView", "id": "detail_title", "heading": True}
                | {"text": self.record["title"]},
                {"class": "TextView", "id": "detail_genre"}
                | {"text": self.record["genre"]},
                {"class": "TextView", "id": "detail_stock"}
                | {"text": "In stock" if stocked else "Sold out"},
                {"class": "Button", "id": "add_to_basket", "text": "Add to basket"}
                | {"enabled": stocked, "touch": "add"},
                {"class": "TextView", "id": "detail_status"}
                | {
                    "text": (
                        f"Added to your basket: {self.record['title']}"
                        if self.added
                        else ""
                    )
                },
            ]
        found = self.found()
        count = "1 record" if len(found) == 1 else f"{len(found)} records"
        status = "Type a word and press Search." if self.query is None else count
        views: list[dict[str, Any]] = [
            {"class": "TextView", "id": "title", "text": "Record Shop"}
            | {"heading": True},
            {"class": "EditText", "id": "search", "text": self.typed}
            | {"hint": "Search records", "touch": "focus", "focused": self.focused},
            {"class": "Button", "id": "search_button", "text": "Search"}
            | {"touch": "search"},
            {"class": "Switch", "id": "in_stock", "text": "In stock only"}
            | {"checkable": True, "checked": self.stock_only, "touch": "stock"},
            {"class": "TextView", "id": "status", "text": status},
        ]
        for record in found[self.offset : self.offset + self.shown_rows]:
            views.append(
                {"class": "LinearLayout", "id": "", "text": "", "row": True}
                | {"label": f"{record['title']}, {record['genre']}"}
                | {"touch": ("open", record)}
            )
            views.append(
                {"class": "TextView", "id": "record_title", "text": record["title"]}
                | {"inside": True, "touch": ("open", record)}
            )
            views.append(
                {"class": "TextView", "id": "record_genre", "text": record["genre"]}
                | {"inside": True, "touch": ("open", record)}
            )
        return views

    def _placed(self) -> list[tuple[dict[str, Any], tuple[int, int, int, int]]]:
        """The views with the part of the screen each one takes."""
        placed, top = [], 0
        for view in self.views():
            if view.get("row"):
                box = (0, top, WIDTH, top + 2 * ROW)
            else:
                box = (0, top, WIDTH, top + ROW)
                top += ROW
            placed.append((view, box))
        return placed

    def _ios_source(self) -> str:
        """The screen as the XML an iPhone describes it with."""
        kinds = {"TextView": "StaticText", "EditText": "TextField"}
        kinds |= {"LinearLayout": "Other"}
        prefix = "XCUIElementType"
        app = self.other_app or PACKAGE
        lines = [
            '<?xml version="1.0" encoding="UTF-8"?>',
            "<AppiumAUT>",
            f'<{prefix}Application type="{prefix}Application" name="Record Shop" '
            f'label="Record Shop" enabled="true" visible="true" x="0" y="0" '
            f'width="{WIDTH}" height="2400" traits="" bundleId="{app}">',
        ]
        closing: list[str] = []
        for view, (left, top, right, bottom) in self._placed():
            if closing and not view.get("inside"):
                lines.append(closing.pop())
            kind = prefix + kinds.get(view["class"], view["class"])
            text = view["text"]
            attrs = {"type": kind, "enabled": view.get("enabled", True)}
            attrs |= {
                "visible": True,
                "traits": "Header" if view.get("heading") else "",
            }
            if view["class"] == "EditText":
                attrs |= {"value": text or view["hint"], "label": ""}
                attrs |= {"placeholderValue": view["hint"]}
            elif view["class"] == "Switch":
                attrs |= {"value": "1" if view.get("checked") else "0", "label": text}
            elif not view.get("row"):
                attrs |= {"label": text, "value": text}
            if view["id"] or attrs.get("label"):
                attrs["name"] = view["id"] or attrs["label"]
            attrs |= {
                "x": left,
                "y": top,
                "width": right - left,
                "height": bottom - top,
            }
            written = " ".join(
                f"{name}={quoteattr(str(value).lower() if isinstance(value, bool) else str(value))}"
                for name, value in attrs.items()
            )
            if view.get("bar"):
                bar = f"{prefix}NavigationBar"
                lines.append(
                    f'<{bar} type="{bar}" name="{self.record["title"] if self.record else ""}" '
                    f'enabled="true" visible="true" x="0" y="{top}" width="{WIDTH}" '
                    f'height="{ROW}" traits=""><{kind} {written} /></{bar}>'
                )
            elif view.get("row"):
                lines.append(f"<{kind} {written}>")
                closing.append(f"</{kind}>")
            else:
                lines.append(f"<{kind} {written} />")
        lines += [*closing, f"</{prefix}Application>", "</AppiumAUT>"]
        return "\n".join(lines)

    def source(self) -> str:
        """The screen as the XML a device describes it with."""
        self.reads += 1
        if self.ios:
            return self._ios_source()
        package = self.other_app or PACKAGE
        lines = [
            "<?xml version='1.0' encoding='UTF-8' standalone='yes' ?>",
            '<hierarchy index="0" class="hierarchy" rotation="0" '
            f'width="{WIDTH}" height="2400">',
            f'<android.widget.FrameLayout class="android.widget.FrameLayout" '
            f'package="{package}" text="" enabled="true" displayed="true" '
            f'bounds="[0,0][{WIDTH},2400]">',
        ]
        open_row = False
        for view, (left, top, right, bottom) in self._placed():
            if open_row and not view.get("inside"):
                lines.append("</android.widget.LinearLayout>")
                open_row = False
            cls = WIDGET + view["class"]
            showing_hint = bool(view.get("hint")) and not view["text"]
            attrs = {
                "class": cls,
                "package": package,
                "text": view.get("hint", "") if showing_hint else view["text"],
                "resource-id": (
                    view["id"]
                    if view.get("system")
                    else f"{PACKAGE}:id/{view['id']}" if view["id"] else ""
                ),
                "content-desc": view.get("label", ""),
                "hint": view.get("hint", ""),
                "showing-hint": showing_hint,
                "checkable": view.get("checkable", False),
                "checked": view.get("checked", False),
                "clickable": "touch" in view and not view.get("inside"),
                "enabled": view.get("enabled", True),
                "focused": view.get("focused", False),
                "heading": view.get("heading", False),
                "scrollable": False,
                "selected": False,
                "password": False,
                "displayed": True,
                "bounds": f"[{left},{top}][{right},{bottom}]",
            }
            text = " ".join(
                f"{name}={quoteattr(str(value).lower() if isinstance(value, bool) else str(value))}"
                for name, value in attrs.items()
            )
            if view.get("row"):
                lines.append(f"<{cls} {text}>")
                open_row = True
            else:
                lines.append(f"<{cls} {text} />")
        if open_row:
            lines.append("</android.widget.LinearLayout>")
        lines += ["</android.widget.FrameLayout>", "</hierarchy>"]
        return "\n".join(lines)

    # ── what a finger and a keyboard do ───────────────────────────────────

    def _search(self) -> None:
        self.query, self.focused, self.offset = self.typed.strip().lower(), False, 0

    def tap(self, x: int, y: int, hold_ms: int = 60) -> None:
        """Touch a point: the innermost view there reacts."""
        self.calls.append(("tap", x, y, hold_ms))
        hit = None
        for view, (left, top, right, bottom) in self._placed():
            if left <= x < right and top <= y < bottom and "touch" in view:
                if view.get("enabled", True):
                    hit = view["touch"]
        self.focused = False
        if hit == "focus":
            self.focused = True
        elif hit == "search":
            self._search()
        elif hit == "stock":
            self.stock_only = not self.stock_only
        elif hit == "add":
            self.added = True
        elif hit == "wait":
            self.not_responding = ""
        elif hit == "back":
            self.screen = "list"
        elif isinstance(hit, tuple):
            self.screen, self.record, self.added = "detail", hit[1], False

    def swipe(
        self, start: tuple[int, int], end: tuple[int, int], duration_ms: int = 450
    ) -> None:
        """Drag a finger: up moves the list of records up by three."""
        self.calls.append(("swipe", start, end, duration_ms))
        if self.screen != "list":
            return
        last = max(len(self.found()) - self.shown_rows, 0)
        if end[1] < start[1]:
            self.offset = min(self.offset + 3, last)
        elif end[1] > start[1]:
            self.offset = max(self.offset - 3, 0)

    def type_text(self, text: str, clear: bool = False) -> None:
        """Type into the field that has the keyboard."""
        self.calls.append(("type", text, clear))
        if not self.focused:
            raise AppiumError("no field has the keyboard")
        if text == "\n":  # the Return key of an iPhone's keyboard
            self._search()
            return
        self.typed = text if clear else self.typed + text

    def active(self) -> str:
        """The field that has the keyboard, as the device names it."""
        if not self.focused:
            raise AppiumError("no field has the keyboard")
        return "field"

    def write(self, element: str, text: str, clear: bool = False) -> None:
        """Type into a view: the search field is the one there is."""
        if element != "field":
            raise AppiumError(f"no such element: {element}")
        if clear or text:
            self.type_text(text, clear)

    def find(self, using: str, value: str) -> list[str]:
        """The views a search of the device's own finds: the search field,
        when it is asked for by its id."""
        return ["field"] if using == "xpath" and "search" in value else []

    def attribute(self, element: str, name: str) -> str:
        """What the search field says of itself."""
        return self.typed if (element, name) == ("field", "value") else ""

    def settings(self, **values: Any) -> None:
        """How the driver is told to work."""
        self.waits.append(values)

    def press_key(self, code: int) -> None:
        """A key of the device: Enter sends the search, Back leaves a screen."""
        self.calls.append(("key", code))
        if code == 66 and self.focused:
            self._search()
        elif code == 4:
            self.focused, self.screen = False, "list"

    def mobile(self, command: str, **arguments: Any) -> Any:
        """Appium's own commands, as far as Sentinel uses them."""
        self.calls.append((command, arguments))
        app = arguments.get("appId") or arguments.get("bundleId") or ""
        if command == "installApp":
            if self.refuse_install:
                problem, self.refuse_install = self.refuse_install, ""
                raise AppiumError(problem)
            self.installed = True
        elif command == "removeApp":
            self.installed = False
            self.clear()  # what an app kept goes with it
        elif command == "clearApp":
            self.clear()
        elif command == "terminateApp" and app == PACKAGE:
            self.clear()  # an app that is closed starts on its first screen
        elif command in ("activateApp", "launchApp"):
            if app == PACKAGE and not self.installed:
                raise AppiumError(f"The app {PACKAGE} is not installed")
            self.other_app = "" if app == PACKAGE else app
        elif command == "deepLink":
            self.other_app = ""
        elif command == "isAppInstalled":
            return self.installed
        elif command == "getCurrentPackage":
            return self.other_app or PACKAGE
        elif command == "activeAppInfo":
            return {"bundleId": self.other_app or PACKAGE}
        elif command == "getCurrentActivity":
            return ".RecordActivity" if self.screen == "detail" else ".MainActivity"
        return None

    @staticmethod
    def screenshot() -> bytes:
        """A picture of the screen."""
        return PNG

    def start_recording(self, seconds: int = 1800) -> None:
        """Start to record the screen."""
        self.calls.append(("start_recording", seconds))
        self.filming = True

    def stop_recording(self) -> bytes:
        """The recording; nothing when none was started."""
        self.calls.append(("stop_recording",))
        filmed, self.filming = self.filming, False
        return VIDEO if filmed else b""

    def close(self) -> None:
        """End the session."""
        self.calls.append(("close",))


class _Appium(BaseHTTPRequestHandler):
    """Speaks Appium's protocol for one ``FakeShop``."""

    def _answer(self, value: Any, status: int = 200) -> None:
        body = json.dumps({"value": value}).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _refuse(self, message: str, status: int = 500) -> None:
        self._answer({"error": "unknown error", "message": message}, status)

    def _body(self) -> Any:
        length = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(length) or b"{}") if length else {}

    def _touch(self, shop: FakeShop, body: Any) -> None:
        steps = body["actions"][0]["actions"]
        moves = [step for step in steps if step["type"] == "pointerMove"]
        pause = [step["duration"] for step in steps if step["type"] == "pause"]
        start = (moves[0]["x"], moves[0]["y"])
        if len(moves) > 1:
            shop.swipe(start, (moves[1]["x"], moves[1]["y"]), moves[1]["duration"])
        else:
            shop.tap(*start, hold_ms=pause[0] if pause else 0)

    def _command(self) -> None:
        server: Any = self.server
        shop: FakeShop = server.shop
        path = self.path.removeprefix("/session/s1")
        body = self._body() if self.command == "POST" else {}
        server.asked.append((self.command, self.path, body))
        if self.path == "/status":
            self._answer({"ready": True})
        elif self.path == "/session":
            if server.no_device:
                self._refuse("Could not find a connected Android device in 20000ms")
                return
            if server.refuse_sessions > 0:
                server.refuse_sessions -= 1
                self._refuse("Appium Settings app is not running after 30000ms")
                return
            server.capabilities = body["capabilities"]["alwaysMatch"]
            seen = {"deviceName": "emulator-5554", "platformVersion": "16"}
            if server.capabilities.get("platformName") == "iOS":
                seen = {"platformVersion": "26.5"}
                seen["udid"] = server.capabilities["appium:udid"]
            self._answer({"sessionId": "s1", "capabilities": seen})
        elif path == "/source":
            self._answer(shop.source())
        elif path == "/screenshot":
            self._answer(base64.b64encode(shop.screenshot()).decode())
        elif path == "/actions":
            self._touch(shop, body)
            self._answer(None)
        elif path == "/element/active":
            if shop.focused:
                self._answer({"element-6066-11e4-a52e-4f735466cecf": "field"})
            else:
                self._refuse("no such element", 404)
        elif path == "/element/field/clear":
            shop.typed = ""
            self._answer(None)
        elif path == "/element/field/value":
            shop.type_text(body["text"])
            self._answer(None)
        elif path == "/elements":
            found = shop.find(body["using"], body["value"])
            key = "element-6066-11e4-a52e-4f735466cecf"
            self._answer([{key: name} for name in found])
        elif path.startswith("/element/field/attribute/"):
            self._answer(shop.attribute("field", path.rpartition("/")[2]))
        elif path == "/appium/settings":
            shop.settings(**body["settings"])
            self._answer(None)
        elif path == "/appium/start_recording_screen":
            shop.start_recording(int(body["options"]["timeLimit"]))
            self._answer(None)
        elif path == "/appium/stop_recording_screen":
            self._answer(base64.b64encode(shop.stop_recording()).decode())
        elif path == "/appium/device/press_keycode":
            shop.press_key(body["keycode"])
            self._answer(None)
        elif path == "/execute/sync":
            name = body["script"].removeprefix("mobile: ")
            try:
                self._answer(shop.mobile(name, **body["args"][0]))
            except AppiumError as error:
                self._refuse(str(error))
        elif path == "":
            shop.close()
            self._answer(None)
        else:
            self._refuse(f"unknown command {self.path}", 404)

    do_GET = do_POST = do_DELETE = _command  # noqa: N815

    def log_message(
        self, format: str, *args: Any
    ) -> None:  # pylint: disable=redefined-builtin
        """Keep test output clean."""


@contextmanager
def fake_appium(shop: FakeShop | None = None) -> Iterator[Any]:
    """An Appium that answers for a ``FakeShop``; ``.url`` is its address."""
    server: Any = ThreadingHTTPServer(("127.0.0.1", 0), _Appium)
    server.shop = shop or FakeShop()
    server.asked = []
    server.no_device = False
    server.refuse_sessions = 0  # how many sessions are refused first
    server.capabilities = {}
    server.url = f"http://127.0.0.1:{server.server_address[1]}"
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield server
    finally:
        server.shutdown()
        server.server_close()
