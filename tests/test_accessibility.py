"""Accessibility levels, and the scans a run makes by itself between steps."""

from pathlib import Path
from typing import Any

import pytest

from sentinel.compiler.compiler import Compiler
from sentinel.config import Settings
from sentinel.engine.axe import scan_page
from sentinel.engine.driver import PlaywrightDriver
from sentinel.engine.runner import CardRunner, RunOptions
from sentinel.models import AccessibilityWatch, Card, Impact, Step, StepType
from sentinel.pytest_plugin import format_result
from sentinel.results import CardResult, Status, StepResult
from sentinel.ui.run_control import RunHandle, poll


def open_step(url: str) -> Step:
    """A navigate step that needs no Claude."""
    return Step(type=StepType.NAVIGATE, text=f"open {url}", options={"url": url})


def title_step(expected: str) -> Step:
    """A check of the page title, which needs no element and no Claude."""
    return Step(
        type=StepType.ASSERT,
        text=f"the title has {expected}",
        options={"check": "title", "expected": expected},
    )


def run_card(
    driver: PlaywrightDriver,
    settings: Settings,
    card: Card,
    events: list[dict[str, Any]] | None = None,
    **options: Any,
) -> CardResult:
    sink = events.append if events is not None else None
    runner = CardRunner(
        driver, Compiler(settings, None), RunOptions(timeout_ms=2000, **options), sink
    )
    return runner.run(card)


def scans(result: CardResult) -> list[StepResult]:
    return [step for step in result.steps if step.auto]


