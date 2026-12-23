"""The web app itself, held to what Sentinel checks in other sites: its own
pages scanned for accessibility, and used with the keyboard alone."""

import os
import re
import socket
import subprocess
import urllib.error
import urllib.request
import sys
import time
from collections.abc import Iterator
from urllib.error import URLError
from urllib.request import urlopen

import pytest
from axe_playwright_python.sync_playwright import Axe
from playwright.sync_api import Browser, Page, expect

from sentinel.config import load_settings
from sentinel.load_testing import save_report
from sentinel.project import set_up
from sentinel.i18n import DEFAULT as LANGUAGE
from sentinel.i18n import LANGUAGES, catalog
from sentinel.ui.layout import MAIN_ID, SKIP
from sentinel.ui.components.video_cutter import VIDEO_ID
from sentinel.ui.pages.capture_editor import STAGE_ID
from sentinel.ui.pages.settings import OWN_TABS, TABS
from test_load_web import made_report

# WCAG 2.2 at levels A and AA, and what axe calls best practice.
_RULES = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa", "best-practice"]
_PAGES = (
    "/",
    "/runs",
    "/locators",
    "/dashboard",
    "/profiles",
    "/devices",
    "/distribution",
    "/accessibility",
    "/localization",
    "/captures",
    "/data",
    "/settings",
    "/system",
    "/guide",
    "/inspector",
    "/app-data",
    "/logs",
    "/network",
    "/card/record-shop-demo",
    "/card/record-shop-api",
    "/card/record-shop-api-load",
    "/load/a-load-run",
    "/load/a-load-run/against/an-earlier-one",
    "/performance",
)
_DARK = "Switch between light and dark"


def _free_port() -> int:
    with socket.socket() as found:
        found.bind(("127.0.0.1", 0))
        return int(found.getsockname()[1])


@pytest.fixture(scope="module")
def app_url(tmp_path_factory: pytest.TempPathFactory) -> Iterator[str]:
    """The web app, started on a project of its own with the example cards."""
    project = tmp_path_factory.mktemp("web-app")
    set_up(project)
    broke = {
        "users": 4,
        "second": 15,
        "rps": 5.0,
        "threshold": "p95",
        "scope": "",
        "limit": 50.0,
        "actual": 70.0,
        "unit": "ms",
    }
    save_report(load_settings(project), made_report(breakpoint=broke), "a-load-run")
    earlier = made_report(started_at="2026-11-01T10:00:00+00:00", peak_users=9)
    save_report(load_settings(project), earlier, "an-earlier-one")
    port = _free_port()
    # NiceGUI behaves as in a test of its own when it finds pytest's mark in
    # the environment; this is the app as a person starts it.
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTEST_")}
    log = project / "web-app.log"
    with log.open("w", encoding="utf-8") as out:
        started = subprocess.Popen(  # nosec B603: Sentinel's own command
            [sys.executable, "-m", "sentinel.cli", "ui", "--port", str(port)]
            + ["--no-browser"],
            cwd=project,
            env=env,
            stdout=out,
            stderr=subprocess.STDOUT,
        )
    url = f"http://127.0.0.1:{port}"
    try:
        for _ in range(120):
            try:
                with urlopen(url, timeout=2):  # nosec B310: this computer
                    break
            except URLError, OSError:
                assert started.poll() is None, log.read_text(encoding="utf-8")
                time.sleep(0.25)
        else:
            pytest.fail("the web app did not start")
        yield url
    finally:
        started.terminate()
        started.wait(timeout=20)


@pytest.fixture
def page(browser: Browser) -> Iterator[Page]:
    context = browser.new_context(viewport={"width": 1280, "height": 900})
    yield context.new_page()
    context.close()


def _open(page: Page, url: str) -> None:
    page.goto(url)
    page.locator(f"#{MAIN_ID}").wait_for()
    page.wait_for_timeout(700)  # the page fades in, and its lists are filled


