"""Handing a value an API step kept to the browser, and cards that use both."""

from pathlib import Path
from typing import Any

import pytest

from sentinel.cards import load_card
from sentinel.compiler.compiler import Compiler
from sentinel.config import Settings
from sentinel.demo_api import ACCOUNT
from sentinel.engine.api import ApiSession
from sentinel.engine.driver import PlaywrightDriver
from sentinel.engine.executor import execute
from sentinel.engine.runner import CardRunner, RunOptions
from sentinel.models import Card, CompiledAction, CompiledRequest, Step, StepType, Verb
from sentinel.platforms import Platform
from sentinel.results import Status
from sentinel.secrets import MASK

ROOT = Path(__file__).resolve().parents[1]
LOGIN = {"email": ACCOUNT["email"], "password": ACCOUNT["password"]}
WHO = {"strategy": "css", "value": "#who"}
SIGNED_IN = "Signed in as Ada Lovelace"


@pytest.fixture
def token(site_url: str) -> str:
    """A token of the demo shop, got as an API step would get it."""
    sent = ApiSession().send(
        CompiledRequest(method="POST", url="/api/login", body=LOGIN), 5000, site_url
    )
    assert sent.answer is not None
    return str(sent.answer.json()["token"])


def _hand(driver: PlaywrightDriver, verb: Verb, value: str, site: str = "") -> Any:
    return execute(driver, CompiledAction(verb=verb, value=value), 2000, site=site)


def _who(driver: PlaywrightDriver) -> str:
    driver.page.wait_for_function(
        "!document.getElementById('who').textContent.startsWith('Looking')"
    )
    return str(driver.page.text_content("#who"))


class TestHandingOver:
    def test_a_storage_entry_before_the_first_page(
        self, driver: PlaywrightDriver, site_url: str, token: str
    ) -> None:
        done = _hand(driver, Verb.SET_STORAGE, f"shop_token={token}", site_url)
        assert done.passed and done.message == "Set the storage shop_token"
        driver.goto(f"{site_url}/account.html")
        assert _who(driver) == SIGNED_IN
        # It is written once: what the app does with it afterwards stays.
        driver.page.click("#sign-out")
        assert _who(driver) == "You are not signed in."

    def test_a_storage_entry_stays_with_its_site(
        self, driver: PlaywrightDriver, site_url: str, token: str
    ) -> None:
        assert _hand(driver, Verb.SET_STORAGE, f"shop_token={token}", site_url).passed
        # The same server under another name is another site to a browser.
        driver.goto(f"{site_url.replace('127.0.0.1', 'localhost')}/account.html")
        assert driver.page.evaluate("localStorage.getItem('shop_token')") is None
        driver.goto(f"{site_url}/account.html")
        assert driver.page.evaluate("localStorage.getItem('shop_token')") == token

    def test_a_storage_entry_on_an_open_page(
        self, driver: PlaywrightDriver, site_url: str, token: str
    ) -> None:
        driver.goto(f"{site_url}/account.html")
        assert _who(driver) == "You are not signed in."
        assert _hand(driver, Verb.SET_SESSION_STORAGE, f"shop_token={token}").passed
        assert driver.page.evaluate("sessionStorage.getItem('shop_token')") == token
        driver.reload()
        assert _who(driver) == SIGNED_IN

    def test_a_cookie(
        self, driver: PlaywrightDriver, site_url: str, token: str
    ) -> None:
        done = _hand(driver, Verb.SET_COOKIE, f"shop_session={token}", site_url)
        assert done.passed and done.message == "Set the cookie shop_session"
        driver.goto(f"{site_url}/account.html")
        assert _who(driver) == SIGNED_IN

    def test_a_header_for_every_request(
        self, driver: PlaywrightDriver, site_url: str, token: str
    ) -> None:
        done = _hand(driver, Verb.SET_HEADER, f"Authorization=Bearer {token}")
        assert done.passed and "carries the header Authorization" in done.message
        driver.goto(f"{site_url}/account.html")
        assert _who(driver) == SIGNED_IN

    def test_what_cannot_be_handed_over_says_why(
        self, driver: PlaywrightDriver
    ) -> None:
        unnamed = _hand(driver, Verb.SET_COOKIE, "just-a-value")
        assert unnamed.status is Status.ERROR
        assert unnamed.message == (
            "A cookie is written name=value, such as session={{token}}"
        )
        nowhere = _hand(driver, Verb.SET_STORAGE, "a=b")
        assert nowhere.status is Status.ERROR
        assert "belongs to a site: open a page first" in nowhere.message


