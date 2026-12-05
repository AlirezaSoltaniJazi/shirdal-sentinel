"""The themes of the web app: the colours of its pages, light and dark.

A theme has one accent colour in two forms. ``primary`` fills a button, with
``on_primary`` for the words on it. ``accent`` is the same colour as words and
lines on the page, dark or light enough to be read there: the gold of the
logo fills a button well, and is too pale for words on white.

Every pair that is read together keeps a contrast of 4.5 to 1 or more, the AA
level of WCAG; a test checks all of them.
"""

from dataclasses import dataclass

from sentinel.i18n import later

STORAGE_KEY = "theme"
DEFAULT = "shirdal"
AA = 4.5  # the least contrast for words, by WCAG at level AA


@dataclass(frozen=True)
class Palette:
    """The colours of a theme in one mode, light or dark."""

    page: str  # behind everything
    header: str  # the top bar
    surface: str  # a card
    code: str  # a block of code, a table's head
    border: str
    text: str
    muted: str  # words that matter less
    primary: str  # the accent as a fill: a button
    on_primary: str  # the words on that fill
    accent: str  # the accent as words and lines on the page

    def read_together(self) -> list[tuple[str, str, str]]:
        """Every pair of colours a person reads one on the other, with a name."""
        grounds = (("page", self.page), ("header", self.header))
        grounds += (("surface", self.surface), ("code", self.code))
        pairs = [("on_primary on primary", self.on_primary, self.primary)]
        for name, ground in grounds:
            pairs.append((f"text on {name}", self.text, ground))
            pairs.append((f"muted on {name}", self.muted, ground))
            pairs.append((f"accent on {name}", self.accent, ground))
        return pairs


@dataclass(frozen=True)
class Theme:
    """A theme: its name, and its colours for light and for dark."""

    key: str
    name: str
    about: str
    light: Palette
    dark: Palette


# The greys of the themes that are not the main one.
_COOL_LIGHT = {
    "page": "#f6f7fb",
    "header": "#ffffff",
    "surface": "#ffffff",
    "code": "#f4f5f9",
    "border": "#e3e6ee",
    "text": "#1d1d1f",
    "muted": "#5d667a",
}
_COOL_DARK = {
    "page": "#0e0f17",
    "header": "#12131d",
    "surface": "#181a27",
    "code": "#11121b",
    "border": "#2a2d3e",
    "text": "#f3f4f8",
    "muted": "#9aa3b8",
}


def _cool(
    key: str, name: str, about: str, fill: str, light: str, dark: str, dark_fill: str
) -> Theme:
    """A theme on the cool greys: a fill with white words, and that colour as
    words for light and for dark pages."""
    return Theme(
        key,
        name,
        about,
        Palette(**_COOL_LIGHT, primary=fill, on_primary="#ffffff", accent=light),
        Palette(**_COOL_DARK, primary=dark_fill, on_primary="#ffffff", accent=dark),
    )


_SHIRDAL = Theme(
    "shirdal",
    "Shirdal",
    later("Gold on black, the colours of the logo"),
    Palette(
        page="#f8f6f0",
        header="#ffffff",
        surface="#ffffff",
        code="#f3f0e6",
        border="#e5e0d2",
        text="#1c1a14",
        muted="#625c4d",
        primary="#b68c1c",
        on_primary="#171204",
        accent="#735500",
    ),
    Palette(
        page="#0b0b09",
        header="#11100d",
        surface="#181612",
        code="#100f0c",
        border="#2f2b21",
        text="#f5f2e9",
        muted="#a69f8e",
        primary="#c09b36",
        on_primary="#141003",
        accent="#d9b54e",
    ),
)

THEMES: dict[str, Theme] = {
    theme.key: theme
    for theme in (
        _SHIRDAL,
        _cool(
            "indigo",
            "Indigo",
            later("The look Sentinel had before its logo"),
            "#4f46e5",
            "#4f46e5",
            "#a5b4fc",
            "#4f46e5",
        ),
        _cool(
            "ocean",
            "Ocean",
            later("A calm blue-green"),
            "#0e7490",
            "#0e7490",
            "#67e8f9",
            "#0e7490",
        ),
        _cool(
            "plum",
            "Plum",
            later("A deep purple"),
            "#7e22ce",
            "#7e22ce",
            "#d8b4fe",
            "#7e22ce",
        ),
        _cool(
            "slate",
            "Slate",
            later("Grey, with no colour of its own"),
            "#475569",
            "#3f4c5f",
            "#cbd5e1",
            "#475569",
        ),
    )
}


def theme_named(key: str | None) -> Theme:
    """The theme with a key, or the main one for a key nobody knows."""
    return THEMES.get(key or "", THEMES[DEFAULT])


def _channel(value: int) -> float:
    part = value / 255
    return part / 12.92 if part <= 0.03928 else ((part + 0.055) / 1.055) ** 2.4


def luminance(colour: str) -> float:
    """How light a colour is, from 0 for black to 1 for white, as WCAG counts."""
    red, green, blue = (int(colour[at : at + 2], 16) for at in (1, 3, 5))
    return 0.2126 * _channel(red) + 0.7152 * _channel(green) + 0.0722 * _channel(blue)


def contrast(one: str, other: str) -> float:
    """The contrast of two colours, from 1 (the same) to 21 (black on white)."""
    lighter, darker = sorted((luminance(one), luminance(other)), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)


def _variables(palette: Palette) -> str:
    """A palette as the variables the styles of the web app read."""
    return (
        f"--s-page: {palette.page}; --s-header: {palette.header}; "
        f"--s-surface: {palette.surface}; --s-code: {palette.code}; "
        f"--s-border: {palette.border}; --s-text: {palette.text}; "
        f"--s-muted: {palette.muted}; --s-primary: {palette.primary}; "
        f"--s-on-primary: {palette.on_primary}; --s-accent: {palette.accent}; "
        # Quasar draws its lines and the words of its flat buttons with this.
        f"--q-primary: {palette.accent} !important;"
    )


def theme_css(theme: Theme) -> str:
    """The style sheet that gives a page the colours of a theme."""
    return (
        f"body {{ {_variables(theme.light)} }}\n"
        f"body.body--dark {{ {_variables(theme.dark)} }}\n"
    )


def chosen() -> Theme:
    """The theme this browser chose, or the main one."""
    from nicegui import app

    return theme_named(app.storage.user.get(STORAGE_KEY))


def choose(key: str) -> bool:
    """Keep a theme for this browser. Returns whether there is such a theme."""
    from nicegui import app

    if key not in THEMES:
        return False
    app.storage.user[STORAGE_KEY] = key
    return True