def _rest(page: Page) -> None:
    """Put the mouse where it points at nothing, and wait for any tooltip to go
    and for Quasar's loading bar to finish: while a file loads, it is a
    progress bar without a name."""
    page.mouse.move(1270, 890)
    # A tooltip that has gone can leave its empty holder behind.
    page.wait_for_function(
        "![...document.querySelectorAll('[id^=\"q-portal--tooltip\"]')]"
        ".some((tip) => tip.textContent.trim())"
    )
    page.wait_for_function(
        "!document.querySelector('.q-loading-bar[role=progressbar]')"
    )
    page.wait_for_timeout(300)


def _scan(page: Page) -> list[str]:
    scan = Axe().run(page, options={"runOnly": {"type": "tag", "values": _RULES}})
    return [
        f"{item['id']}: {node['html'][:140]}"
        for item in scan.response.get("violations", [])
        for node in item["nodes"]
    ]


def _passing(item: str) -> bool:
    """True for what a scan finds only because of the moment it was made: a
    notice that is fading in or out, whose text is too faint for that
    moment, and Quasar's loading bar, which is a progress bar without a name
    for as long as something loads."""
    if item.startswith("color-contrast:"):
        return "q-notification" in item
    return item.startswith("aria-progressbar-name:") and "q-loading-bar" in item


def _found(page: Page) -> list[str]:
    """What a scan of the page finds, each as a rule and the element.

    A scan that caught nothing but what passes by itself is made again once
    that has had time to settle or to be gone. What really is wrong, a notice
    that stays too faint or a bar that never ends, is found every time.
    """
    found = _scan(page)
    for _ in range(3):
        if not found or not all(_passing(item) for item in found):
            break
        page.wait_for_timeout(800)
        found = _scan(page)
    return found


@pytest.mark.parametrize("dark", (False, True), ids=("light", "dark"))
def test_a_scan_of_every_page_finds_nothing(
    page: Page, app_url: str, dark: bool
) -> None:
    _open(page, app_url)
    if dark:
        page.get_by_role("button", name=_DARK).click()
        page.wait_for_timeout(300)
    found = {}
    for path in _PAGES:
        _open(page, app_url + path)
        problems = _found(page)
        if problems:
            found[path] = problems
    assert not found


def test_every_page_says_its_language_and_has_one_main_heading(
    page: Page, app_url: str
) -> None:
    for path in _PAGES:
        _open(page, app_url + path)
        assert page.locator("html").get_attribute("lang") == LANGUAGE, path
        assert page.locator('h1, [role="heading"][aria-level="1"]').count() == 1, path


def test_the_keyboard_alone_reaches_the_content_and_opens_a_card(
    page: Page, app_url: str
) -> None:
    _open(page, app_url)
    # The first stop is the way past the bar, seen only while it has the focus.
    skip = page.get_by_role("link", name=SKIP)
    assert skip.bounding_box()["y"] < 0  # type: ignore[index]
    page.keyboard.press("Tab")
    assert page.evaluate("document.activeElement.textContent") == SKIP
    assert skip.bounding_box()["y"] >= 0  # type: ignore[index]
    # What has the focus shows it.
    outline = page.evaluate("getComputedStyle(document.activeElement).outlineStyle")
    assert outline == "solid"
    page.keyboard.press("Enter")
    assert page.evaluate("document.activeElement.id") == MAIN_ID
    # A card opens from its name, with no mouse.
    name = page.get_by_role("link", name="Example: Record shop demo")
    name.focus()
    assert page.evaluate("getComputedStyle(document.activeElement).outlineStyle") == (
        "solid"
    )
    page.keyboard.press("Enter")
    page.wait_for_url("**/card/record-shop-demo")
    # Every button that is only an icon has a name.
    _open(page, app_url)
    unnamed = page.evaluate("""() => [...document.querySelectorAll('button')].filter(
            (button) => !button.innerText.trim() && !button.getAttribute('aria-label')
        ).length""")
    assert unnamed == 0


