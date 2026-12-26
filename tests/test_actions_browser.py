"""The actions that are about the browser itself, and waiting, in a real browser."""

import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
from playwright.sync_api import Playwright

from sentinel.compiler.compiler import Compiler
from sentinel.config import DEVICES, NETWORKS, Settings, for_card
from sentinel.engine.driver import PlaywrightDriver
from sentinel.engine.runner import CardRunner, RunOptions
from sentinel.engine.session import open_session
from sentinel.models import Card, SessionConfig, Step, StepType
from sentinel.results import CardResult, Status


def action(text: str, **options: Any) -> Step:
    """A hand-written action: no Claude is needed for it."""
    return Step(type=StepType.ACTION, text=text, options=options)


def css(value: str) -> dict[str, str]:
    return {"strategy": "css", "value": value}


def run(
    driver: PlaywrightDriver, settings: Settings, *steps: Step, timeout_ms: int = 2000
) -> CardResult:
    card = Card(name="Actions", steps=list(steps))
    options = RunOptions(timeout_ms=timeout_ms)
    return CardRunner(driver, Compiler(settings, None), options).run(card)


def opened(site_url: str, page: str = "index.html") -> Step:
    url = f"{site_url}/{page}"
    return Step(type=StepType.NAVIGATE, text=f"open {page}", options={"url": url})


def look(settings: Settings, browser: Any, url: str) -> dict[str, Any]:
    """Open a session of its own with these browser settings and say what it shows.

    It runs in a thread of its own: the tests' shared browser already uses
    this thread, and two cannot share one.
    """

    def visit() -> dict[str, Any]:
        seen: dict[str, Any] = {"error": "", "title": "", "agent": "", "size": []}
        chosen = replace(settings, browser=browser)
        with open_session(chosen, SessionConfig(), headless=True) as session:
            if session.driver is None:
                seen["error"] = session.error or "the browser did not open"
                return seen
            if session.driver.goto(url).success:
                page = session.driver.page
                seen["title"] = session.driver.title()
                seen["agent"] = page.evaluate("navigator.userAgent")
                seen["size"] = page.evaluate("[innerWidth, innerHeight]")
                seen["automated"] = page.evaluate("navigator.webdriver")
        return seen

    with ThreadPoolExecutor(max_workers=1) as worker:
        return worker.submit(visit).result(timeout=120)


