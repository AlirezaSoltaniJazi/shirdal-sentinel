"""What iOS calls things: its views, its keys, and how an app is opened."""

from sentinel.engine.app import AppDriver, Node
from sentinel.engine.appium import AppiumError
from sentinel.models import Locator, Strategy

_PREFIX = "XCUIElementType"
_FIELDS = ("TextField", "SecureTextField", "SearchField", "TextView")
_ROLES: dict[str, str] = {
    "Button": "button",
    "Link": "link",
    "StaticText": "text",
    "Switch": "switch",
    "Toggle": "switch",
    "CheckBox": "checkbox",
    "RadioButton": "radio",
    "Image": "img",
    "Icon": "img",
    "Slider": "slider",
    "PickerWheel": "combobox",
    "Picker": "combobox",
    "ProgressIndicator": "progressbar",
    "ActivityIndicator": "progressbar",
    "Table": "list",
    "CollectionView": "list",
    "WebView": "document",
    "Alert": "dialog",
    "Sheet": "dialog",
    "TabBar": "tablist",
    **dict.fromkeys(_FIELDS, "textbox"),
}
_TOUCHED = ("Button", "Link", "Cell", "Switch", "Toggle", "Key", "MenuItem")
_SCROLLED = ("Table", "CollectionView", "ScrollView", "WebView")
KEYS = ("enter", "back", "home")


class IosNode(Node):
    """One view of an iOS app, as XCUITest describes it."""

    TEXT_ATTRIBUTE = "label"
    ID_ATTRIBUTE = "name"
    IN_POINTS = True

    @property
    def kind(self) -> str:
        """The kind of view without its long first part: ``Button``."""
        return self.cls.removeprefix(_PREFIX)

    @property
    def frame(self) -> bool:
        """The app and its window hold every view and are none themselves."""
        return self.kind in ("Application", "Window")

    @property
    def text(self) -> str:
        """What the view reads: for a field what is in it, else its label."""
        if self.kind in _FIELDS:
            return (self.get("value") or self.get("label")).strip()
        return (self.get("label") or self.get("value")).strip()

    @property
    def label(self) -> str:
        """What a screen reader says for the view: its accessibility label."""
        return self.get("label").strip()

    @property
    def hint(self) -> str:
        """The grey text of an empty field."""
        return self.get("placeholderValue").strip()

    @property
    def short_id(self) -> str:
        """The view's accessibility identifier.

        A view that was given none carries its label in that place, which is
        no id: it changes with the wording.
        """
        name = self.get("name").strip()
        return "" if name == self.label else name

    @property
    def ids(self) -> tuple[str, ...]:
        """What the device gives as the view's name, identifier or not."""
        name = self.get("name").strip()
        return (name,) if name else ()

    def on(self, flag: str) -> bool:
        """Whether the view is what a flag asks, from its kind and its traits."""
        traits = self.get("traits")
        answers = {
            "shown": self.get("visible") == "true",
            "enabled": self.get("enabled") == "true",
            "checked": self.kind in ("Switch", "Toggle", "CheckBox")
            and self.get("value") in ("1", "true"),
            "selected": "Selected" in traits or self.get("selected") == "true",
            "focused": self.get("focused") == "true",
            "clickable": self.kind in _TOUCHED or "Button" in traits,
            "checkable": self.kind in ("Switch", "Toggle", "CheckBox"),
            "scrollable": self.kind in _SCROLLED,
            "password": self.kind == "SecureTextField",
            "heading": "Header" in traits,
        }
        return answers.get(flag, False)

    @property
    def box(self) -> tuple[int, int, int, int]:
        """The view's left, top, right and bottom edge, in points."""
        try:
            left, top = float(self.get("x") or 0), float(self.get("y") or 0)
            wide, high = float(self.get("width") or 0), float(self.get("height") or 0)
        except ValueError:
            return 0, 0, 0, 0
        return int(left), int(top), int(left + wide), int(top + high)

    @property
    def role(self) -> str:
        """What the view is to a person: a button, a text, a switch."""
        role = _ROLES.get(self.kind, "")
        if role == "text" and self.on("heading"):
            return "heading"
        if not role and "Button" in self.get("traits") and self.name:
            return "button"
        return role

    @property
    def value(self) -> str:
        """What a field holds: nothing while it only shows its hint."""
        held = self.get("value").strip()
        return "" if self.kind in _FIELDS and held == self.hint else held

    @staticmethod
    def app_of(nodes: list[Node]) -> str:
        """The bundle id of the app that is on the screen."""
        return next(
            (node.get("bundleId") for node in nodes if node.get("bundleId")), ""
        )


class IosDriver(AppDriver):  # pylint: disable=too-many-public-methods
    """An iOS app on a simulator or an iPhone."""

    NODE = IosNode

    def url(self) -> str:
        """The app on the screen and the title of its current screen."""
        screen = self.look()
        try:
            seen = self._session.mobile("activeAppInfo") or {}
        except AppiumError:
            seen = {}
        app = str(seen.get("bundleId") or screen.app)
        top = next((n for n in screen.nodes if n.kind == "NavigationBar"), None)
        title = top.get("name") if top is not None else ""
        return f"{app}/{title}" if title else app

    def _start(self, app: str) -> None:
        self._session.mobile("terminateApp", bundleId=app)
        self._session.mobile("launchApp", bundleId=app)

    def _follow(self, link: str) -> None:
        self._session.mobile("deepLink", url=link, bundleId=self._app_id)

    def _back(self) -> str:
        """Touch the back button of the screen: iOS has no Back key."""
        screen = self.look(fresh=True)
        button = Locator(strategy=Strategy.XPATH, value=f"//{_PREFIX}NavigationBar")
        for top in screen.find(button):
            for item in top.children:
                if item.kind == "Button" and item.shown:
                    self._session.tap(*item.centre)
                    return ""
        return "this screen has no back button to touch: iOS has no Back key"

    def _key(self, name: str) -> str:
        if name in ("enter", "return"):
            self._session.type_text("\n")
        elif name == "back":
            return self._back()
        elif name == "home":
            self._session.mobile("pressButton", name="home")
        else:
            return f"iOS has no key called '{name}'; use one of: {', '.join(KEYS)}"
        return ""