def _speak(page: Page, now: str, code: str) -> None:
    """Choose a language under Settings; ``now`` is what the field is called."""
    page.get_by_label(now, exact=True).click()
    page.get_by_role("option", name=LANGUAGES[code].label, exact=True).click()
    page.wait_for_function(f"document.documentElement.lang === '{code}'")
    page.locator(f"#{MAIN_ID}").wait_for()
    page.wait_for_timeout(700)


def test_a_language_is_chosen_under_settings_and_kept(page: Page, app_url: str) -> None:
    german, persian = catalog("de"), catalog("fa")
    _open(page, app_url + "/settings")
    _speak(page, "Language", "de")
    assert page.locator("html").get_attribute("dir") == "ltr"
    assert page.get_by_role("heading", name=german["Settings"], exact=True).count() == 1
    assert page.get_by_role("tab", name=german["Evidence"]).count() == 1
    # The next page speaks it too: the top bar, and the way past it.
    _open(page, app_url + "/runs")
    assert page.locator("html").get_attribute("lang") == "de"
    assert page.get_by_role("link", name=german["Skip to the content"]).count() == 1
    assert page.get_by_role("link", name=german["Dashboard"], exact=True).count() == 1
    # Persian is laid out from the right, and a scan still finds nothing.
    _open(page, app_url + "/settings")
    _speak(page, german["Language"], "fa")
    assert page.locator("html").get_attribute("dir") == "rtl"
    assert (
        page.get_by_role("heading", name=persian["Settings"], exact=True).count() == 1
    )
    assert _found(page) == []
    # The menu stands on the right, and the page makes room for it there.
    menu = page.get_by_role("navigation", name=persian["Menu"]).bounding_box()
    main = page.locator(f"#{MAIN_ID}").bounding_box()
    assert menu and main and main["x"] + main["width"] <= menu["x"] + 1


def test_settings_has_a_tab_for_each_section(page: Page, app_url: str) -> None:
    _open(page, app_url + "/settings")
    assert page.get_by_role("tab").count() == len(TABS)
    save = page.get_by_role("button", name="Save settings")
    for key, name, _ in TABS:
        page.get_by_role("tab", name=name, exact=True).click()
        # What is kept for the browser is used at once: there is nothing to save.
        save.wait_for(state="hidden" if key in OWN_TABS else "visible")
        # One section is shown at a time, so the page is not scrolled.
        shown = page.locator(".q-tab-panel > .q-card:visible")
        shown.filter(has=page.get_by_text(name, exact=True)).wait_for()
        expect(shown).to_have_count(1)
        _rest(page)
        assert _found(page) == [], name
    # What is typed on one tab is saved with the others, from any of them.
    page.get_by_role("tab", name="Evidence", exact=True).click()
    page.get_by_label("Runs to keep").fill("120")
    page.get_by_role("tab", name="Screen captures", exact=True).click()
    save.click()
    page.get_by_text("Saved. The next run uses these settings.").wait_for()
    # A tab is opened by its name in the address.
    _open(page, app_url + "/settings?tab=evidence")
    assert page.get_by_label("Runs to keep").input_value() == "120"


def test_a_card_page_fits_a_narrow_window(browser: Browser, app_url: str) -> None:
    """A long name is read whole, and every button stays in the window, when
    the page is zoomed in: 600 wide is a window of 1200 at 200 %."""
    context = browser.new_context(viewport={"width": 600, "height": 900})
    try:
        page = context.new_page()
        _open(page, app_url + "/card/record-shop-demo")
        name = page.get_by_placeholder("Card name")
        name.fill("A card whose name is far too long for one line of a narrow window")
        page.wait_for_timeout(300)
        assert name.evaluate(
            "(field) => field.scrollWidth <= field.clientWidth + 1"
            " && field.scrollHeight <= field.clientHeight + 1"
        )
        outside = page.evaluate(f"""() => [...document.querySelectorAll(
                '#{MAIN_ID} button')].filter(
                (button) => button.getBoundingClientRect().right > innerWidth + 1
            ).map((button) => button.innerText || button.getAttribute('aria-label'))""")
        assert outside == []
    finally:
        context.close()