class TestRefreshing:
    def test_a_soft_refresh_loads_the_page_again(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        result = run(
            driver,
            settings,
            opened(site_url),
            action("type a word", verb="fill", value="box", locator=css("#q")),
            action("refresh the page", verb="reload"),
        )
        assert [step.status for step in result.steps] == [Status.PASSED] * 3
        assert result.steps[2].message == "Reloaded the page"
        assert driver.page.locator("#q").input_value() == ""  # typed text is gone
        assert not result.steps[2].compiled_now or result.cost_usd == 0

    def test_a_hard_refresh_asks_the_server_for_everything_again(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        run(driver, settings, opened(site_url))
        asked: list[str] = []
        driver.page.on("response", lambda response: asked.append(f"{response.status}"))
        soft = run(driver, settings, action("refresh", verb="reload"))
        after_soft = list(asked)
        asked.clear()
        hard = run(driver, settings, action("hard refresh", verb="hard_reload"))
        assert soft.passed and hard.passed
        assert hard.steps[0].message == "Reloaded the page without the browser's cache"
        # The cache may answer a soft refresh with "not changed" (304); a hard
        # one gets the whole page again (200).
        assert asked[0] == "200", (after_soft, asked)
        # The watching of requests is over: the next visit may use the cache again.
        assert run(driver, settings, opened(site_url)).passed


class TestCookies:
    def test_every_cookie_or_one_by_name(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        run(driver, settings, opened(site_url))
        page = driver.page
        page.evaluate("document.cookie = 'lang=de'; document.cookie = 'seen=yes'")
        one = run(
            driver, settings, action("clear lang", verb="clear_cookies", value="lang")
        )
        assert one.steps[0].message == "Cleared the cookie 'lang'"
        assert page.evaluate("document.cookie") == "seen=yes"
        every = run(driver, settings, action("clear cookies", verb="clear_cookies"))
        assert every.steps[0].message == "Cleared every cookie"
        assert page.evaluate("document.cookie") == ""


class TestConnection:
    def test_offline_and_back(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        result = run(
            driver,
            settings,
            opened(site_url),
            action("go offline", verb="network", value="offline"),
        )
        assert result.steps[1].message == "Connection: Offline (no connection)"
        assert driver.page.evaluate("navigator.onLine") is False
        assert not driver.goto(f"{site_url}/stock.html").success
        back = run(
            driver, settings, action("back online", verb="network", value="strong")
        )
        assert back.passed and driver.page.evaluate("navigator.onLine") is True
        assert driver.goto(f"{site_url}/stock.html").success

    def test_a_weak_connection_is_slower(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        def seconds_to_open() -> float:
            started = time.monotonic()
            assert driver.page.goto(f"{site_url}/stock.html?{started}") is not None
            return time.monotonic() - started

        run(driver, settings, opened(site_url))
        fast = seconds_to_open()
        weak = run(driver, settings, action("weak", verb="network", value="weak"))
        assert weak.passed, weak.steps[0].message
        slow = seconds_to_open()
        # A weak connection adds 400 ms to every request.
        assert slow > fast + 0.3, (fast, slow)
        run(driver, settings, action("strong", verb="network", value="strong"))
        assert seconds_to_open() < slow

    def test_an_unknown_connection_is_an_error(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        result = run(driver, settings, action("5G", verb="network", value="5g"))
        assert result.steps[0].status is Status.ERROR
        assert "Unknown connection '5g'" in result.steps[0].message
        assert set(NETWORKS) == {"strong", "medium", "weak", "offline"}


class TestScrolling:
    def test_to_the_bottom_and_the_top_of_the_page(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        run(driver, settings, opened(site_url))
        page = driver.page
        page.evaluate("document.body.style.height = '4000px'")
        down = run(driver, settings, action("down", verb="scroll_to", value="bottom"))
        assert down.passed and page.evaluate("window.scrollY") > 1000
        up = run(driver, settings, action("up", verb="scroll_to", value="top"))
        assert up.passed and page.evaluate("window.scrollY") == 0
        # Neither needs an element, so neither needs Claude.
        assert not action("down", verb="scroll_to", value="bottom").needs_ai()
        assert action("to the footer", verb="scroll_to").needs_ai()


class TestWaiting:
    LATE = "setTimeout(() => document.body.insertAdjacentHTML('beforeend', '<p id=late>Done</p>'), {ms})"

    def test_wait_until_an_element_shows(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        run(driver, settings, opened(site_url))
        driver.page.evaluate(self.LATE.format(ms=700))
        step = action(
            "wait for it", verb="wait_until", value="visible", locator=css("#late")
        )
        result = run(driver, settings, step)
        assert result.passed
        assert result.steps[0].message.startswith("Waited 0.")
        assert result.steps[0].message.endswith("until css=#late was visible")

    def test_wait_until_an_element_is_gone(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        run(driver, settings, opened(site_url))
        driver.page.evaluate(
            "setTimeout(() => document.querySelector('h1').remove(), 500)"
        )
        gone = action("wait", verb="wait_until", value="hidden", locator=css("h1"))
        assert run(driver, settings, gone).passed
        stays = action("wait", verb="wait_until", value="hidden", locator=css("#q"))
        result = run(driver, settings, stays, timeout_ms=600)
        assert result.steps[0].status is Status.FAILED
        assert "was still not hidden" in result.steps[0].message

    def test_what_cannot_be_waited_for_is_an_error(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        run(driver, settings, opened(site_url))
        odd = action("wait", verb="wait_until", value="purple", locator=css("h1"))
        result = run(driver, settings, odd)
        assert result.steps[0].status is Status.ERROR
        assert "cannot wait for 'purple'" in result.steps[0].message

    def test_a_step_can_wait_longer_than_the_card(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        # The explicit wait: one slow step gets its own time. The implicit
        # wait, 1 second here, stays for all the others.
        check = Step(
            type=StepType.ASSERT,
            text="the late text is there",
            options={"check": "visible", "locator": css("#late")},
        )
        run(driver, settings, opened(site_url))
        driver.page.evaluate(self.LATE.format(ms=1800))
        impatient = run(driver, settings, check.model_copy(), timeout_ms=1000)
        assert impatient.steps[0].status is Status.FAILED
        run(driver, settings, opened(site_url))
        driver.page.evaluate(self.LATE.format(ms=1800))
        patient = check.model_copy(update={"timeout": 6})
        started = time.monotonic()
        assert run(driver, settings, patient, timeout_ms=1000).passed
        assert 1.5 < time.monotonic() - started < 5

    def test_a_step_can_give_up_sooner_than_the_card(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        run(driver, settings, opened(site_url))
        quick = Step(
            type=StepType.ASSERT,
            text="never there",
            timeout=0.5,
            options={"check": "visible", "locator": css("#never")},
        )
        started = time.monotonic()
        result = run(driver, settings, quick, timeout_ms=8000)
        assert result.steps[0].status is Status.FAILED
        assert time.monotonic() - started < 3


class TestACardsOwnBrowser:
    def test_a_card_takes_over_single_settings(self, settings: Settings) -> None:
        session = SessionConfig(
            browser="webkit", device="iphone-15", network="offline", wait=30
        )
        session.user_agent = " MyBot/1.0 "
        own = for_card(settings, session).browser
        assert (own.name, own.device, own.network) == ("webkit", "iphone-15", "offline")
        assert (own.timeout_ms, own.user_agent) == (30000, "MyBot/1.0")
        # What the command line chose wins over the card.
        forced = for_card(settings, session, ("name", "device")).browser
        assert (forced.name, forced.device) == (settings.browser.name, "desktop")
        assert forced.network == "offline"
        assert for_card(settings, SessionConfig()) is settings

    @pytest.mark.parametrize(
        ("browser", "marker"),
        [("webkit", "Safari"), ("edge", "Edg/"), ("chromium", "Chrome")],
    )
    def test_safari_edge_and_chromium_open_a_page(
        self, settings: Settings, site_url: str, browser: str, marker: str
    ) -> None:
        chosen = replace(settings.browser, name=browser)
        seen = look(settings, chosen, f"{site_url}/index.html")
        if "not installed" in seen["error"]:
            pytest.skip(seen["error"])
        assert seen["error"] == "" and seen["title"] == "Record Shop"
        assert marker in seen["agent"]

    def test_a_phone_and_a_user_agent_of_ones_own(
        self, settings: Settings, site_url: str
    ) -> None:
        phone = replace(settings.browser, name="chromium", device="pixel-9")
        seen = look(settings, phone, f"{site_url}/index.html")
        assert seen["size"] == [360, 732] and "Android" in seen["agent"]
        named = replace(phone, device="desktop", user_agent="SentinelTest/1.0")
        assert look(settings, named, f"{site_url}/index.html")["agent"] == (
            "SentinelTest/1.0"
        )

    def test_the_automation_flag_is_hidden_only_when_asked(
        self, settings: Settings, site_url: str
    ) -> None:
        plain = replace(settings.browser, name="chromium")
        assert look(settings, plain, f"{site_url}/index.html")["automated"] is True
        hidden = replace(plain, hide_webdriver=True)
        assert look(settings, hidden, f"{site_url}/index.html")["automated"] is False

    def test_a_slow_connection_is_refused_where_the_browser_cannot_do_it(
        self, settings: Settings, site_url: str
    ) -> None:
        slow = replace(settings.browser, name="firefox", network="weak")
        seen = look(settings, slow, f"{site_url}/index.html")
        if "not installed" in seen["error"]:
            pytest.skip(seen["error"])
        assert "only Chrome, Edge and Chromium can slow" in seen["error"]
        offline = replace(slow, network="offline")
        # Going offline works everywhere: the browser opens, the page does not.
        assert look(settings, offline, f"{site_url}/index.html") == {
            "error": "",
            "title": "",
            "agent": "",
            "size": [],
        }

    def test_an_unknown_setting_is_said_before_any_browser_opens(
        self, settings: Settings
    ) -> None:
        odd = replace(settings.browser, network="5g")
        seen = look(settings, odd, "about:blank")
        assert "Unknown connection '5g'" in seen["error"]

    def test_every_phone_and_tablet_is_one_playwright_knows(
        self, playwright: Playwright
    ) -> None:
        for key, device in DEVICES.items():
            if device.emulates:
                viewport = playwright.devices[device.emulates]["viewport"]
                size = (viewport["width"], viewport["height"])
                assert size == (device.width, device.height), key

    def test_the_card_file_keeps_the_choices(self, tmp_path: Path) -> None:
        from sentinel.cards import load_card, save_card

        card = Card(name="Own browser", steps=[action("refresh", verb="reload")])
        card.session = SessionConfig(browser="edge", device="iphone-16", wait=20)
        card.steps[0].timeout = 45
        path = tmp_path / "own.card.yaml"
        save_card(card, path)
        text = path.read_text()
        assert "browser: edge" in text and "timeout: 45" in text
        loaded = load_card(path).card
        assert loaded is not None and loaded.session == card.session
        assert loaded.steps[0].timeout == 45
