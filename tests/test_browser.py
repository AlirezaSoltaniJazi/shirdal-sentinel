"""Engine, compiler and runner against a real browser and the local demo site."""

import socket
import time
from pathlib import Path
from typing import Any

from conftest import FakeLlm, action_answer, assert_answer, ref_of

from sentinel.compiler.compiler import Compiler
from sentinel.config import Settings
from sentinel.engine.driver import PlaywrightDriver
from sentinel.engine.executor import execute
from sentinel.engine.locators import build_target, resolve
from sentinel.engine.runner import CardRunner, RunOptions
from sentinel.models import (
    CompiledNavigate,
    Card,
    Check,
    CompiledAccessibility,
    CompiledAction,
    CompiledAssert,
    Impact,
    Locator,
    Match,
    Step,
    StepType,
    Strategy,
    Target,
    Verb,
)
from sentinel.results import Status

FAST = RunOptions(timeout_ms=2000)


def _css(selector: str, **extra: Any) -> Target:
    return Target(primary=Locator(strategy=Strategy.CSS, value=selector), **extra)


def _search(driver: PlaywrightDriver, site_url: str, word: str = "box") -> None:
    driver.goto(site_url)
    execute(
        driver,
        CompiledAction(verb=Verb.FILL, target=_css("#q"), value=word, submit=True),
        2000,
    )


def _box_answers(prompt: str) -> dict[str, Any]:
    """Scripted Claude for the Box card."""
    if "Step (action)" in prompt:
        return action_answer(
            verb="fill",
            ref=ref_of(prompt, 'placeholder="Search records"'),
            value="Box",
            submit=True,
            description="Search field",
        )
    if "background" in prompt.split("\n", 1)[0]:
        return assert_answer(
            check="background_image",
            ref=ref_of(prompt, "testid=hero"),
            description="Hero",
        )
    return assert_answer(
        check="each_text",
        locator={"strategy": "role", "value": "heading", "name": None, "level": 3},
        expected="box",
        first=5,
        description="Record titles",
    )


def _box_card(site_url: str) -> Card:
    return Card(
        id="box",
        name="Search for Box",
        start_url=site_url,
        steps=[
            Step(type=StepType.NAVIGATE, text="open the shop"),
            Step(type=StepType.ACTION, text="search Box"),
            Step(type=StepType.ASSERT, text="top 5 record titles should contain box"),
            Step(
                type=StepType.ASSERT, text="the hero has an image as background image"
            ),
            Step(
                type=StepType.ACCESSIBILITY, text="no critical accessibility problems"
            ),
        ],
    )


class TestNavigate:
    def test_a_site_that_is_not_running_is_named_as_the_reason(
        self, driver: PlaywrightDriver
    ) -> None:
        with socket.socket() as probe:  # a port nothing listens on
            probe.bind(("127.0.0.1", 0))
            url = f"http://127.0.0.1:{probe.getsockname()[1]}/"
        outcome = execute(driver, CompiledNavigate(url=url), 2000)
        assert outcome.status is Status.FAILED
        assert f"Could not open {url}: nothing is answering" in outcome.message
        assert "Is the site running?" in outcome.message


