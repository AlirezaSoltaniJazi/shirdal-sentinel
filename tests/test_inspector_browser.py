"""The Inspector on a real page: its elements, their locators, and a card of them."""

from collections.abc import Iterator
from pathlib import Path

import pytest

from sentinel.compiler.compiler import Compiler
from sentinel.config import Settings, load_settings
from sentinel.engine.driver import PlaywrightDriver
from sentinel.engine.runner import CardRunner, RunOptions
from sentinel.inspector import TAP, TEXT, TYPE, VISIBLE, Picked, View, area, step_for
from sentinel.inspector_web import PageInspector
from sentinel.models import Locator, SessionConfig, Strategy
from sentinel.results import Status
from sentinel.ui.pages.inspector import new_web_card

_PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Orders</title></head>
<body style="margin: 0">
  <h1>Orders</h1>
  <label>Password <input id="secret" type="password" value="hunter2"></label>
  <button class="go">Open</button>
  <button class="go">Open</button>
  <input type="hidden" name="token" value="t0ken">
  <p style="display: none">Not shown</p>
  <p style="visibility: hidden">Not seen <b style="visibility: visible">Seen</b></p>
  <div style="height: 3000px">A long way down</div>
  <p id="end">The end</p>
</body></html>
"""

# A button the way a component library builds one: spans inside it draw its
# words and take the press, and the button is the one with the test id.
_BASKET = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Basket</title></head>
<body style="margin: 0">
  <button data-testid="pay" disabled
          style="position: relative; width: 300px; height: 48px">
    <span class="words">Pay now</span>
    <span class="touch"
          style="position: absolute; left: 0; right: 0; top: 0; height: 44px"></span>
  </button>
  <p><label for="coupon"><span class="hint">Coupon</span></label>
    <input id="coupon" data-testid="coupon-field"></p>
  <p><a href="#sleeve"><span data-testid="sleeve-title">Box of Rain</span>
    <span class="price">12 pounds</span></a></p>
  <p id="note">Posted in a cardboard sleeve</p>
</body></html>
"""


@pytest.fixture
def project(tmp_path: Path) -> Settings:
    """A project set to the bundled Chromium, with a page of its own."""
    (tmp_path / "pyproject.toml").write_text(
        '[tool.sentinel.browser]\nname = "chromium"\n', encoding="utf-8"
    )
    (tmp_path / "orders.html").write_text(_PAGE, encoding="utf-8")
    (tmp_path / "basket.html").write_text(_BASKET, encoding="utf-8")
    return load_settings(tmp_path)


@pytest.fixture
def looking(project: Settings) -> Iterator[PageInspector]:
    """An Inspector with a browser of its own, closed after the test."""
    found, problem = PageInspector.open(project, SessionConfig())
    assert found is not None, problem
    yield found
    found.close()


def _named(view: View, kind: str, name: str) -> int:
    return next(m.number for m in view.marks if (m.kind, m.name) == (kind, name))


def _picked(looking: PageInspector, view: View, kind: str, name: str) -> Picked:
    found = looking.pick(_named(view, kind, name))
    assert found is not None
    return found


def _middle(box: tuple[int, int, int, int]) -> tuple[float, float]:
    return (box[0] + box[2]) / 2, (box[1] + box[3]) / 2


def test_the_page_is_a_picture_with_every_element_in_the_window(
    looking: PageInspector, site_url: str
) -> None:
    assert looking.device == "Chromium" and looking.goto(site_url) == ""
    view = looking.look()
    assert view.problem == "" and view.picture.startswith(b"\x89PNG")
    assert view.width > 0 and view.app.startswith(site_url)
    sizes = [area(mark.box) for mark in view.marks]
    assert sizes == sorted(sizes, reverse=True)
    names = {(mark.kind, mark.name) for mark in view.marks}
    # A field is called by its label, and not by its id.
    assert {("input", "Search records"), ("button", "Search")} <= names
    assert ("input", "In stock only") in names
    assert all(0 <= mark.box[0] < mark.box[2] <= view.width for mark in view.marks)


def test_each_locator_finds_that_element_and_no_other(
    looking: PageInspector, site_url: str
) -> None:
    looking.goto(site_url)
    view = looking.look()
    field = _picked(looking, view, "input", "Search records")
    assert (field.kind, field.role, field.press) == ("input", "searchbox", "click")
    facts = dict(field.facts)
    assert facts["Kind"] == "input type=search" and facts["Id"] == "q"
    assert facts["Hint"] == "Search records" and "enabled" in facts["Is"]
    assert field.attributes["id"] == "q" and "data-sentinel-ref" not in field.attributes
    assert field.locators[0] == Locator(
        strategy=Strategy.ROLE, value="searchbox", name="Search records"
    )
    assert Locator(strategy=Strategy.CSS, value="#q") in field.locators
    assert field.locators[-1].strategy is Strategy.XPATH
    # The form it sits in is the element that holds it.
    above = looking.pick(field.parent if field.parent is not None else -1)
    assert above is not None and above.kind == "form"
    # A press on the picture means the smallest element there.
    button = _picked(looking, view, "button", "Search")
    assert looking.pick_at(*_middle(button.box)) == button
    assert looking.pick_at(-5, -5) is None and looking.pick(10_000) is None


