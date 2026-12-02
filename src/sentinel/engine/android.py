"""What Android calls things: its views, its keys, and how an app is opened."""

import re
import time

from sentinel.engine.app import AppDriver, Node, Screen
from sentinel.engine.appium import AppiumError

_BOUNDS = re.compile(r"\[(-?\d+),(-?\d+)\]\[(-?\d+),(-?\d+)\]")
# The last word of a view's class says what it is to a person.
_ROLES: tuple[tuple[str, str], ...] = (
    ("RadioButton", "radio"),
    ("CheckBox", "checkbox"),
    ("Switch", "switch"),
    ("ToggleButton", "switch"),
    ("Button", "button"),
    ("EditText", "textbox"),
    ("AutoCompleteTextView", "textbox"),
    ("Spinner", "combobox"),
    ("SeekBar", "slider"),
    ("ProgressBar", "progressbar"),
    ("ImageView", "img"),
    ("TextView", "text"),
    ("RecyclerView", "list"),
    ("ListView", "list"),
    ("WebView", "document"),
)
KEYS: dict[str, int] = {
    "back": 4,
    "home": 3,
    "enter": 66,
    "tab": 61,
    "delete": 67,
    "backspace": 67,
    "escape": 111,
    "search": 84,
    "menu": 82,
    "recents": 187,
    "space": 62,
    "up": 19,
    "down": 20,
    "left": 21,
    "right": 22,
}


class AndroidNode(Node):
    """One view of an Android app, as UI Automator describes it."""

    TEXT_ATTRIBUTE = "text"
    ID_ATTRIBUTE = "resource-id"

    @property
    def text(self) -> str:
        """What the view reads."""
        return self.get("text").strip()

    @property
    def label(self) -> str:
        """What a screen reader says for the view: its content description."""
        return self.get("content-desc").strip()

    @property
    def hint(self) -> str:
        """The grey text of an empty field."""
        return self.get("hint").strip()

    @property
    def short_id(self) -> str:
        """The view's id without its package: ``search`` for ``com.shop:id/search``."""
        return self.get("resource-id").rpartition(":id/")[2]

    @property
    def ids(self) -> tuple[str, ...]:
        """The id as the device gives it, and without its package."""
        return tuple(item for item in (self.get("resource-id"), self.short_id) if item)

    def on(self, flag: str) -> bool:
        """A yes-or-no attribute of the view that says yes."""
        if flag == "shown":
            return self.get("displayed") != "false"
        return self.get(flag) == "true"

    @property
    def box(self) -> tuple[int, int, int, int]:
        """The view's left, top, right and bottom edge, in pixels."""
        found = _BOUNDS.match(self.get("bounds"))
        if not found:
            return 0, 0, 0, 0
        left, top, right, bottom = (int(part) for part in found.groups())
        return left, top, right, bottom

    @property
    def role(self) -> str:
        """What the view is to a person: a button, a text, a switch."""
        for ending, role in _ROLES:
            if self.kind.endswith(ending):
                return "heading" if role == "text" and self.on("heading") else role
        return "button" if self.on("clickable") and self.name else ""

    @property
    def value(self) -> str:
        """What a field holds: nothing while it only shows its hint."""
        return "" if self.get("showing-hint") == "true" else self.text

    @staticmethod
    def app_of(nodes: list[Node]) -> str:
        """The package of the app that is on the screen."""
        return next((node.get("package") for node in nodes), "")


# The box Android puts over everything when its own interface is slow, which
# an emulator that has just started often is: "System UI isn't responding".
_SLOW_SYSTEM = "System UI"
_WAIT_BUTTON = "android:id/aerr_wait"


class AndroidDriver(AppDriver):  # pylint: disable=too-many-public-methods
    """An Android app on a phone, a tablet or an emulator."""

    NODE = AndroidNode

    def look(self, fresh: bool = False) -> Screen:
        """What is on the screen now, with Android's own "isn't responding"
        box out of the way.

        Only the box about the system's interface is answered, with Wait. One
        about the app that is tested stays: that the app hangs is a finding.
        """
        screen = super().look(fresh)
        for _ in range(3):
            wait = [node for node in screen.nodes if _WAIT_BUTTON in node.ids]
            about_system = any(
                node.text.startswith(_SLOW_SYSTEM) for node in screen.nodes
            )
            if not wait or not about_system:
                break
            try:
                self._session.tap(*wait[0].centre)
            except AppiumError:
                break
            time.sleep(1.0 * self._pace)
            screen = super().look(fresh=True)
        return screen

    def url(self) -> str:
        """The app on the screen and its current screen: ``package/activity``."""
        try:
            package = self._session.mobile("getCurrentPackage") or ""
            activity = self._session.mobile("getCurrentActivity") or ""
        except AppiumError:
            return self.look().app
        return f"{package}/{activity}" if activity else str(package)

    def _start(self, app: str) -> None:
        self._session.mobile("terminateApp", appId=app)
        self._session.mobile("activateApp", appId=app)

    def _follow(self, link: str) -> None:
        self._session.mobile("deepLink", url=link, package=self._app_id)

    def _key(self, name: str) -> str:
        code = KEYS.get(name)
        if code is None:
            return f"no key called '{name}'; use one of: {', '.join(sorted(KEYS))}"
        self._session.press_key(code)
        return ""