class TestSnapshot:
    def test_outline_lists_elements_with_refs(
        self, driver: PlaywrightDriver, site_url: str
    ) -> None:
        driver.goto(site_url)
        snapshot = driver.snapshot(20000)
        assert snapshot.title == "Record Shop"
        assert 'placeholder="Search records"' in snapshot.text
        assert 'button "Search"' in snapshot.text
        assert "testid=hero bg-image" in snapshot.text
        assert "Something went wrong" not in snapshot.text  # hidden element
        assert not snapshot.truncated

    def test_visible_child_of_a_hidden_parent_is_listed(
        self, driver: PlaywrightDriver
    ) -> None:
        # Some apps hide a wrapper with `visibility` and show the real page inside it.
        driver.page.set_content(
            '<div style="visibility: hidden"><button>Stays hidden</button>'
            '<div style="visibility: visible"><button>Shown again</button></div></div>'
            '<div style="display: none"><div style="visibility: visible">'
            "<button>Removed</button></div></div>"
        )
        text = driver.snapshot(20000).text
        assert 'button "Shown again"' in text
        assert "Stays hidden" not in text and "Removed" not in text

    def test_meaningless_wrappers_and_generated_ids_are_left_out(
        self, driver: PlaywrightDriver
    ) -> None:
        driver.page.set_content(
            '<div role="presentation"><div role="none"><div role="toolbar" aria-label="Tools">'
            '<button id="id-d84e857b-8602-4165-a1bc-967115fb1066-save">Save</button>'
            '<button id="cancel">Cancel</button><button id="id-260">Help</button></div></div></div>'
            '<div role="region" aria-labelledby="t"><h2 id="t">Details</h2><p>Long text</p></div>'
        )
        assert driver.snapshot(20000).text.splitlines() == [
            'e1 div[role=toolbar] "Tools"',
            ' e2 button "Save" type=submit',
            ' e3 button "Cancel" #cancel type=submit',
            ' e4 button "Help" type=submit',
            'e5 div[role=region] "Details"',
            ' e6 h2 "Details" #t',
            ' e7 p "Long text"',
        ]

    def test_long_table_is_summarised(self, driver: PlaywrightDriver) -> None:
        rows = "".join(
            f"<tr><td>{number}</td><td>Item {number}</td></tr>"
            for number in range(1, 61)
        )
        driver.page.set_content(
            f"<table><thead><tr><th>No</th><th>Name</th></tr></thead>{rows}</table>"
        )
        lines = driver.snapshot(20000).text.splitlines()
        cells = [line for line in lines if " td " in line]
        assert len(cells) == 10  # the first five rows, cell by cell
        assert cells[-1].strip().endswith('td "Item 5"')
        short = [line.strip() for line in lines if " row " in f" {line.strip()} "]
        assert len(short) == 40 and short[0].endswith('row "6 Item 6"')
        assert short[-1].endswith('row "45 Item 45"')
        assert lines[-1].strip() == "… 15 more rows not listed"
        # A row shown as one line can still be picked by its ref.
        ref = short[0].split()[0]
        tagged = Locator(strategy=Strategy.CSS, value=f'[data-sentinel-ref="{ref}"]')
        assert driver.count(tagged) == 1

    def test_outline_is_cut_at_the_limit(
        self, driver: PlaywrightDriver, site_url: str
    ) -> None:
        driver.goto(site_url)
        snapshot = driver.snapshot(200)
        assert snapshot.truncated and "outline cut short" in snapshot.text

    def test_refs_are_removed_again(
        self, driver: PlaywrightDriver, site_url: str
    ) -> None:
        driver.goto(site_url)
        driver.snapshot(20000)
        tagged = Locator(strategy=Strategy.CSS, value="[data-sentinel-ref]")
        assert driver.count(tagged) > 5
        driver.clear_refs()
        assert driver.count(tagged) == 0