@pytest.mark.parametrize("width", (1280, 800))
def test_the_menu_stands_beside_a_wide_page_and_folds_away_on_a_narrow_one(
    browser: Browser, app_url: str, width: int
) -> None:
    context = browser.new_context(viewport={"width": width, "height": 800})
    try:
        page = context.new_page()
        _open(page, app_url + "/runs")
        menu = page.get_by_role("navigation", name="Menu")
        runs = menu.get_by_role("link", name="Runs")
        if width < 1024:
            # Folded away, out of the way of the keyboard too, until asked for.
            assert runs.count() == 0
            page.get_by_role("button", name="Menu").click()
            # Off the button, and its tooltip gone, before the scan.
            page.mouse.move(width / 2, 700)
            page.wait_for_function(
                "!document.querySelector('[id^=\"q-portal--tooltip\"]')"
            )
        runs.wait_for()
        assert runs.get_attribute("aria-current") == "page"
        results = menu.get_by_role("group", name="Results")
        assert results.get_by_role("link", name="Dashboard").count() == 1
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert _found(page) == []
    finally:
        context.close()


def test_the_devices_page_has_a_tab_for_each_platform(page: Page, app_url: str) -> None:
    _open(page, app_url + "/devices")
    android = page.get_by_role("tab", name="Android")
    ios = page.get_by_role("tab", name="iOS")
    assert android.get_attribute("aria-selected") == "true"
    ios.click()
    page.wait_for_timeout(400)
    assert ios.get_attribute("aria-selected") == "true"
    # The run on several devices has a page of its own now.
    assert page.get_by_text("Devices and browsers").count() == 0
    # The tab open last opens again.
    _open(page, app_url + "/devices")
    assert page.get_by_role("tab", name="iOS").get_attribute("aria-selected") == "true"
    page.get_by_role("tab", name="Android").click()


def test_a_card_runs_on_several_browsers_from_its_own_page(
    page: Page, app_url: str
) -> None:
    _open(page, app_url + "/card/record-shop-demo")
    page.get_by_role("button", name="Other ways to run").click()
    page.get_by_text("On several devices or browsers…").click()
    dialog = page.get_by_role("dialog")
    dialog.get_by_label("Devices and browsers").click()
    offered = page.get_by_role("option").all_inner_texts()
    # A web card runs on browsers: no device and no API.
    assert "Chromium" in offered and "API" not in offered
    assert not any("·" in option for option in offered)
    page.get_by_role("option", name="Chromium").click()
    page.get_by_role("option", name="Firefox").click()
    page.keyboard.press("Escape")
    assert dialog.get_by_role("radio", name="Spread").count() == 0
    dialog.get_by_role("button", name="Show the plan").click()
    plan = dialog.locator(".nicegui-log")
    plan.get_by_text("web:firefox").wait_for(timeout=30_000)
    assert "web:chromium" in plan.inner_text()
    assert "record-shop-demo" in plan.inner_text()
    # Off the button that was pressed, and its focus ring, before the scan.
    page.mouse.move(5, 5)
    page.evaluate("document.activeElement.blur()")
    page.wait_for_timeout(300)
    assert _found(page) == []


def test_one_page_is_scanned_for_accessibility_without_a_card(
    page: Page, app_url: str, site_url: str
) -> None:
    _open(page, app_url + "/accessibility")
    page.get_by_label("Address").fill(site_url.split("://")[1] + "/a11y-bad.html")
    page.get_by_role("button", name="Check the page").click()
    page.get_by_text("Buttons must have discernible text").wait_for(timeout=60_000)
    _rest(page)
    # What was found is shown as a card's run shows it, and the page with it
    # still passes its own scan.
    assert _found(page) == []
    # The check is kept as a card, to run again.
    page.get_by_role("button", name="Keep as a card").click()
    page.wait_for_url("**/card/**")
    assert (
        page.get_by_placeholder("Card name")
        .input_value()
        .startswith("Accessibility of 127.0.0.1:")
    )


