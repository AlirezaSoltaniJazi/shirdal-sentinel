"""The themes of the web app: their colours can be read, light and dark."""

import re

import pytest

from sentinel.ui.components.appearance import swatches
from sentinel.ui.themes import (
    AA,
    DEFAULT,
    THEMES,
    Theme,
    contrast,
    luminance,
    theme_css,
    theme_named,
)

_HEX = re.compile(r"#[0-9a-f]{6}")


def test_contrast_is_counted_the_way_wcag_counts_it() -> None:
    assert luminance("#000000") == 0 and luminance("#ffffff") == pytest.approx(1)
    assert contrast("#000000", "#ffffff") == pytest.approx(21)
    assert contrast("#ffffff", "#000000") == pytest.approx(21)
    assert contrast("#777777", "#777777") == pytest.approx(1)
    # The grey that is the lightest to pass on white, a value often quoted.
    assert contrast("#767676", "#ffffff") == pytest.approx(4.54, abs=0.01)


def test_the_gold_of_the_logo_fills_a_button_and_is_too_pale_for_words() -> None:
    # Why a theme has its accent twice: as a fill, and as words.
    assert contrast("#b68c1c", "#ffffff") < AA
    main = THEMES[DEFAULT]
    assert main.key == "shirdal" and main.light.primary == "#b68c1c"
    assert contrast(main.light.accent, main.light.surface) >= AA
    assert next(iter(THEMES)) == DEFAULT  # the main theme is offered first


@pytest.mark.parametrize("theme", THEMES.values(), ids=lambda theme: theme.key)
def test_every_pair_that_is_read_together_passes_aa(theme: Theme) -> None:
    for mode, palette in (("light", theme.light), ("dark", theme.dark)):
        for name, words, ground in palette.read_together():
            assert _HEX.fullmatch(words) and _HEX.fullmatch(ground)
            assert contrast(words, ground) >= AA, f"{theme.key} {mode}: {name}"
    # Light is light and dark is dark.
    assert luminance(theme.light.page) > 0.8 > 0.05 > luminance(theme.dark.page)


def test_the_themes_differ_and_each_has_a_name() -> None:
    assert len(THEMES) >= 4
    assert all(theme.name and theme.about for theme in THEMES.values())
    assert len({theme.name for theme in THEMES.values()}) == len(THEMES)
    assert len({swatches(theme) for theme in THEMES.values()}) == len(THEMES)
    assert all(key == theme.key for key, theme in THEMES.items())


def test_a_theme_nobody_knows_is_the_main_one() -> None:
    assert theme_named("ocean").key == "ocean"
    for unknown in (None, "", "sunset"):
        assert theme_named(unknown).key == DEFAULT


def test_the_style_sheet_gives_light_and_dark_their_colours() -> None:
    theme = THEMES["indigo"]
    light, dark = theme_css(theme).strip().splitlines()
    assert light.startswith("body {") and dark.startswith("body.body--dark {")
    assert f"--s-accent: {theme.light.accent};" in light
    assert f"--s-accent: {theme.dark.accent};" in dark
    assert f"--s-primary: {theme.light.primary};" in light
    # Quasar's own colour is the one that can be read as words.
    assert f"--q-primary: {theme.dark.accent} !important;" in dark
    for name in ("page", "header", "surface", "code", "border", "text", "muted"):
        assert f"--s-{name}: " in light and f"--s-{name}: " in dark