class TestBuildTarget:
    def test_orders_verified_locators_by_strategy(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        driver.goto(site_url)
        ref = ref_of(driver.snapshot(20000).text, 'placeholder="Search records"')
        built = build_target(driver, ref, settings.locator_order)
        assert built.target is not None
        assert built.target.primary == Locator(
            strategy=Strategy.ROLE, value="searchbox", name="Search records"
        )
        strategies = [item.strategy for item in built.target.fallbacks]
        # One locator per user-facing strategy, then every distinct CSS and XPath
        # handle (id, name attribute, position).
        assert strategies == [
            Strategy.LABEL,
            Strategy.PLACEHOLDER,
            Strategy.CSS,
            Strategy.CSS,
            Strategy.XPATH,
        ]
        values = [item.value for item in built.target.fallbacks[2:4]]
        assert values == ["#q", 'input[name="q"]']
        for locator in (built.target.primary, *built.target.fallbacks):
            assert driver.matches_ref(locator, ref)

    def test_pinned_strategy_becomes_primary(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        driver.goto(site_url)
        ref = ref_of(driver.snapshot(20000).text, 'button "Search"')
        built = build_target(driver, ref, settings.locator_order, pinned=Strategy.CSS)
        assert built.target is not None
        assert built.target.primary.strategy is Strategy.CSS

    def test_pinned_strategy_that_cannot_work_is_an_error(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        driver.goto(site_url)
        ref = ref_of(driver.snapshot(20000).text, 'button "Search"')
        built = build_target(
            driver, ref, settings.locator_order, pinned=Strategy.TEST_ID
        )
        assert not built.success and "test_id" in (built.error or "")

    def test_ambiguous_guesses_are_dropped(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        _search(driver, site_url, "blue")
        # Two records are "Jazz": text and role+name cannot tell them apart.
        ref = ref_of(driver.snapshot(20000).text, 'span "Jazz"')
        built = build_target(driver, ref, settings.locator_order)
        assert built.target is not None
        assert built.target.primary.strategy in (Strategy.CSS, Strategy.XPATH)


_COUNTRIES = """
<table id="settings"><thead><tr><th>Name</th><th>Country</th><th></th></tr></thead><tbody>
  <tr><td>LP1 - France</td><td>France</td><td><button aria-label="Go to record">›</button>
    <button aria-label="More">…</button></td></tr>
  <tr><td>LP1 - Germany</td><td>Germany</td><td><button aria-label="Go to record">›</button>
    <button aria-label="More">…</button></td></tr>
  <tr><td>LP1 - Spain</td><td>Spain</td><td><button aria-label="Go to record">›</button>
    <button aria-label="More">…</button></td></tr>
</tbody></table>
<p id="opened"></p>
<script>
  document.querySelectorAll('button[aria-label="Go to record"]').forEach((button) =>
    button.addEventListener('click', () => {
      document.getElementById('opened').textContent = button.closest('tr').cells[1].textContent;
    }));
</script>
"""


class TestElementsInRows:
    def test_button_is_found_through_its_row_and_survives_reordering(
        self, driver: PlaywrightDriver, settings: Settings
    ) -> None:
        driver.page.set_content(_COUNTRIES)
        lines = driver.snapshot(20000).text.splitlines()
        row = next(
            index for index, line in enumerate(lines) if '"LP1 - Germany"' in line
        )
        ref = next(line for line in lines[row:] if '"Go to record"' in line).split()[0]
        plain = build_target(driver, ref, settings.locator_order).target
        assert plain is not None and plain.primary.strategy in (
            Strategy.CSS,
            Strategy.XPATH,
        )
        built = build_target(
            driver, ref, settings.locator_order, in_row="Germany"
        ).target
        driver.clear_refs()
        assert built is not None
        assert built.primary == Locator(
            strategy=Strategy.CSS,
            value='tr:has(:text-is("Germany")) >> role=button[name="Go to record"]',
        )
        assert all("Germany" in item.value for item in built.fallbacks)
        # Germany moves from the second row to the first: position-based
        # locators now point at another country, the row-based one does not.
        driver.page.evaluate(
            "() => { const body = document.querySelector('tbody');"
            " body.insertBefore(body.rows[1], body.rows[0]); }"
        )
        click = CompiledAction(verb=Verb.CLICK, target=built)
        assert execute(driver, click, 1500).status is Status.PASSED
        opened = Locator(strategy=Strategy.CSS, value="#opened")
        assert driver.read(opened, "text") == ["Germany"]
        execute(driver, CompiledAction(verb=Verb.CLICK, target=plain), 1500)
        assert driver.read(opened, "text") == ["France"]

    def test_name_that_only_this_row_has_is_not_used(
        self, driver: PlaywrightDriver, settings: Settings
    ) -> None:
        # One row, as after filtering a list: the link's text is the record's
        # own title, which would be wrong for any other record.
        driver.page.set_content(
            "<table><tr><td><a href='#a'>Kind of Blue Box Set</a></td>"
            "<td>1000001</td><td><a href='#b'>Jazz</a></td></tr></table>"
        )
        ref = ref_of(driver.snapshot(20000).text, '"Kind of Blue Box Set"')
        built = build_target(
            driver, ref, settings.locator_order, in_row="1000001"
        ).target
        assert built is not None
        assert (
            built.primary.value == 'tr:has(:text-is("1000001")) >> role=link >> nth=0'
        )

    def test_row_is_picked_by_its_whole_value_not_by_a_part_of_it(
        self, driver: PlaywrightDriver, settings: Settings
    ) -> None:
        # A search for M200261 also lists M2002610: only the first is that row.
        page = (
            "<table><tr><td><a href='#a'>sleep safe Cycler</a></td><td>{first}</td>"
            "</tr><tr><td><a href='#b'>sleep safe Cycler</a></td><td>{second}</td>"
            "</tr></table><script>document.querySelectorAll('a').forEach((a) =>"
            " a.addEventListener('click', () => {{ document.title ="
            " a.closest('tr').cells[1].textContent; }}));</script>"
        )
        driver.page.set_content(page.format(first="M200261", second="M2002610"))
        ref = ref_of(driver.snapshot(20000).text, '"sleep safe Cycler"')
        built = build_target(
            driver, ref, settings.locator_order, in_row="M200261"
        ).target
        driver.clear_refs()
        assert built is not None
        assert built.primary.value == (
            'tr:has(:text-is("M200261")) >> role=link[name="sleep safe Cycler"]'
        )
        click = CompiledAction(verb=Verb.CLICK, target=built)
        for first, second in (("M200261", "M2002610"), ("M2002610", "M200261")):
            driver.page.set_content(page.format(first=first, second=second))
            assert execute(driver, click, 1500).status is Status.PASSED
            assert driver.page.title() == "M200261"

    def test_text_that_is_only_part_of_a_cell_still_finds_the_row(
        self, driver: PlaywrightDriver, settings: Settings
    ) -> None:
        driver.page.set_content(
            "<table><tr><td>LP1 - Germany (EU)</td><td><button>Open</button></td></tr>"
            "<tr><td>LP2 - France (EU)</td><td><button>Open</button></td></tr></table>"
        )
        lines = driver.snapshot(20000).text.splitlines()
        row = next(index for index, line in enumerate(lines) if "Germany" in line)
        ref = next(line for line in lines[row:] if '"Open"' in line).split()[0]
        built = build_target(
            driver, ref, settings.locator_order, in_row="Germany"
        ).target
        assert built is not None
        assert built.primary.value == (
            'tr:has-text("Germany") >> role=button[name="Open"]'
        )

    def test_row_named_in_the_step_is_used_when_claude_names_none(
        self, driver: PlaywrightDriver, settings: Settings
    ) -> None:
        # Claude gives no in_row: without help the button would be found by its
        # position, which is another country's row for the next product.
        driver.page.set_content(_COUNTRIES)
        lines = driver.snapshot(20000).text.splitlines()
        row = next(
            index for index, line in enumerate(lines) if '"LP1 - Germany"' in line
        )
        ref = next(line for line in lines[row:] if '"Go to record"' in line).split()[0]
        built = build_target(
            driver,
            ref,
            settings.locator_order,
            hint="Open the Germany row with its Go to record button",
        ).target
        driver.clear_refs()
        assert built is not None
        assert built.primary.value == (
            'tr:has(:text-is("Germany")) >> role=button[name="Go to record"]'
        )
        assert all("Germany" in item.value for item in built.fallbacks)
        # A step that names no row of the table keeps the ordinary locators.
        ref = ref_of(driver.snapshot(20000).text, '"Go to record"')
        plain = build_target(
            driver, ref, settings.locator_order, hint="Open the first record"
        ).target
        assert plain is not None and "text-is" not in plain.primary.value

    def test_icon_button_in_a_row_is_found_by_the_icons_label(
        self, driver: PlaywrightDriver, settings: Settings
    ) -> None:
        # As in a Power Apps grid: every cell is a link-like button, and the one
        # that opens the record holds nothing but an icon with a label.
        def row(country: str) -> str:
            lookups = "".join(
                f"<td><button role='link' class='ms-Link'>{name}</button></td>"
                for name in ("Depot", "Store", "Team", "Unit", "Owner")
            )
            return (
                f"<tr><td>{country}</td>{lookups}<td><button role='link' "
                "class='ms-Link'><span role='img' aria-label='Go to record'>"
                "&#xf35f;</span></button></td></tr>"
            )

        page = (
            "<table>{rows}</table><script>document.querySelectorAll("
            "'button:has(span)').forEach((b) => b.addEventListener('click', () => "
            "{{ document.title = b.closest('tr').cells[0].textContent; }}));</script>"
        )
        driver.page.set_content(page.format(rows=row("Italy") + row("Germany")))
        button = Locator(
            strategy=Strategy.CSS, value='tr:has-text("Germany") >> button:has(span)'
        )
        ref = driver.tag(button)
        assert ref is not None
        facts = driver.facts(ref)
        assert facts is not None and facts.accessible_name == "Go to record"
        built = build_target(
            driver, ref, settings.locator_order, hint="open the Germany row"
        ).target
        driver.clear_refs()
        assert built is not None
        assert built.primary.value == (
            'tr:has(:text-is("Germany")) >> role=link[name="Go to record"]'
        )
        # For another product Germany is the first row, or there is none.
        click = CompiledAction(verb=Verb.CLICK, target=built)
        driver.page.set_content(page.format(rows=row("Germany") + row("Spain")))
        assert execute(driver, click, 1500).status is Status.PASSED
        assert driver.page.title() == "Germany"
        driver.page.set_content(page.format(rows=row("Italy") + row("Spain")))
        assert execute(driver, click, 1500).status is not Status.PASSED

    def test_cell_holding_a_data_value_identifies_the_row(
        self, driver: PlaywrightDriver, settings: Settings
    ) -> None:
        driver.page.set_content(
            "<table><tr><td><a href='#a'>Kind of Blue Box Set</a></td>"
            "<td>1000001</td></tr></table>"
        )
        ref = ref_of(driver.snapshot(20000).text, '"Kind of Blue Box Set"')
        built = build_target(
            driver, ref, settings.locator_order, anchors=("1000001",)
        ).target
        assert built is not None
        assert built.primary.value == 'tr:has(:text-is("1000001")) >> role=link'

    def test_row_text_that_matches_nothing_falls_back_to_ordinary_locators(
        self, driver: PlaywrightDriver, settings: Settings
    ) -> None:
        driver.page.set_content(_COUNTRIES)
        ref = ref_of(driver.snapshot(20000).text, '"More"')
        built = build_target(driver, ref, settings.locator_order, in_row="Italy").target
        assert built is not None and "Italy" not in built.primary.value


class TestResolve:
    def test_uses_fallback_when_primary_is_gone(
        self, driver: PlaywrightDriver, site_url: str
    ) -> None:
        driver.goto(site_url)
        target = _css("#old-id", fallbacks=[Locator(strategy=Strategy.CSS, value="#q")])
        found = resolve(driver, target, 600)
        assert found.used_fallback and found.locator == target.fallbacks[0]

    def test_reports_everything_it_tried(
        self, driver: PlaywrightDriver, site_url: str
    ) -> None:
        driver.goto(site_url)
        found = resolve(driver, _css("#nope"), 300)
        assert not found.found and found.tried == ["css=#nope"]


class TestAssertions:
    def test_each_text_waits_for_results(
        self, driver: PlaywrightDriver, site_url: str
    ) -> None:
        _search(driver, site_url)
        outcome = execute(
            driver,
            CompiledAssert(
                check=Check.EACH_TEXT,
                target=_css(".record-title"),
                expected="box",
                first=5,
            ),
            2000,
        )
        assert outcome.passed, outcome.message

    def test_each_text_names_the_offender(
        self, driver: PlaywrightDriver, site_url: str
    ) -> None:
        _search(driver, site_url, "b")
        outcome = execute(
            driver,
            CompiledAssert(
                check=Check.EACH_TEXT, target=_css(".record-title"), expected="box"
            ),
            600,
        )
        assert outcome.status is Status.FAILED
        assert "Blue Train" in (outcome.actual or "")

    def test_each_text_fails_when_too_few_elements(
        self, driver: PlaywrightDriver, site_url: str
    ) -> None:
        _search(driver, site_url, "boxer")
        outcome = execute(
            driver,
            CompiledAssert(
                check=Check.EACH_TEXT,
                target=_css(".record-title"),
                expected="box",
                first=5,
            ),
            600,
        )
        assert outcome.status is Status.FAILED and "only 1 elements" in (
            outcome.actual or ""
        )

    def test_count_text_value_and_state(
        self, driver: PlaywrightDriver, site_url: str
    ) -> None:
        _search(driver, site_url)
        checks = [
            CompiledAssert(check=Check.COUNT, target=_css(".record"), expected="7"),
            CompiledAssert(
                check=Check.COUNT,
                target=_css(".record"),
                expected="5",
                match=Match.AT_LEAST,
            ),
            CompiledAssert(
                check=Check.TEXT, target=_css("#status"), expected="7 records found"
            ),
            CompiledAssert(check=Check.VALUE, target=_css("#q"), expected="box"),
            CompiledAssert(check=Check.VISIBLE, target=_css("#results")),
            CompiledAssert(check=Check.HIDDEN, target=_css("#error")),
            CompiledAssert(check=Check.UNCHECKED, target=_css("#in-stock")),
            CompiledAssert(check=Check.ENABLED, target=_css("#q")),
            CompiledAssert(check=Check.FOCUSED, target=_css("#q")),
            CompiledAssert(
                check=Check.ATTRIBUTE, target=_css("#q"), name="type", expected="search"
            ),
            CompiledAssert(
                check=Check.CSS, target=_css("#error"), name="display", expected="none"
            ),
            CompiledAssert(
                check=Check.TITLE, expected="record shop", match=Match.EQUALS
            ),
            CompiledAssert(check=Check.URL, expected="127.0.0.1"),
            CompiledAssert(
                check=Check.TEXT, target=_css("#status"), expected="error", negate=True
            ),
        ]
        for compiled in checks:
            outcome = execute(driver, compiled, 2000)
            assert outcome.passed, f"{compiled.check}: {outcome.message}"

    def test_background_image(self, driver: PlaywrightDriver, site_url: str) -> None:
        driver.goto(site_url)
        hero = CompiledAssert(check=Check.BACKGROUND_IMAGE, target=_css(".hero"))
        plain = CompiledAssert(check=Check.BACKGROUND_IMAGE, target=_css(".plain"))
        assert execute(driver, hero, 1000).passed
        failed = execute(driver, plain, 400)
        assert failed.status is Status.FAILED and failed.actual == "none"

    def test_missing_element_is_reported_as_missing(
        self, driver: PlaywrightDriver, site_url: str
    ) -> None:
        driver.goto(site_url)
        outcome = execute(
            driver, CompiledAssert(check=Check.VISIBLE, target=_css("#nope")), 300
        )
        assert outcome.status is Status.FAILED and outcome.target_missing


class TestActions:
    def test_select_check_and_click(
        self, driver: PlaywrightDriver, site_url: str
    ) -> None:
        _search(driver, site_url)
        for compiled in (
            CompiledAction(verb=Verb.SELECT, target=_css("#sort"), value="Title"),
            CompiledAction(verb=Verb.CHECK, target=_css("#in-stock")),
        ):
            assert execute(driver, compiled, 2000).passed
        first_title = CompiledAssert(
            check=Check.TEXT,
            target=Target(
                primary=Locator(strategy=Strategy.CSS, value=".record-title", nth=0)
            ),
            expected="Box of Rain",
            match=Match.EQUALS,
        )
        assert execute(driver, first_title, 2000).passed
        count = CompiledAssert(check=Check.COUNT, target=_css(".record"), expected="5")
        assert execute(driver, count, 2000).passed

    def test_enter_still_submits_when_typing_renames_the_field(
        self, driver: PlaywrightDriver
    ) -> None:
        # Some apps change a field's label once it has text in it. The lookup
        # that found the empty field would then miss it when pressing Enter.
        driver.page.set_content(
            '<form onsubmit="event.preventDefault(); document.title = \'sent \' + q.value">'
            '<input id="q" aria-label="Product" '
            "oninput=\"this.setAttribute('aria-label', 'Product Filter by keyword')\">"
            "</form>"
        )
        box = Locator(strategy=Strategy.ROLE, value="textbox", name="Product")
        compiled = CompiledAction(
            verb=Verb.FILL, target=Target(primary=box), value="1000001", submit=True
        )
        outcome = execute(driver, compiled, 1500)
        assert outcome.status is Status.PASSED, outcome.message
        assert driver.title() == "sent 1000001" and driver.count(box) == 0

    def test_fallback_is_tried_after_a_short_grace_period(
        self, driver: PlaywrightDriver, site_url: str
    ) -> None:
        driver.goto(site_url)
        target = _css(
            "#renamed", fallbacks=[Locator(strategy=Strategy.CSS, value="#q")]
        )
        started = time.monotonic()
        found = resolve(driver, target, 20000)
        assert found.used_fallback and 1.5 < time.monotonic() - started < 4

    def test_fallback_marks_the_step_healed(
        self, driver: PlaywrightDriver, site_url: str
    ) -> None:
        driver.goto(site_url)
        target = _css(
            "#renamed", fallbacks=[Locator(strategy=Strategy.CSS, value="#q")]
        )
        outcome = execute(
            driver, CompiledAction(verb=Verb.FILL, target=target, value="x"), 600
        )
        assert outcome.passed and outcome.healed and "fallback" in outcome.message

    def test_press_without_target(
        self, driver: PlaywrightDriver, site_url: str
    ) -> None:
        driver.goto(site_url)
        execute(
            driver,
            CompiledAction(verb=Verb.FILL, target=_css("#q"), value="boxer"),
            2000,
        )
        assert execute(
            driver, CompiledAction(verb=Verb.PRESS, value="Enter"), 2000
        ).passed
        count = CompiledAssert(check=Check.COUNT, target=_css(".record"), expected="1")
        assert execute(driver, count, 2000).passed


class TestAccessibility:
    def test_bad_page_fails_with_details(
        self, driver: PlaywrightDriver, site_url: str
    ) -> None:
        driver.goto(f"{site_url}/a11y-bad.html")
        outcome = execute(driver, CompiledAccessibility(), 2000)
        assert outcome.status is Status.FAILED
        found = {item["id"] for item in outcome.details}
        assert {"image-alt", "label", "button-name", "color-contrast"} <= found
        assert outcome.details[0]["impact"] == "critical"
        assert outcome.details[0]["targets"]

    def test_good_page_passes(self, driver: PlaywrightDriver, site_url: str) -> None:
        driver.goto(f"{site_url}/a11y-good.html")
        outcome = execute(driver, CompiledAccessibility(), 2000)
        assert outcome.passed, outcome.message

    def test_threshold_and_disabled_rules(
        self, driver: PlaywrightDriver, site_url: str
    ) -> None:
        driver.goto(f"{site_url}/a11y-bad.html")
        relaxed = CompiledAccessibility(
            fail_on=Impact.CRITICAL,
            disabled_rules=["image-alt", "label", "button-name"],
        )
        outcome = execute(driver, relaxed, 2000)
        assert outcome.passed, outcome.message
        assert any(item["id"] == "color-contrast" for item in outcome.details)

    def test_scope_limits_the_scan(
        self, driver: PlaywrightDriver, site_url: str
    ) -> None:
        driver.goto(f"{site_url}/a11y-bad.html")
        outcome = execute(driver, CompiledAccessibility(scope="h1"), 2000)
        assert outcome.passed, outcome.message


class TestCompileAndRun:
    def test_compiles_once_then_replays_without_claude(
        self,
        driver: PlaywrightDriver,
        site_url: str,
        settings: Settings,
        tmp_path: Path,
    ) -> None:
        card = _box_card(site_url)
        llm = FakeLlm(_box_answers)
        options = RunOptions(allow_ai=True, timeout_ms=2000, artifacts_dir=tmp_path)
        runner = CardRunner(driver, Compiler(settings, llm), options)
        first = runner.run(card)
        assert first.passed, [step.message for step in first.steps]
        assert runner.card_changed
        assert (
            len(llm.prompts) == 3
        )  # one call per action/assert step, none for the rest
        assert (first.input_tokens, first.output_tokens) == (300, 60)
        assert [step.meta.compiled_by for step in card.steps if step.meta] == [
            "rule",
            "claude",
            "claude",
            "claude",
            "rule",
        ]
        assert card.steps[2].meta and "matched 7 elements" in card.steps[2].meta.note

        replay = CardRunner(driver, Compiler(settings, None), FAST)
        second = replay.run(card)
        assert second.passed, [step.message for step in second.steps]
        assert second.input_tokens == 0 and not replay.card_changed
        assert len(llm.prompts) == 3

    def test_uncompiled_step_is_an_error_without_permission(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        card = _box_card(site_url)
        result = CardRunner(
            driver, Compiler(settings, FakeLlm(_box_answers)), FAST
        ).run(card)
        statuses = [step.status for step in result.steps]
        assert statuses[:2] == [Status.PASSED, Status.ERROR]
        assert set(statuses[2:]) == {Status.SKIPPED}
        assert "needs compiling" in result.steps[1].message

    def test_edited_step_is_recompiled(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        card = _box_card(site_url)
        llm = FakeLlm(_box_answers)
        options = RunOptions(allow_ai=True, timeout_ms=2000)
        CardRunner(driver, Compiler(settings, llm), options).run(card)
        card.steps[1].text = "search for Box please"
        CardRunner(driver, Compiler(settings, llm), options).run(card)
        assert len(llm.prompts) == 4

    def test_rejected_answer_gets_one_retry_with_feedback(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        def answers(prompt: str) -> dict[str, Any]:
            if "rejected" not in prompt:
                return assert_answer(
                    check="count",
                    locator={
                        "strategy": "css",
                        "value": ".nope",
                        "name": None,
                        "level": None,
                    },
                    expected="1",
                    match="at_least",
                )
            return assert_answer(
                check="count",
                locator={"strategy": "css", "value": "h1", "name": None, "level": None},
                expected="1",
            )

        card = Card(
            name="retry",
            start_url=site_url,
            steps=[
                Step(type=StepType.NAVIGATE, text="open it"),
                Step(type=StepType.ASSERT, text="there is one main heading"),
            ],
        )
        llm = FakeLlm(answers)
        options = RunOptions(allow_ai=True, timeout_ms=2000)
        result = CardRunner(driver, Compiler(settings, llm), options).run(card)
        assert result.passed, result.steps[1].message
        assert len(llm.prompts) == 2 and "matched 0 elements" in llm.prompts[1]
        assert result.steps[1].input_tokens == 200

    def test_claude_error_is_reported(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        card = Card(
            name="x",
            start_url=site_url,
            steps=[
                Step(type=StepType.NAVIGATE, text="open it"),
                Step(type=StepType.ACTION, text="log in as admin"),
            ],
        )
        llm = FakeLlm(lambda prompt: action_answer(error="There is no login form here"))
        options = RunOptions(allow_ai=True, timeout_ms=2000)
        result = CardRunner(driver, Compiler(settings, llm), options).run(card)
        assert result.steps[1].status is Status.ERROR
        assert "no login form" in result.steps[1].message
        assert card.steps[1].compiled is None

    def test_manual_locator_needs_no_claude(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        card = Card(
            name="manual",
            start_url=site_url,
            steps=[
                Step(type=StepType.NAVIGATE, text="open it"),
                Step(
                    type=StepType.ACTION,
                    text="search",
                    options={
                        "verb": "fill",
                        "value": "train",
                        "submit": True,
                        "locator": {
                            "strategy": "placeholder",
                            "value": "Search records",
                        },
                    },
                ),
                Step(
                    type=StepType.ASSERT,
                    text="one result",
                    options={
                        "check": "count",
                        "expected": "1",
                        "locator": {"strategy": "css", "value": ".record"},
                    },
                ),
                Step(
                    type=StepType.ASSERT,
                    options={"check": "title", "expected": "Record"},
                ),
            ],
        )
        result = CardRunner(driver, Compiler(settings, None), FAST).run(card)
        assert result.passed, [step.message for step in result.steps]


class TestHealing:
    def _broken_card(
        self, site_url: str, settings: Settings, driver: PlaywrightDriver
    ) -> Card:
        card = _box_card(site_url)
        options = RunOptions(allow_ai=True, timeout_ms=2000)
        CardRunner(driver, Compiler(settings, FakeLlm(_box_answers)), options).run(card)
        action = card.steps[1].compiled
        assert isinstance(action, CompiledAction) and action.target is not None
        # Simulate a redesign: every stored locator for the search field is now wrong.
        action.target.primary = Locator(strategy=Strategy.CSS, value="#old-search")
        action.target.fallbacks = []
        return card

    def test_without_heal_the_step_fails_with_a_screenshot(
        self,
        driver: PlaywrightDriver,
        site_url: str,
        settings: Settings,
        tmp_path: Path,
    ) -> None:
        card = self._broken_card(site_url, settings, driver)
        options = RunOptions(timeout_ms=500, artifacts_dir=tmp_path)
        result = CardRunner(driver, Compiler(settings, None), options).run(card)
        assert result.steps[1].status is Status.FAILED
        assert "Could not find Search field" in result.steps[1].message
        assert result.steps[1].screenshot == "step-2.png"
        assert (tmp_path / "step-2.png").stat().st_size > 1000

    def test_heal_recompiles_and_flags_for_review(
        self, driver: PlaywrightDriver, site_url: str, settings: Settings
    ) -> None:
        card = self._broken_card(site_url, settings, driver)
        llm = FakeLlm(_box_answers)
        options = RunOptions(heal=True, timeout_ms=500)
        runner = CardRunner(driver, Compiler(settings, llm), options)
        result = runner.run(card)
        assert result.passed, [step.message for step in result.steps]
        assert result.healed and result.steps[1].healed
        assert "Review the new locator" in result.steps[1].message
        assert len(llm.prompts) == 1 and runner.card_changed
        meta = card.steps[1].meta
        assert meta is not None and meta.healed and meta.needs_review