def test_one_page_is_checked_in_a_main_and_a_target_language(
    page: Page, app_url: str, site_url: str
) -> None:
    _open(page, app_url + "/localization")
    page.get_by_label("Address").fill(f"{site_url}/l10n.html")
    page.get_by_role("button", name="Check the page").click()
    # Without a target language there is nothing to compare.
    page.get_by_text("Choose at least one target language.").wait_for()
    page.get_by_label("Target languages").click()
    page.get_by_role("option", name="German (Germany) · de-DE").click()
    page.keyboard.press("Escape")
    page.get_by_label("Where the app keeps its language").click()
    page.get_by_role("option", name="A parameter in the address").click()
    page.get_by_label("Parameter name, for example lang").fill("lang")
    page.get_by_role("button", name="Check the page").click()
    german = page.get_by_role("heading", name="German (Germany) · de-DE")
    german.wait_for(timeout=90_000)
    assert page.get_by_role("heading", name="English (United Kingdom) · en-GB").count()
    assert page.get_by_text("order.state.label").count() == 1
    _rest(page)
    assert _found(page) == []
    # The choices are there again on the next visit.
    _open(page, app_url + "/localization")
    assert page.get_by_label("Address").input_value() == f"{site_url}/l10n.html"
    assert page.get_by_text("German (Germany) · de-DE").count() == 1


# Stands in for the screen, which a browser in a test cannot share: a canvas
# that changes colour on every frame.
_SCREEN = """
navigator.mediaDevices.getDisplayMedia = async () => {
  const canvas = document.createElement("canvas");
  canvas.width = 320;
  canvas.height = 200;
  const pen = canvas.getContext("2d");
  let hue = 0;
  setInterval(() => {
    hue = (hue + 9) % 360;
    pen.fillStyle = `hsl(${hue} 70% 45%)`;
    pen.fillRect(0, 0, 320, 200);
  }, 40);
  return canvas.captureStream(25);
};
"""


def test_the_screen_is_captured_kept_opened_and_deleted(
    page: Page, app_url: str
) -> None:
    page.add_init_script(script=_SCREEN)
    _open(page, app_url + "/captures")
    page.get_by_role("button", name="Screen", exact=True).click()
    page.get_by_role("button", name="Take a screenshot").click()
    page.get_by_text(re.compile(r"^Saved image-.*\.png$")).wait_for(timeout=30_000)
    page.get_by_role("button", name="Start recording").click()
    page.get_by_text("Recording 0:0").wait_for(timeout=10_000)
    page.wait_for_timeout(1500)
    page.get_by_role("button", name="Stop recording").click()
    page.get_by_text(re.compile(r"^Saved video-.*\.mp4$")).wait_for(timeout=60_000)
    tiles = page.get_by_role("button", name=re.compile(r"^Open (image|video)-"))
    tiles.nth(1).wait_for()
    assert tiles.count() == 2
    _rest(page)
    assert _found(page) == []
    # A video opens large, to play.
    page.get_by_role("button", name=re.compile(r"^Open video-")).click()
    viewer = page.get_by_role("dialog")
    viewer.locator("video").wait_for()
    _rest(page)
    assert _found(page) == []
    viewer.get_by_role("button", name="Delete").click()
    sure = page.get_by_role("dialog").filter(has_text="This cannot be undone.")
    sure.get_by_role("button", name="Delete").click()
    page.get_by_text(re.compile(r"^Deleted video-")).wait_for()
    assert tiles.count() == 1


def _size(page: Page, name: str) -> list[int]:
    """How wide and how high a picture of the library is."""
    size: list[int] = page.evaluate(
        """async (name) => {
          const file = await fetch(`/captures/file/${name}`);
          const picture = await createImageBitmap(await file.blob());
          return [picture.width, picture.height];
        }""",
        name,
    )
    return size