class TestMixedCards:
    def test_the_api_signs_in_and_the_page_shows_it(
        self, driver: PlaywrightDriver, settings: Settings, site_url: str
    ) -> None:
        order = {"strategy": "css", "value": '[data-order="{{order}}"]'}
        bearer = {"Authorization": "Bearer {{token}}"}
        card = Card(
            name="Token, then the page",
            start_url=site_url,
            steps=[
                Step(
                    type=StepType.REQUEST,
                    text="POST /api/login",
                    options={"body": LOGIN, "save": {"token": "body.token"}},
                ),
                Step(
                    type=StepType.REQUEST,
                    text="POST /api/orders",
                    options={
                        "headers": bearer,
                        "body": {"record_id": 8, "quantity": 2},
                        "save": {"order": "body.id"},
                    },
                ),
                Step(
                    type=StepType.ACTION,
                    text="hand {{token}} to the browser",
                    options={"verb": "set_storage", "value": "shop_token={{token}}"},
                ),
                Step(type=StepType.NAVIGATE, text="open /account.html"),
                Step(
                    type=StepType.ASSERT,
                    options={"check": "text", "locator": WHO, "expected": SIGNED_IN},
                ),
                Step(
                    type=StepType.ASSERT,
                    options={
                        "check": "text",
                        "locator": order,
                        "expected": "2 × Blue Train",
                    },
                ),
                Step(
                    type=StepType.REQUEST,
                    text="DELETE /api/orders/{{order}}",
                    options={"headers": bearer, "status": 204},
                ),
                Step(type=StepType.ACTION, options={"verb": "reload"}),
                Step(
                    type=StepType.ASSERT,
                    options={"check": "count", "locator": order, "expected": "0"},
                ),
            ],
        )
        options = RunOptions(timeout_ms=3000)
        result = CardRunner(driver, Compiler(settings, None), options).run(card)
        assert result.passed, [step.message for step in result.steps]
        assert [step.platform for step in result.steps] == [
            *["api"] * 2,
            *["web"] * 4,
            "api",
            *["web"] * 2,
        ]
        assert result.platform == "web"
        # The token is a secret wherever it went: in a step's text too.
        assert result.steps[2].text == f"hand {MASK} to the browser"
        token = max(options.secrets.values(), key=len)
        assert token not in str([step.to_dict() for step in result.steps])

    def test_an_api_card_can_look_at_a_page(
        self, driver: PlaywrightDriver, settings: Settings, site_url: str
    ) -> None:
        card = Card(
            name="Records, and the shop's page",
            platform=Platform.API,
            start_url=site_url,
            steps=[
                Step(type=StepType.REQUEST, text="GET /api/records"),
                Step(
                    type=StepType.NAVIGATE,
                    text="open /index.html",
                    platform=Platform.WEB,
                ),
                Step(
                    type=StepType.ASSERT,
                    options={"check": "title", "expected": "Record Shop"},
                    platform=Platform.WEB,
                ),
                Step(
                    type=StepType.ASSERT,
                    options={"check": "body", "name": "count", "expected": 10},
                ),
            ],
        )
        # A card that touches a page is given a browser by the run.
        assert card.platforms() == [Platform.API, Platform.WEB]
        runner = CardRunner(driver, Compiler(settings, None), RunOptions())
        result = runner.run(card)
        assert result.passed, [step.message for step in result.steps]
        assert [step.platform for step in result.steps] == ["api", "web", "web", "api"]
        assert result.platform == "api"

    def test_the_example_cards_pass(
        self,
        driver: PlaywrightDriver,
        settings: Settings,
        site_url: str,
    ) -> None:
        for name, platforms in (
            ("record-shop-api", {"api"}),
            ("record-shop-api-and-web", {"api", "web"}),
        ):
            card = load_card(ROOT / "cards" / f"{name}.card.yaml").card
            assert card is not None and not card.ai_steps_pending()
            # The examples name the address the demo site has when a person runs it.
            moved = card.model_dump_json().replace("http://127.0.0.1:8765", site_url)
            card = Card.model_validate_json(moved)
            browser = driver if "web" in platforms else None
            runner = CardRunner(
                browser, Compiler(settings, None), RunOptions(timeout_ms=3000)
            )
            result = runner.run(card)
            assert result.passed, (name, [step.message for step in result.steps])
            assert {step.platform for step in result.steps} == platforms
