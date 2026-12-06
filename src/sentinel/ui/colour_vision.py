"""The colours of results, and a set of them for colour-blind people.

Passed is green and failed is red by habit, and about one man in twelve
cannot tell that green from that red. The other set says the same with blue,
orange and a third colour, which stay apart for the three kinds of colour
blindness. Which one a browser uses is chosen under Settings > Appearance.

Three colours carry a meaning: ``good`` (passed, ready), ``bad`` (failed,
missing) and ``warn`` (could not run, needs a look). Each is also said with
an icon and a word, so nothing is told by colour alone.
"""

from dataclasses import dataclass

STORAGE_KEY = "colour_safe"
# What the styles call the colours, for a step, a pill or an icon to use.
GOOD = "var(--s-good)"
BAD = "var(--s-bad)"
WARN = "var(--s-warn)"
IDLE = "var(--s-muted)"
BUSY = "var(--s-accent)"
KINDS = ("protanopia", "deuteranopia", "tritanopia")
# How a colour looks without one kind of cone: Machado, Oliveira and
# Fernandes (2009), for a cone that is missing altogether.
_SEEN = {
    "protanopia": (
        (0.152286, 1.052583, -0.204868),
        (0.114503, 0.786281, 0.099216),
        (-0.003882, -0.048116, 1.051998),
    ),
    "deuteranopia": (
        (0.367322, 0.860646, -0.227968),
        (0.280085, 0.672501, 0.047413),
        (-0.011820, 0.042940, 0.968881),
    ),
    "tritanopia": (
        (1.255528, -0.076749, -0.178779),
        (-0.078411, 0.930809, 0.147602),
        (0.004733, 0.691367, 0.303900),
    ),
}
Rgb = tuple[float, float, float]
# Colours that mark a kind and carry no verdict: the type of a step, how bad
# a finding is. Each for a light page and for a dark one, where it is read.
MARKS: dict[str, tuple[str, str]] = {
    "navigate": ("#0369a1", "#38bdf8"),
    "action": ("#4338ca", "#a5b4fc"),
    "assert": ("#0f766e", "#2dd4bf"),
    "accessibility": ("#7e22ce", "#c084fc"),
    "extract": ("#92400e", "#fbbf24"),
    "request": ("#be123c", "#fb7185"),
    "localization": ("#be185d", "#f472b6"),
    "serious": ("#c2410c", "#fb923c"),
    "moderate": ("#92400e", "#fbbf24"),
}


def mark(name: str) -> str:
    """What the styles call the colour that marks a kind."""
    return f"var(--s-mark-{name})"


@dataclass(frozen=True)
class Signals:
    """The three colours that carry a meaning, as words on a page."""

    good: str
    bad: str
    warn: str

    def all(self) -> tuple[str, str, str]:
        """The three, in a fixed order."""
        return self.good, self.bad, self.warn


@dataclass(frozen=True)
class SignalSet:
    """The colours of results for light and for dark pages, and as fills
    that white words can stand on."""

    name: str
    light: Signals
    dark: Signals
    fill_good: str
    fill_bad: str


HABIT = SignalSet(
    "Green and red",
    Signals(good="#117538", bad="#c81e1e", warn="#a85000"),
    Signals(good="#4ade80", bad="#f87171", warn="#fbbf24"),
    fill_good="#117538",
    fill_bad="#c81e1e",
)
# Blue and orange after the palette of Okabe and Ito, darkened or lightened
# to be read. The third is the colour that stays furthest from both and from
# plain words for every kind of colour blindness: purple on a light page,
# yellow on a dark one.
SAFE = SignalSet(
    "Blue and orange",
    Signals(good="#0068a3", bad="#b34d00", warn="#9810f0"),
    Signals(good="#56b4e9", bad="#f0803c", warn="#f5d90a"),
    fill_good="#0068a3",
    fill_bad="#b34d00",
)