def test_a_shortcut_takes_a_screenshot_of_an_area_or_of_the_whole_picture(
    page: Page, app_url: str
) -> None:
    page.add_init_script(script=_SCREEN)
    _open(page, app_url + "/settings?tab=captures")
    box = page.get_by_label("Click here, then press the keys")
    expect(box).to_have_value("")
    box.click()
    page.get_by_text("Press the keys now.").wait_for()
    # A letter alone would be taken from every box one types in.
    page.keyboard.press("s")
    page.get_by_text("Nothing was changed.").wait_for()
    expect(box).to_have_value("")
    # The box shows the keys held as they go down. A Mac's keyboard calls
    # the key Control.
    page.keyboard.down("Control")
    expect(box).to_have_value(re.compile(r"^(Ctrl|Control)\+…$"))
    page.keyboard.down("Shift")
    expect(box).to_have_value(re.compile(r"^(Ctrl|Control)\+Shift\+…$"))
    page.keyboard.press("s")
    page.keyboard.up("Shift")
    page.keyboard.up("Control")
    expect(box).to_have_value(re.compile(r"^(Ctrl|Control)\+Shift\+S$"))
    # Tab leaves the box, as it leaves any other.
    page.keyboard.press("Tab")
    expect(box).not_to_be_focused()
    expect(box).to_have_value(re.compile(r"^(Ctrl|Control)\+Shift\+S$"))
    _rest(page)
    assert _found(page) == []
    # The keys are heard on another page. Esc takes nothing.
    _open(page, app_url + "/runs")
    chooser = page.get_by_role("dialog", name="Choose the area to keep")
    saved = page.get_by_text(re.compile(r"^Saved image-.*\.png$"))
    page.keyboard.press("Control+Shift+S")
    chooser.wait_for()
    _rest(page)
    assert _found(page) == []
    page.keyboard.press("Escape")
    chooser.wait_for(state="detached")
    # Enter keeps the whole picture.
    page.keyboard.press("Control+Shift+S")
    chooser.wait_for()
    page.keyboard.press("Enter")
    saved.wait_for(timeout=30_000)
    whole = saved.inner_text().removeprefix("Saved ")
    assert _size(page, whole) == [320, 200]
    # An area dragged on the picture is kept alone.
    page.keyboard.press("Control+Shift+S")
    chooser.wait_for()
    edge = chooser.locator("canvas").bounding_box()
    assert edge is not None
    page.mouse.move(edge["x"] + 20, edge["y"] + 30)
    page.mouse.down()
    page.mouse.move(edge["x"] + 120, edge["y"] + 80, steps=6)
    page.mouse.up()
    part = saved.filter(has_not_text=whole)
    part.wait_for(timeout=30_000)
    assert _size(page, part.inner_text().removeprefix("Saved ")) == [100, 50]
    # Removed, the keys are the browser's own again.
    _open(page, app_url + "/settings?tab=captures")
    page.get_by_role("button", name="Remove the shortcut").click()
    expect(page.get_by_label("Click here, then press the keys")).to_have_value("")
    page.keyboard.press("Control+Shift+S")
    page.wait_for_timeout(500)
    assert chooser.count() == 0


