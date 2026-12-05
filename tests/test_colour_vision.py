"""The colours of results: read on every theme, and told apart by eyes that
cannot tell green from red."""

import pytest

from sentinel.ui.colour_vision import (
    BAD,
    GOOD,
    HABIT,
    KINDS,
    MARKS,
    SAFE,
    WARN,
    SignalSet,
    apart,
    least_apart,
    mark,
    marks_css,
    seen_by,
    signals_css,
    tint,
)
from sentinel.ui.components.health_check import item_look
from sentinel.ui.components.pills import STATUS_HEX, STATUS_ICONS, STATUS_LABELS
from sentinel.health import MISSING, Item
from sentinel.ui.themes import AA, THEMES, contrast

# Under this, two colours are easy to take for each other.
ALIKE = 10
# The set for colour-blind people keeps every pair at least this far apart.
CLEAR = 25


def test_a_colour_blind_eye_sees_grey_as_grey_and_loses_red_against_green() -> None:
    for kind in KINDS:
        red, green, blue = seen_by(kind, "#808080")
        assert red == pytest.approx(green, abs=0.01) == pytest.approx(blue, abs=0.01)
    # Pure red and a green of its lightness: far apart, and close without the
    # cones for red or for green.
    assert apart("#c81e1e", "#117538") > 80
    assert apart("#c81e1e", "#117538", "protanopia") < 30
    assert apart("#c81e1e", "#117538", "deuteranopia") < 30
    assert apart("#336699", "#336699", "tritanopia") == 0


def test_green_and_red_are_taken_for_each_other_and_the_other_set_is_not() -> None:
    # Why there is a second set at all.
    assert least_apart(HABIT.light) < ALIKE and least_apart(HABIT.dark) < ALIKE
    for signals in (SAFE.light, SAFE.dark):
        assert least_apart(signals) >= CLEAR
        # A full eye tells them apart as well.
        good, bad, warn = signals.all()
        assert min(apart(good, bad), apart(good, warn), apart(bad, warn)) >= CLEAR


@pytest.mark.parametrize("signal_set", (HABIT, SAFE), ids=lambda item: item.name)
def test_the_colours_of_results_are_read_on_every_theme(signal_set: SignalSet) -> None:
    for theme in THEMES.values():
        for signals, palette in (
            (signal_set.light, theme.light),
            (signal_set.dark, theme.dark),
        ):
            for ground in (palette.page, palette.header, palette.surface, palette.code):
                for colour in signals.all():
                    assert contrast(colour, ground) >= AA, (theme.key, colour, ground)
    # White words stand on the fills of a button and a notice.
    assert contrast("#ffffff", signal_set.fill_good) >= AA
    assert contrast("#ffffff", signal_set.fill_bad) >= AA


def test_the_style_sheet_names_the_three_for_light_and_dark() -> None:
    light, dark = signals_css(SAFE).strip().splitlines()
    assert light.startswith("body {") and dark.startswith("body.body--dark {")
    assert f"--s-good: {SAFE.light.good};" in light
    assert (
        f"--s-bad: {SAFE.dark.bad};" in dark and f"--s-warn: {SAFE.dark.warn};" in dark
    )
    assert signals_css(HABIT) != signals_css(SAFE)
    assert tint(GOOD) == "color-mix(in srgb, var(--s-good) 11%, transparent)"


def test_a_result_is_told_by_colour_icon_and_word() -> None:
    # The pages name the colours and never write them out, so a browser's
    # choice reaches every one of them.
    assert (STATUS_HEX["passed"], STATUS_HEX["failed"]) == (GOOD, BAD)
    assert STATUS_HEX["error"] == WARN
    assert item_look(Item("A")) == ("check_circle", GOOD)
    assert item_look(Item("A", MISSING)) == ("cancel", BAD)
    for status in ("passed", "failed", "error"):
        assert STATUS_ICONS[status] and STATUS_LABELS[status]
    assert len({STATUS_ICONS[key] for key in ("passed", "failed", "error")}) == 3


def test_the_colours_that_mark_a_kind_are_read_on_every_theme() -> None:
    for name, (light, dark) in MARKS.items():
        for theme in THEMES.values():
            for colour, palette in ((light, theme.light), (dark, theme.dark)):
                for ground in (palette.page, palette.surface, palette.code):
                    assert contrast(colour, ground) >= AA, (name, theme.key, ground)
        assert mark(name) == f"var(--s-mark-{name})"
    light_line, dark_line = marks_css().strip().splitlines()
    assert f"--s-mark-navigate: {MARKS['navigate'][0]};" in light_line
    assert dark_line.startswith("body.body--dark {")
    assert f"--s-mark-serious: {MARKS['serious'][1]};" in dark_line