def test_what_is_not_shown_is_not_listed_and_a_password_is_not_told(
    looking: PageInspector, project: Settings
) -> None:
    assert looking.goto((project.root / "orders.html").as_uri()) == ""
    view = looking.look()
    names = {mark.name for mark in view.marks}
    assert "Seen" in names and not {"Not shown", "The end"} & names
    assert not [mark for mark in view.marks if mark.name == "token"]
    secret = _picked(looking, view, "input", "Password")
    assert (
        dict(secret.facts)["Value"] == "•••" and "password" in dict(secret.facts)["Is"]
    )
    assert secret.attributes["value"] == "•••"
    # Two buttons alike: neither is found by what both are called.
    first = looking.pick(min(m.number for m in view.marks if m.name == "Open"))
    assert first is not None and first.locators
    assert all(item.strategy is not Strategy.ROLE for item in first.locators)
    # Scrolling shows what is further down, and the list follows.
    assert looking.swipe("up") == "" and looking.swipe("up") == ""
    assert looking.swipe("sideways").startswith("swipe takes one of")
    assert looking.key("home").startswith("a page has no key called 'home'")


def test_a_press_on_a_part_of_a_control_means_the_control(
    looking: PageInspector, project: Settings
) -> None:
    assert looking.goto((project.root / "basket.html").as_uri()) == ""
    view = looking.look()
    pay = _picked(looking, view, "button", "Pay now")
    assert pay.part is None
    assert Locator(strategy=Strategy.TEST_ID, value="pay") in pay.locators
    # Near its edge the span that takes the press lies on top; in the middle,
    # the span that draws the words.
    for across in (pay.box[0] + 8, _middle(pay.box)[0]):
        pressed = looking.pick_at(across, _middle(pay.box)[1])
        assert pressed is not None and pressed.part is not None
        assert (pressed.number, pressed.locators) == (pay.number, pay.locators)
        part = looking.pick(pressed.part)
        assert part is not None and (part.kind, part.part) == ("span", None)
    # A press on the words of a label means its field.
    field = looking.pick_pressed(_named(view, "span", "Coupon"))
    assert field is not None and field.kind == "input"
    assert Locator(strategy=Strategy.TEST_ID, value="coupon-field") in field.locators
    # In a link, a part with a test id of its own stands for itself.
    title = looking.pick_pressed(_named(view, "span", "Box of Rain"))
    assert title is not None and (title.kind, title.part) == ("span", None)
    price = looking.pick_pressed(_named(view, "span", "12 pounds"))
    assert price is not None and price.kind == "a" and price.part is not None
    # What is in no control is itself, and so is one chosen by its number.
    note = looking.pick_pressed(_named(view, "p", "Posted in a cardboard sleeve"))
    assert note is not None and (note.kind, note.part) == ("p", None)
    assert looking.pick_pressed(10_000) is None


def test_a_card_built_here_passes_with_no_ai(
    looking: PageInspector, site_url: str, driver: PlaywrightDriver, settings: Settings
) -> None:
    looking.goto(site_url)
    view = looking.look()
    card = new_web_card("Search", view.app, "")
    field = _picked(looking, view, "input", "Search records")
    card.steps.append(step_for(field, TYPE, "blue"))
    assert looking.tap(*_middle(field.box)) == "" and looking.type_text("blue") == ""
    view = looking.look()
    button = _picked(looking, view, "button", "Search")
    card.steps.append(step_for(button, TAP))
    assert looking.key("enter") == ""
    view = looking.look()
    title = _picked(looking, view, "h3", "Blue Train")
    assert title.role == "heading"
    card.steps += [step_for(title, VISIBLE), step_for(title, TEXT, "Blue Train")]
    assert [step.text for step in card.steps] == [
        f"open {view.app}",
        'type "blue" into the searchbox Search records',
        "click the button Search",
        "the heading Blue Train is visible",
        'the heading Blue Train says "Blue Train"',
    ]
    assert card.ai_steps_pending() == 0
    # Back a page and loading it again are keys of a browser.
    assert looking.key("reload") == "" and looking.key("back") == ""

    runner = CardRunner(driver, Compiler(settings, None), RunOptions(timeout_ms=3000))
    result = runner.run(card)
    assert [step.status for step in result.steps] == [Status.PASSED] * 5, [
        step.message for step in result.steps
    ]
    assert result.input_tokens == 0


def test_a_browser_that_is_closed_says_so(project: Settings) -> None:
    found, problem = PageInspector.open(project, SessionConfig())
    assert found is not None, problem
    found.close()
    found.close()
    gone = "The browser was closed. Open the address again."
    assert found.look().problem == gone and found.goto("http://127.0.0.1:9") == gone
    assert found.tap(1, 1) == gone and found.pick(0) is None


def test_a_browser_that_cannot_open_says_why(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text(
        '[tool.sentinel.browser]\nname = "no-such-browser"\n', encoding="utf-8"
    )
    found, problem = PageInspector.open(load_settings(tmp_path), SessionConfig())
    assert found is None and "no-such-browser" in problem


def test_the_locators_of_an_element_are_timed_on_the_page(
    looking: PageInspector, site_url: str
) -> None:
    looking.goto(site_url)
    view = looking.look()
    field = _picked(looking, view, "input", "Search records")
    nothing = Locator(strategy=Strategy.CSS, value="#no-such-element")
    timing = looking.time([*field.locators, nothing])
    assert timing.problem == "" and timing.reading_ms == 0
    assert [many for _, many in timing.found] == [1] * len(field.locators) + [0]
    assert all(ms > 0 for ms, _ in timing.found)
    looking.close()
    assert looking.time(field.locators).problem.startswith("The browser was closed")