def test_a_picture_is_drawn_on_and_kept_beside_the_original(
    page: Page, app_url: str
) -> None:
    page.add_init_script(script=_SCREEN)
    _open(page, app_url + "/captures")
    page.get_by_role("button", name="Screen", exact=True).click()
    page.get_by_role("button", name="Take a screenshot").click()
    saved = page.get_by_text(re.compile(r"^Saved image-.*\.png$"))
    saved.wait_for(timeout=30_000)
    name = saved.inner_text().removeprefix("Saved ")
    page.get_by_role("button", name=f"Open {name}").click()
    page.get_by_role("dialog").get_by_role("button", name="Edit").click()
    drawing = page.locator(f"#{STAGE_ID} canvas.upper-canvas")
    drawing.wait_for()
    for dark in (False, True):
        if dark:
            page.get_by_role("button", name=_DARK).click()
        _rest(page)
        assert _found(page) == []
    # A box dragged out, and a numbered step put down with a click.
    page.get_by_role("button", name="Box", exact=True).click()
    corner = drawing.bounding_box()
    assert corner is not None
    left, top = corner["x"], corner["y"]
    page.mouse.move(left + 20, top + 20)
    page.mouse.down()
    page.mouse.move(left + 120, top + 90, steps=6)
    page.mouse.up()
    page.get_by_role("button", name="Numbered step").click()
    page.mouse.click(left + 160, top + 120)
    assert page.evaluate("sentinelEditor.count()") == 2
    page.get_by_role("button", name="Save", exact=True).click()
    edited = name.replace(".png", "-edited.png")
    page.get_by_text(f"Saved {edited}").wait_for(timeout=30_000)
    # Opened again, the shapes are there to move, on the original picture.
    _open(page, f"{app_url}/captures/edit/{edited}")
    page.wait_for_function("window.sentinelEditor && sentinelEditor.count() === 2")
    _open(page, app_url + "/captures")
    page.get_by_role("button", name=f"Open {edited}").wait_for()
    page.get_by_role("button", name=f"Open {name}").wait_for()


def test_a_recording_is_cut_and_kept_beside_the_original(
    page: Page, app_url: str
) -> None:
    page.add_init_script(script=_SCREEN)
    _open(page, app_url + "/captures")
    page.get_by_role("button", name="Screen", exact=True).click()
    page.get_by_role("button", name="Start recording").click()
    page.get_by_text("Recording 0:0").wait_for(timeout=10_000)
    page.wait_for_timeout(2500)
    page.get_by_role("button", name="Stop recording").click()
    saved = page.get_by_text(re.compile(r"^Saved video-.*\.mp4$"))
    saved.wait_for(timeout=60_000)
    name = saved.inner_text().removeprefix("Saved ")
    page.get_by_role("button", name=f"Open {name}").click()
    page.get_by_role("dialog").get_by_role("button", name="Cut").click()
    page.locator(f"#{VIDEO_ID}").wait_for()
    page.get_by_text(" kept of ").wait_for()
    for dark in (False, True):
        if dark:
            page.get_by_role("button", name=_DARK).click()
        _rest(page)
        assert _found(page) == []
    page.get_by_label("End (seconds)").fill("1")
    page.keyboard.press("Tab")
    page.get_by_text("0:01.0 kept of").wait_for()
    page.get_by_role("button", name="Save", exact=True).click()
    edited = name.replace(".mp4", "-edited.mp4")
    page.get_by_text(f"Saved {edited}").wait_for(timeout=60_000)


def test_the_inspector_takes_a_screenshot_and_records_its_page(
    page: Page, app_url: str, site_url: str
) -> None:
    _open(page, app_url + "/inspector?device=browser")
    page.get_by_label("Address").fill(f"{site_url}/a11y-good.html")
    page.get_by_role("button", name="Open", exact=True).click()
    # Playwright waits for the button to be switched on: the page is held.
    page.get_by_role("button", name="Take a screenshot").click(timeout=60_000)
    saved = page.get_by_text(re.compile(r"^Saved image-.*\.png$"))
    saved.wait_for(timeout=30_000)
    page.get_by_role("button", name="Start recording").click()
    page.get_by_text("Recording 0:0").wait_for(timeout=10_000)
    # The notice goes after a few seconds, and fades as it goes: scanned in
    # that moment, its text is too faint to read. It is waited out.
    saved.wait_for(state="hidden", timeout=20_000)
    _rest(page)
    assert _found(page) == []
    page.wait_for_timeout(1500)
    page.get_by_role("button", name="Stop recording").click()
    page.get_by_text(re.compile(r"^Saved video-.*\.mp4$")).wait_for(timeout=60_000)
    _open(page, app_url + "/captures")
    tiles = page.get_by_role("button", name=re.compile(r"^Open (image|video)-"))
    tiles.first.wait_for()
    assert page.get_by_role("button", name=re.compile(r"^Open video-.*\.mp4$")).count()