class TestLevels:
    def test_a_higher_level_checks_at_least_what_the_lower_one_does(
        self, driver: PlaywrightDriver, site_url: str
    ) -> None:
        driver.goto(f"{site_url}/a11y-bad.html")
        found = {
            level: {item["id"] for item in scan_page(driver, level).violations}
            for level in ("wcag21a", "wcag21aa", "wcag21aaa")
        }
        assert found["wcag21a"]  # the page breaks level A rules
        assert found["wcag21a"] <= found["wcag21aa"] <= found["wcag21aaa"]
        # Pale text fails the AA contrast rule, which level A does not have.
        assert "color-contrast" in found["wcag21aa"] - found["wcag21a"]
        # AAA has a stricter contrast rule of its own.
        assert "color-contrast-enhanced" in found["wcag21aaa"] - found["wcag21aa"]

    @pytest.mark.parametrize("standard", ["wcag22a", "wcag22aaa", "wcag21aaa"])
    def test_the_new_levels_run_in_the_scanner(
        self, driver: PlaywrightDriver, site_url: str, standard: str
    ) -> None:
        driver.goto(f"{site_url}/a11y-good.html")
        found = scan_page(driver, standard)
        assert not found.error
        assert found.violations == []

    def test_an_unknown_standard_is_an_error_not_a_pass(
        self, driver: PlaywrightDriver, site_url: str
    ) -> None:
        driver.goto(f"{site_url}/a11y-good.html")
        assert "Unknown accessibility standard" in scan_page(driver, "wcag9").error

    def test_a_step_can_ask_for_aaa(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        card = Card(
            name="AAA",
            steps=[
                open_step(f"{site_url}/a11y-bad.html"),
                Step(
                    type=StepType.ACCESSIBILITY,
                    text="the page is accessible",
                    options={"standard": "wcag22aaa", "fail_on": "serious"},
                ),
            ],
        )
        result = run_card(driver, settings, card)
        check = result.steps[1]
        assert check.status is Status.FAILED
        assert "color-contrast-enhanced" in {item["id"] for item in check.details}


class TestScansWhileRunning:
    def test_a_problem_fails_the_card_but_its_steps_still_run(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        card = Card(
            name="Watched",
            accessibility=AccessibilityWatch(),
            steps=[open_step(f"{site_url}/a11y-bad.html"), title_step("Inaccessible")],
        )
        result = run_card(driver, settings, card)
        own = [step for step in result.steps if not step.auto]
        assert [step.status for step in own] == [Status.PASSED, Status.PASSED]
        (scan,) = scans(result)
        assert scan.status is Status.FAILED and scan.index == 0
        assert scan.type == "accessibility" and "WCAG 2.1 AA" in scan.text
        assert {"image-alt", "color-contrast"} <= {item["id"] for item in scan.details}
        assert result.status is Status.FAILED

    def test_a_clean_page_is_reported_as_scanned(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        card = Card(
            name="Clean",
            accessibility=AccessibilityWatch(),
            steps=[open_step(f"{site_url}/a11y-good.html")],
        )
        result = run_card(driver, settings, card)
        (scan,) = scans(result)
        assert scan.status is Status.PASSED
        assert scan.message == "No WCAG 2.1 AA problems found on this page."
        assert result.passed

    def test_a_card_without_the_setting_is_not_scanned(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        card = Card(name="Plain", steps=[open_step(f"{site_url}/a11y-bad.html")])
        result = run_card(driver, settings, card)
        assert scans(result) == [] and result.passed

    def test_report_only_lists_the_problems_and_passes(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        card = Card(
            name="Report only",
            accessibility=AccessibilityWatch(report_only=True),
            steps=[open_step(f"{site_url}/a11y-bad.html")],
        )
        result = run_card(driver, settings, card)
        (scan,) = scans(result)
        assert scan.status is Status.PASSED and scan.details
        assert "Reported only" in scan.message
        assert result.passed

    def test_problems_below_the_chosen_severity_do_not_fail(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        page = f"{site_url}/a11y-bad.html"
        strict = Card(
            name="Strict",
            accessibility=AccessibilityWatch(fail_on=Impact.SERIOUS),
            steps=[open_step(page)],
        )
        assert run_card(driver, settings, strict).status is Status.FAILED
        lenient = strict.model_copy(deep=True)
        assert lenient.accessibility is not None
        # Only the missing rule group is left, and it is switched off here.
        lenient.accessibility.disabled_rules = [
            "image-alt",
            "label",
            "button-name",
            "color-contrast",
        ]
        result = run_card(driver, settings, lenient)
        assert result.passed, [step.message for step in result.steps]

    def test_each_problem_is_reported_once_per_run(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        card = Card(
            name="Rows",
            accessibility=AccessibilityWatch(),
            data=[{"word": "Inaccessible"}, {"word": "page"}],
            steps=[open_step(f"{site_url}/a11y-bad.html"), title_step("{{word}}")],
        )
        result = run_card(driver, settings, card)
        found = scans(result)
        assert [scan.row for scan in found] == [0]  # row 2 saw nothing new
        own = [step for step in result.steps if not step.auto]
        assert all(step.status is Status.PASSED for step in own)

    def test_scanning_after_every_step_looks_again_on_the_same_address(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        page = f"{site_url}/index.html"
        steps = [
            open_step(page),
            Step(
                type=StepType.ACTION,
                text="put a picture without a description on the page",
                options={
                    "verb": "click",
                    "locator": {"strategy": "css", "value": "h1"},
                },
            ),
        ]
        add_image = (
            "document.addEventListener('DOMContentLoaded', () => "
            "document.querySelector('h1').addEventListener('click', () => "
            "document.querySelector('main').insertAdjacentHTML('beforeend', "
            "'<img src=x.png>')))"
        )

        def run(scan: str) -> CardResult:
            card = Card(
                name=scan,
                accessibility=AccessibilityWatch(scan=scan),  # type: ignore[arg-type]
                steps=[step.model_copy(deep=True) for step in steps],
            )
            driver.page.add_init_script(add_image)
            return run_card(driver, settings, card)

        by_page = run("pages")
        assert [scan.index for scan in scans(by_page)] == [0]
        assert by_page.passed
        by_step = run("steps")
        late = [scan for scan in scans(by_step) if scan.index == 1]
        assert late and late[0].status is Status.FAILED
        assert [item["id"] for item in late[0].details] == ["image-alt"]

    def test_a_page_that_arrives_after_the_click_is_scanned_too(
        self, driver: PlaywrightDriver, settings: Settings, tmp_path: Path
    ) -> None:
        # Signing in: the click returns at once and the next page comes later,
        # while the check after it is already waiting.
        first = (
            "<!doctype html><html lang='en'><title>Sign in</title><main>"
            "<h1>Sign in</h1><button onclick=\"setTimeout(() => "
            "{ location.href = 'home.html' }, 600)\">Login</button></main></html>"
        )
        second = (
            "<!doctype html><html lang='en'><title>Records</title><main>"
            "<h1>Records</h1><img src='logo.png'></main></html>"
        )
        (tmp_path / "sign-in.html").write_text(first, encoding="utf-8")
        (tmp_path / "home.html").write_text(second, encoding="utf-8")
        card = Card(
            name="Sign in",
            accessibility=AccessibilityWatch(),
            steps=[
                open_step((tmp_path / "sign-in.html").as_uri()),
                Step(
                    type=StepType.ACTION,
                    text="click Login",
                    options={
                        "verb": "click",
                        "locator": {"strategy": "role", "value": "button"},
                    },
                ),
                title_step("Records"),
                title_step("Clin"),
            ],
        )
        result = run_card(driver, settings, card)
        found = scans(result)
        # One scan per page: the second comes after the check that waited for it.
        assert [scan.index for scan in found] == [0, 2]
        assert "Sign in" in found[0].text and "Records" in found[1].text
        assert [item["id"] for item in found[1].details] == ["image-alt"]

    def test_a_new_screen_at_the_same_address_is_scanned_too(
        self, driver: PlaywrightDriver, settings: Settings, tmp_path: Path
    ) -> None:
        page = (
            "<!doctype html><html lang='en'><title>Portal</title><main>"
            "<h1>Sign in</h1><button onclick=\"document.querySelector('h1')"
            ".textContent = 'Two-factor authentication'; document.querySelector('main')"
            ".insertAdjacentHTML('beforeend', '<input>')\">Login</button></main></html>"
        )
        (tmp_path / "portal.html").write_text(page, encoding="utf-8")
        card = Card(
            name="Two screens",
            accessibility=AccessibilityWatch(),
            steps=[
                open_step((tmp_path / "portal.html").as_uri()),
                Step(
                    type=StepType.ACTION,
                    text="click Login",
                    options={
                        "verb": "click",
                        "locator": {"strategy": "role", "value": "button"},
                    },
                ),
                title_step("Portal"),
            ],
        )
        found = scans(run_card(driver, settings, card))
        # The address and title stayed; the heading says it is another screen.
        assert [scan.index for scan in found] == [0, 1]
        assert [item["id"] for item in found[1].details] == ["label"]

    def test_a_run_can_switch_scanning_on_for_any_card(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        card = Card(name="Plain", steps=[open_step(f"{site_url}/a11y-bad.html")])
        watch = AccessibilityWatch(standard="wcag21a")
        result = run_card(driver, settings, card, accessibility=watch)
        (scan,) = scans(result)
        assert "WCAG 2.1 A)" in scan.text
        assert "color-contrast" not in {item["id"] for item in scan.details}

    def test_a_failed_scan_gets_its_own_screenshot(
        self,
        driver: PlaywrightDriver,
        site_url: str,
        settings: Settings,
        tmp_path: Path,
    ) -> None:
        card = Card(
            name="Shot",
            accessibility=AccessibilityWatch(),
            steps=[open_step(f"{site_url}/a11y-bad.html")],
        )
        result = run_card(driver, settings, card, artifacts_dir=tmp_path)
        (scan,) = scans(result)
        assert scan.screenshot == "step-1-accessibility.png"
        assert (tmp_path / scan.screenshot).is_file()


class TestReporting:
    def test_the_web_app_keeps_scans_apart_from_the_steps(
        self,
        driver: PlaywrightDriver,
        site_url: str,
        settings: Settings,
        tmp_path: Path,
    ) -> None:
        import json

        events: list[dict[str, Any]] = []
        card = Card(
            name="Watched",
            accessibility=AccessibilityWatch(),
            steps=[open_step(f"{site_url}/a11y-bad.html"), title_step("Inaccessible")],
        )
        run_card(driver, settings, card, events)
        path = tmp_path / "events.jsonl"
        path.write_text("".join(json.dumps(event) + "\n" for event in events))
        handle = RunHandle("run", "card", path, tmp_path / "log")
        assert poll(handle)
        assert sorted(handle.steps) == [0, 1]
        assert handle.steps[0]["type"] == "navigate"  # not replaced by the scan
        assert list(handle.scans) == [0]
        assert [scan["status"] for scan in handle.scans[0]] == ["failed"]
        assert handle.summary is not None and handle.summary["status"] == "failed"

    def test_the_text_report_marks_a_scan_with_a_plus(self) -> None:
        result = CardResult(card_id="c", name="Card")
        result.steps = [
            StepResult(0, "a", "navigate", "open the page", Status.PASSED),
            StepResult(
                0,
                "",
                "accessibility",
                "Accessibility of Shop",
                Status.FAILED,
                auto=True,
            ),
        ]
        text = format_result(result)
        assert "  1. [PASS] navigate: open the page" in text
        assert "     + [FAIL] accessibility: Accessibility of Shop" in text