def _linear(colour: str) -> Rgb:
    """A colour as the light of its red, green and blue, each from 0 to 1."""
    parts = []
    for at in (1, 3, 5):
        part = int(colour[at : at + 2], 16) / 255
        parts.append(
            part / 12.92 if part <= 0.04045 else ((part + 0.055) / 1.055) ** 2.4
        )
    return parts[0], parts[1], parts[2]


def seen_by(kind: str, colour: str) -> Rgb:
    """A colour as an eye with one kind of colour blindness sees it."""
    red, green, blue = _linear(colour)
    seen = [
        min(max(row[0] * red + row[1] * green + row[2] * blue, 0.0), 1.0)
        for row in _SEEN[kind]
    ]
    return seen[0], seen[1], seen[2]


def _lab(light: Rgb) -> Rgb:
    """Light as lightness and two axes of colour, where a distance is close
    to how different two colours look (CIE L*a*b*, daylight)."""
    red, green, blue = light
    parts = (
        (0.4124 * red + 0.3576 * green + 0.1805 * blue) / 0.95047,
        0.2126 * red + 0.7152 * green + 0.0722 * blue,
        (0.0193 * red + 0.1192 * green + 0.9505 * blue) / 1.08883,
    )
    x, y, z = (
        part ** (1 / 3) if part > 0.008856 else 7.787 * part + 16 / 116
        for part in parts
    )
    return 116 * y - 16, 500 * (x - y), 200 * (y - z)


def apart(one: str, other: str, kind: str = "") -> float:
    """How different two colours look, to a full eye or to one with a kind of
    colour blindness. Under about 10 they are easy to take for each other."""
    first = _lab(seen_by(kind, one) if kind else _linear(one))
    second = _lab(seen_by(kind, other) if kind else _linear(other))
    return sum((a - b) ** 2 for a, b in zip(first, second, strict=True)) ** 0.5


def least_apart(signals: Signals) -> float:
    """The smallest difference between two of the three colours, over the
    three kinds of colour blindness."""
    colours = signals.all()
    return min(
        apart(one, other, kind)
        for kind in KINDS
        for at, one in enumerate(colours)
        for other in colours[at + 1 :]
    )


def signals_css(signal_set: SignalSet) -> str:
    """The style sheet that gives a page its colours of results."""

    def variables(signals: Signals) -> str:
        return (
            f"--s-good: {signals.good}; --s-bad: {signals.bad}; "
            f"--s-warn: {signals.warn};"
        )

    return (
        f"body {{ {variables(signal_set.light)} }}\n"
        f"body.body--dark {{ {variables(signal_set.dark)} }}\n"
    )


def marks_css() -> str:
    """The style sheet of the colours that mark a kind."""
    light = " ".join(f"--s-mark-{name}: {pair[0]};" for name, pair in MARKS.items())
    dark = " ".join(f"--s-mark-{name}: {pair[1]};" for name, pair in MARKS.items())
    # What the words of a pill are mixed with: black on a light page, white
    # on a dark one.
    return (
        f"body {{ {light} --s-ink: #000; }}\n"
        f"body.body--dark {{ {dark} --s-ink: #fff; }}\n"
    )


def tint(colour: str) -> str:
    """A pale wash of a colour, to stand behind words of that colour."""
    return f"color-mix(in srgb, {colour} 11%, transparent)"


def on_tint(colour: str) -> str:
    """The style of words of a colour on a pale wash of it, as in a pill.

    The words are a little darker than the colour on a light page and a
    little lighter on a dark one, so they stand out from the wash by at least
    4.5 to 1, as WCAG AA asks of small text.
    """
    ink = f"color-mix(in srgb, {colour} 85%, var(--s-ink))"
    return f"color: {ink}; background: {tint(colour)}"


def safe_chosen() -> bool:
    """Whether this browser asked for the colours for colour-blind people."""
    from nicegui import app

    return bool(app.storage.user.get(STORAGE_KEY, False))


def chosen_set() -> SignalSet:
    """The colours of results this browser uses."""
    return SAFE if safe_chosen() else HABIT


def choose_safe(safe: bool) -> None:
    """Keep for this browser which colours of results it uses."""
    from nicegui import app

    app.storage.user[STORAGE_KEY] = bool(safe)