def test_the_web_app_answers_only_to_its_own_address(app_url: str) -> None:
    """A page from elsewhere reaches nothing: neither by a name of its own
    that points at this computer, nor by sending the web app a file."""

    def ask(path: str, method: str = "GET", **headers: str) -> int:
        asked = urllib.request.Request(  # nosec B310: the web app's own address
            app_url + path,
            method=method,
            headers=headers,
            data=b"" if method == "POST" else None,
        )
        try:
            with urllib.request.urlopen(asked, timeout=20) as reply:  # nosec B310
                return int(reply.status)
        except urllib.error.HTTPError as error:
            return error.code

    assert ask("/") == 200
    assert ask("/", Host="evil.example") == 403
    upload = "/captures/upload?kind=image"
    assert ask(upload, "POST", Origin="https://evil.example") == 403
    # From its own page the same request is taken up, and found empty.
    assert ask(upload, "POST", Origin=app_url) != 403


def test_a_load_test_is_set_up_run_and_read(
    page: Page, app_url: str, site_url: str
) -> None:
    _open(page, app_url + "/card/record-shop-api-query-params")
    page.get_by_text("Card settings", exact=True).click()
    page.get_by_label("Address of the API").fill(site_url)
    page.get_by_role("button", name="Set up").click()
    time_held = page.get_by_label("How long", exact=True)
    time_held.fill("soon")
    page.get_by_text("Write a time, such as 30s, 5m or 1h").wait_for()
    page.get_by_role("button", name="Run load").click()
    page.get_by_text("A load setting is not understood").wait_for()
    time_held.fill("30s")
    page.get_by_label("Time to start the users").fill("1s")
    page.get_by_text("up to 10 users, about 31 s").wait_for()
    # An empty number says what it wants, and is not saved as something else.
    users = page.get_by_label("Virtual users", exact=True)
    users.fill("")
    page.get_by_text("Write a number from 1").wait_for()
    page.get_by_role("button", name="Save", exact=True).click()
    page.get_by_text("A load setting is not understood").last.wait_for()
    users.fill("6")
    page.get_by_text("up to 6 users, about 31 s").wait_for()
    # What was typed for one request is forgotten with its field.
    page.get_by_label("99% faster than").fill("soon")
    page.get_by_text("Write a time, such as 800ms or 1.5s").wait_for()
    page.get_by_label("Thresholds of").click()
    page.get_by_role("option", name="GET").first.click()
    expect(page.get_by_label("99% faster than")).to_have_value("")
    # The YAML has what the form was changed to, and the form what is applied.
    page.get_by_text("As YAML").click()
    box = page.get_by_label("Load settings as YAML")
    expect(box).to_have_value(re.compile("users: 6"))
    box.fill(box.input_value() + "max_errors: 9\n")
    page.get_by_role("button", name="Apply", exact=True).click()
    page.get_by_text("Applied").wait_for()
    expect(page.get_by_label("End after this many failed requests")).to_have_value("9")
    expect(users).to_have_value("6")
    assert not _found(page)
    page.get_by_role("button", name="Run load").click()
    page.get_by_text(re.compile(r"^[2-9] s of 31 s$")).wait_for(timeout=20_000)
    _rest(page)
    page.get_by_role("button", name="Stop", exact=True).click()
    latest = page.locator('a[href^="/load/"]')
    latest.wait_for(timeout=20_000)
    latest.click()
    page.get_by_text("Stopped by hand").wait_for()
    page.wait_for_timeout(700)  # the page fades in
    assert page.locator("svg.viz-lines").count() == 3
    assert not _found(page)
