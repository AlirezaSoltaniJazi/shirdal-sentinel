"""pytest plugin: every ``*.card.yaml`` file is collected as one test.

Plain ``pytest cards/`` replays compiled cards with no AI at all. The extra
flags let Claude compile new steps or heal broken ones, and let the web app
follow a run through an event file.
"""

import json
import os
import re
from collections.abc import Callable, Iterator
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from sentinel.accessibility import STANDARDS
from sentinel.cards import CARD_SUFFIX, load_card, save_card
from sentinel.compiler.claude_cli import ClaudeCli, Llm
from sentinel.compiler.compiler import Compiler
from sentinel.config import BROWSERS, DEVICES, Settings, for_card, load_settings
from sentinel.engine.control import PAUSE, STOP, read_request
from sentinel.browser_logs import CONSOLE, KEEPS, LOG, NETWORK, VIDEO, parse_keep
from sentinel.device_logs import RUN_LOG, LogStream, RunLog, names_of
from sentinel.device_video import ScreenVideo
from sentinel.devices import EMULATOR, PHONE, RUNNING, Device, find_tools
from sentinel.engine.device import DeviceOpen, DeviceSessions
from sentinel.engine.learning import Learner
from sentinel.engine.runner import CardRunner, RunOptions
from sentinel.engine.session import (
    BrowserLogs,
    Sessions,
    resolve_headless,
    resolve_video,
)
from sentinel.locator_store import ElementRow, LocatorStore, locator_diff
from sentinel.models import AccessibilityWatch, Card
from sentinel.network import RUN_FILE, Proxy, free_port
from sentinel.network_devices import RunNetwork
from sentinel.platforms import PLATFORMS, Platform, is_available, not_built
from sentinel.results import CardResult, Status
from sentinel.runs import RunStore, new_run_id
from sentinel.secrets import (
    Discreet,
    hide,
    missing_message,
    read_source,
    resolve,
    split,
)
from sentinel.variables import open_store

_SETTINGS_KEY = pytest.StashKey[Settings]()
_FORCED_KEY = pytest.StashKey[tuple[str, ...]]()
_KEEP_KEY = pytest.StashKey[frozenset[str] | None]()
_TOTALS_KEY = pytest.StashKey[dict[str, float]]()
_HEALED_KEY = pytest.StashKey[list[str]]()
_REPAIRS_KEY = pytest.StashKey[list[ElementRow]]()
# What a person should know about the session and no result says: each once.
_NOTES: list[str] = []
_ICONS = {
    Status.PASSED: "PASS",
    Status.FAILED: "FAIL",
    Status.ERROR: "ERROR",
    Status.SKIPPED: "skip",
}


def pytest_addoption(parser: pytest.Parser) -> None:
    """Register Sentinel's command-line flags."""
    group = parser.getgroup("sentinel", "Sentinel test cards")
    group.addoption(
        "--sentinel-compile",
        action="store_true",
        help="Let Claude compile new or edited steps, and save the result to the card.",
    )
    group.addoption(
        "--sentinel-heal",
        action="store_true",
        help="Let Claude re-find an element whose locators all stopped matching.",
    )
    group.addoption(
        "--sentinel-headed",
        action="store_true",
        help="Show the browser window for every card, whatever the card says.",
    )
    group.addoption(
        "--sentinel-headless",
        action="store_true",
        help="Hide the browser window for every card, whatever the card says.",
    )
    group.addoption(
        "--sentinel-browser",
        default=None,
        choices=sorted(BROWSERS),
        help="Browser to use for this session instead of the one in the settings.",
    )
    group.addoption(
        "--sentinel-device",
        default=None,
        choices=sorted(DEVICES),
        help="Device to emulate for this session instead of the one in the settings.",
    )
    group.addoption(
        "--sentinel-on",
        default=None,
        metavar="TARGET",
        help="Run on this target instead of the one in the settings: "
        "android:DEVICE, ios:DEVICE or web:BROWSER (used by runs on several "
        "devices).",
    )
    group.addoption(
        "--sentinel-lane",
        type=int,
        default=0,
        metavar="N",
        help="The lane of a run on several devices, from 1 (set by 'sentinel run "
        "--on').",
    )
    group.addoption(
        "--sentinel-accessibility",
        default=None,
        choices=sorted(STANDARDS),
        metavar="STANDARD",
        help="Also scan every card's pages for accessibility problems while it "
        f"runs, against one of: {', '.join(STANDARDS)}.",
    )
    group.addoption(
        "--sentinel-env",
        default="",
        help="The environment under Test data whose variables the cards read, "
        "such as Staging. Default: SENTINEL_ENV, then the default environment.",
    )
    group.addoption(
        "--sentinel-keep",
        default=None,
        metavar="WHAT",
        help="What every card of this session keeps, whatever the settings and "
        f"the cards say: any of {', '.join(KEEPS)}, with commas between them, "
        "or 'none'.",
    )
    group.addoption(
        "--sentinel-events",
        default=None,
        metavar="FILE",
        help="Append one JSON line per run event to FILE (used by the web app).",
    )
    group.addoption(
        "--sentinel-run-id",
        default=None,
        metavar="ID",
        help="Run id to store results under (default: generated).",
    )
    group.addoption(
        "--sentinel-control",
        default=None,
        metavar="FILE",
        help="File holding 'pause', 'run' or 'stop', read before every step "
        "(used by the web app).",
    )
    group.addoption(
        "--sentinel-from-row",
        type=int,
        default=1,
        metavar="N",
        help="Start a card with data rows at row N instead of row 1.",
    )
    group.addoption(
        "--sentinel-rows",
        default="",
        metavar="LIST",
        help="Run only these data rows, for example 13,130,151.",
    )


def on_target(
    settings: Settings, target: str | None, lane: int
) -> tuple[Settings, str]:
    """The settings of one lane of a run on several targets, and the browser
    it was told to use, if any.

    ``target`` is ``android:DEVICE``, ``ios:DEVICE`` or ``web:BROWSER``.
    """
    platform, _, name = (target or "").partition(":")
    mobile = replace(settings.mobile, lane=lane)
    browser = ""
    if platform == Platform.ANDROID.value and name:
        mobile = replace(mobile, device=name)
    elif platform == Platform.IOS.value and name:
        mobile = replace(mobile, ios_device=name)
    elif platform == Platform.WEB.value and name:
        if name not in BROWSERS:
            raise pytest.UsageError(f"--sentinel-on: no browser called {name}")
        browser = name
        settings = replace(settings, browser=replace(settings.browser, name=name))
    elif target:
        raise pytest.UsageError(
            f"--sentinel-on is android:DEVICE, ios:DEVICE or web:BROWSER, not {target}"
        )
    return replace(settings, mobile=mobile), browser


def pytest_configure(config: pytest.Config) -> None:
    """Load settings once per session."""
    settings = load_settings(config.rootpath)
    browser = config.getoption("sentinel_browser", None)
    if browser:
        settings = replace(settings, browser=replace(settings.browser, name=browser))
    device = config.getoption("sentinel_device", None)
    if device:
        settings = replace(settings, browser=replace(settings.browser, device=device))
    settings, aimed = on_target(
        settings,
        config.getoption("sentinel_on", None),
        config.getoption("sentinel_lane", 0),
    )
    browser = browser or aimed
    config.stash[_SETTINGS_KEY] = settings
    for platform, info in PLATFORMS.items():
        config.addinivalue_line("markers", f"{platform.value}: {info.label} cards")
    # What the command line chose wins over a card's own choice.
    forced = (("name",) if browser else ()) + (("device",) if device else ())
    config.stash[_FORCED_KEY] = forced
    try:
        config.stash[_KEEP_KEY] = parse_keep(config.getoption("sentinel_keep", None))
    except ValueError as error:
        raise pytest.UsageError(str(error)) from error
    config.stash[_TOTALS_KEY] = {"input": 0, "output": 0, "cost": 0.0, "cards": 0}
    config.stash[_HEALED_KEY] = []
    config.stash[_REPAIRS_KEY] = []


def pytest_collect_file(
    file_path: Path, parent: pytest.Collector
) -> pytest.Collector | None:
    """Collect card files."""
    if file_path.name.endswith(CARD_SUFFIX):
        return CardFile.from_parent(parent, path=file_path)
    return None


class CardFailure(Exception):
    """Raised inside pytest when a card does not pass."""

    def __init__(self, result: CardResult) -> None:
        super().__init__(result.status.value)
        self.result = result


class CardFile(pytest.File):
    """One card file."""

    def collect(self) -> Iterator[pytest.Item]:
        """A card is a single test: its steps depend on each other.

        Card tags become pytest markers, so ``-m "smoke and not external"`` works.
        """
        item = CardItem.from_parent(self, name=self.path.name.removesuffix(CARD_SUFFIX))
        loaded = load_card(self.path)
        if loaded.card is not None:
            # The card's platform is a marker too: ``-m web`` runs the web cards.
            item.add_marker(loaded.card.platform.value)
        for tag in loaded.card.tags if loaded.card else []:
            marker = re.sub(r"\W", "_", tag)
            if marker.isidentifier():
                self.config.addinivalue_line("markers", f"{marker}: card tag")
                item.add_marker(marker)
        yield item


def format_result(result: CardResult) -> str:
    """Step-by-step text report of a card run."""
    where = f" in {result.environment}" if result.environment else ""
    lines = [f"Card '{result.name}'{where}: {result.status.value}"]
    if result.error:
        lines.append(f"  {result.error}")
    shown_row, shown_language = None, ""
    for step in result.steps:
        if step.language != shown_language:
            shown_language, shown_row = step.language, None
            lines.append(f"  Language {step.language}:")
        if step.row is not None and step.row != shown_row:
            shown_row = step.row
            lines.append(f"  Row {step.row + 1} ({step.row_label}):")
        mark = _ICONS[step.status]
        healed = " (healed)" if step.healed else ""
        healed += " (soft check: the run went on)" if step.soft else ""
        # A scan the run made by itself has no number: it is not a step of the card.
        number = "   +" if step.auto else f"{step.index + 1}."
        lines.append(f"  {number} [{mark}] {step.type}: {step.text}{healed}")
        if step.message:
            lines.append(f"       {step.message}")
        if step.screenshot:
            lines.append(f"       screenshot: {step.screenshot}")
        if step.artifact:
            lines.append(f"       file: {step.artifact}")
        for detail in step.details[:10]:
            lines.append(f"       - {_detail_line(detail)}")
        if step.exchange and step.status in (Status.FAILED, Status.ERROR):
            lines += [f"       {line}" for line in _exchange_lines(step.exchange)]
    return "\n".join(lines)


def _exchange_lines(exchange: dict[str, Any]) -> list[str]:
    """A request that failed and the answer to it, short enough for a terminal."""
    lines = [f"> {exchange.get('method', '')} {exchange.get('url', '')}"]
    sent = str(exchange.get("request_body") or "")
    if sent:
        lines.append(f"> {sent[:300]}")
    if "status" in exchange:
        lines.append(f"< {exchange['status']} {exchange.get('reason', '')}".rstrip())
        body = " ".join(str(exchange.get("body") or "").split())
        if body:
            lines.append(f"< {body[:500]}")
    return lines


def _detail_line(detail: dict[str, Any]) -> str:
    """One finding of an accessibility or localization check, on one line."""
    if "level" in detail:  # a localization problem
        note = f" ({detail['note']})" if detail.get("note") else ""
        return f"{detail['level']}: {detail['help']}: \"{detail['text']}\"{note}"
    return (
        f"{detail['impact']}: {detail['id']} — {detail['help']} "
        f"({detail['nodes']} elements)"
    )


def _forced_window(config: pytest.Config) -> bool | None:
    """Headless choice from the command line: True, False, or None for no flag."""
    if config.getoption("sentinel_headless"):
        return True
    if config.getoption("sentinel_headed"):
        return False
    return None


def _chosen_rows(text: str) -> tuple[int, ...]:
    """Row numbers given as ``13,130,151``, counted from 0; others are dropped."""
    numbers = (part.strip() for part in text.split(","))
    return tuple(int(number) - 1 for number in numbers if number.isdigit())


def _watch(config: pytest.Config, card: Card) -> AccessibilityWatch | None:
    """The accessibility scans asked for on the command line, if any.

    Only the standard is replaced: a card that already checks accessibility
    keeps its other choices, such as which severity fails the run.
    """
    standard = config.getoption("sentinel_accessibility")
    if not standard:
        return None
    base = card.accessibility or AccessibilityWatch()
    return base.model_copy(update={"standard": standard})


def _control(path: str | None) -> Callable[[], str] | None:
    """Reads the pause and stop requests of whoever started this run."""
    if not path:
        return None
    starter = os.getppid()

    def read() -> str:
        request = read_request(Path(path))
        if request == PAUSE and os.getppid() != starter:
            return STOP  # the web app is gone: nobody is left to press Continue
        return request

    return read


def _file_run(settings: Settings, run_id: str, result: CardResult) -> None:
    """Put a run into the history. With a limit on how many runs are kept,
    the oldest make room, with their videos, pictures and logs."""
    history = RunStore(settings.db_path)
    history.save(run_id, result)
    history.prune(settings.capture.keep_runs, settings.runs_dir)


def _book(config: pytest.Config, result: CardResult) -> None:
    """Add a finished card to the session totals and the list of repairs."""
    totals = config.stash[_TOTALS_KEY]
    totals["input"] += result.input_tokens
    totals["output"] += result.output_tokens
    totals["cost"] += result.cost_usd
    totals["cards"] += 1
    for step in result.steps:
        if step.healed:
            note = step.message or "passed only after a repair"
            config.stash[_HEALED_KEY].append(
                f"{result.name}, step {step.index + 1} ({step.text}): {note}"
            )


def _run_card(
    card: Card,
    compiler: Compiler,
    options: RunOptions,
    headless: bool,
    sink: Callable[[dict[str, Any]], None],
) -> CardResult:
    """Run the card with what its steps need: an app on a device, a browser,
    both, or neither."""
    on_devices = card.device_platforms()
    if not on_devices:
        return _in_browser(card, compiler, options, headless, sink)
    # One card tests one app, so it has one device platform (the check says
    # so for a card that names two).
    devices = DeviceSessions(compiler.settings, card, on_devices[0])
    try:
        opened = devices.open()
        if opened.driver is None:
            # Without its app the card cannot do what it says.
            result = CardResult(card_id=card.id, name=card.name, error=opened.error)
            result.platform = card.platform.value
            sink({"event": "card_finished", **result.to_dict()})
        else:
            options.screens[on_devices[0]] = opened.driver
            log = _device_log(compiler.settings, card, opened, on_devices[0])
            net = _network_log(compiler.settings, opened, on_devices[0])
            video = _device_video(compiler.settings, card, opened, options)
            filmed: list[str] = []
            try:
                result = _in_browser(card, compiler, options, headless, sink)
            finally:
                # Whatever the run came to, the device reaches the internet
                # directly again, and its recorder is stopped.
                _keep(log, net, options)
                if video is not None:
                    filmed = video.finish()
                    if video.problem:
                        _note(video.problem)
            # Beside the videos of the browser, when the card used one too.
            result.videos = [
                *result.videos,
                *({"device": opened.device, "file": name} for name in filmed),
            ]
        result.device = opened.device
    finally:
        devices.close()
    return result


def _films(card: Card, settings: Settings) -> bool:
    """Whether a run of a card is recorded on video. What the run itself was
    told to keep comes before the card's own choice."""
    if settings.capture.for_run:
        return settings.capture.video
    return resolve_video(card.session.video, settings.capture.video)


def for_run(settings: Settings, keep: frozenset[str] | None) -> Settings:
    """The settings with what this run was told to keep, when it was told."""
    if keep is None:
        return settings
    capture = replace(
        settings.capture,
        video=VIDEO in keep,
        network_log=NETWORK in keep,
        console_log=CONSOLE in keep,
        device_log=LOG in keep,
        for_run=True,
    )
    return replace(settings, capture=capture)


def _note(text: str) -> None:
    """Something for the closing lines of the run, said once."""
    if text not in _NOTES:
        _NOTES.append(text)


def _device_video(
    settings: Settings, card: Card, opened: DeviceOpen, options: RunOptions
) -> ScreenVideo | None:
    """Start to record the screen of the device a card runs on, if the card
    or the settings ask for a video. A run with no folder keeps none."""
    folder = options.artifacts_dir
    if not _films(card, settings) or folder is None or not opened.serial:
        return None
    platform = card.device_platforms()[0]
    kind = PHONE if opened.real else ""
    device = Device(platform, kind, opened.serial, opened.device, serial=opened.serial)
    video = ScreenVideo(device, find_tools(), folder)
    problem = video.begin()
    if problem:
        _note(f"The screen of the device was not recorded: {problem}")
        return None
    return video


def _device_log(
    settings: Settings, card: Card, opened: DeviceOpen, platform: Platform
) -> RunLog | None:
    """Start to follow the log of the device a card runs on, if runs keep it."""
    if not settings.capture.device_log or not opened.serial or card.app is None:
        return None
    device = Device(
        platform,
        PHONE if opened.real else "",
        opened.serial,
        opened.device,
        serial=opened.serial,
    )
    tools = find_tools()
    # The app is on the device by now, so it can be asked what it is called.
    names = names_of(device, tools, card.app.id)
    log = RunLog(LogStream(device, tools), card.app.id, names=names)
    log.begin()
    return log


def _network_log(
    settings: Settings, opened: DeviceOpen, platform: Platform
) -> RunNetwork | None:
    """Send the network of the device a card runs on through a proxy of the
    run's own, if runs keep it. Only an Android device can be pointed at one."""
    wanted = settings.capture.network_log and platform is Platform.ANDROID
    if not wanted or not opened.serial:
        return None
    device = Device(
        platform,
        PHONE if opened.real else EMULATOR,
        opened.serial,
        opened.device,
        state=RUNNING,
        serial=opened.serial,
    )
    # A port of its own: the proxy of the Network log page may be running.
    net = RunNetwork(Proxy(port=free_port()), device, find_tools())
    problem = net.begin()
    if problem:
        _note(f"The network log was not kept: {problem}")
        return None
    return net


def _keep(log: RunLog | None, net: RunNetwork | None, options: RunOptions) -> None:
    """Write what a device said and asked while a card ran, without the values
    of the card's secrets."""

    def clean(text: str) -> str:
        return hide(text, options.secrets) or ""

    folder = options.artifacts_dir
    if log is not None and folder is not None:
        log.finish(folder / RUN_LOG, clean)
    if net is not None:
        # Without a folder nothing is written, and the device is let go.
        net.finish(folder / RUN_FILE if folder else None, clean)


def _in_browser(
    card: Card,
    compiler: Compiler,
    options: RunOptions,
    headless: bool,
    sink: Callable[[dict[str, Any]], None],
) -> CardResult:
    """Run the card: in a browser of its own when any of its steps needs one."""
    settings = compiler.settings
    if not card.uses_browser():
        # Nothing of the card happens on a page: no browser is opened for it.
        return CardRunner(None, compiler, options, sink).run(card)
    video_dir = options.artifacts_dir if _films(card, settings) else None
    logs = BrowserLogs(
        options.artifacts_dir,
        settings.capture.network_log,
        settings.capture.console_log,
        lambda text: hide(text, options.secrets) or "",
    )
    sessions = Sessions(settings, card, headless, video_dir, logs)
    options.open_language = sessions.open_language
    first = card.localization.languages[0] if card.localization else None
    try:
        opened = sessions.open(first)
        if opened.driver is None:
            result = CardResult(card_id=card.id, name=card.name, error=opened.error)
            sink({"event": "card_finished", **result.to_dict()})
        else:
            result = CardRunner(opened.driver, compiler, options, sink).run(card)
    finally:
        sessions.close()
    result.videos = sessions.videos
    result.video = sessions.videos[0]["file"] if sessions.videos else None
    return result


class CardItem(pytest.Item):
    """Runs one card in its own browser session."""

    def runtest(self) -> None:
        """Load, run, store and judge the card."""
        config = self.config
        settings = config.stash[_SETTINGS_KEY]
        run_id = config.getoption("sentinel_run_id") or new_run_id()
        events_path = config.getoption("sentinel_events")
        allow_ai = bool(config.getoption("sentinel_compile"))
        heal = bool(config.getoption("sentinel_heal"))

        def sink(event: dict[str, Any]) -> None:
            if events_path:
                with Path(events_path).open("a", encoding="utf-8") as handle:
                    handle.write(json.dumps({"run_id": run_id, **event}) + "\n")

        loaded = load_card(self.path)
        if loaded.card is None:
            result = CardResult(card_id=self.name, name=self.name, error=loaded.error)
            sink({"event": "card_finished", **result.to_dict()})
            raise CardFailure(result)
        card = loaded.card
        settings = for_run(
            for_card(settings, card.session, config.stash[_FORCED_KEY]),
            config.stash[_KEEP_KEY],
        )
        source = read_source(
            settings.root,
            open_store(settings),
            str(config.getoption("sentinel_env") or ""),
            settings.environments,
        )
        values, missing = resolve(card, source.values)
        secrets, variables = split(card, values, source)
        llm: Llm | None = (
            ClaudeCli(settings.claude, settings.data_dir) if allow_ai or heal else None
        )
        if llm is not None and secrets:
            llm = Discreet(llm, secrets)
        options = RunOptions(
            allow_ai=allow_ai,
            heal=heal,
            timeout_ms=settings.browser.timeout_ms,
            artifacts_dir=settings.runs_dir / run_id,
            screenshots=settings.capture.screenshots,
            learner=Learner(
                LocatorStore(settings.locators_path), settings.locator_order
            ),
            exports_dir=settings.exports_dir,
            control=_control(config.getoption("sentinel_control")),
            # Only a run that may use Claude changes a card.
            keep_card=(lambda kept: save_card(kept, self.path)) if llm else None,
            first_row=int(config.getoption("sentinel_from_row")) - 1,
            only_rows=_chosen_rows(config.getoption("sentinel_rows")),
            accessibility=_watch(config, card),
            secrets=secrets,
            variables=variables,
        )
        headless = resolve_headless(card.session.headless, _forced_window(config))
        problem = "" if is_available(card.platform) else not_built(card.platform)
        if not problem and card.outside():
            problem = source.problem
        if missing and not problem:
            problem = missing_message(missing, source.environment)
        if problem:
            # Without its secrets the card cannot do what it says: no browser
            # is opened for it.
            result = CardResult(card_id=card.id, name=card.name, error=problem)
            result.platform = card.platform.value
            sink({"event": "card_finished", **result.to_dict()})
        else:
            compiler = Compiler(settings, llm)
            result = _run_card(card, compiler, options, headless, sink)
        if card.uses_browser():
            result.browser = settings.browser.name
            # A card that also runs on a device names that device.
            result.device = result.device or settings.browser.device_label()
        result.environment = source.environment if card.outside() else ""
        result.headless = headless
        _file_run(settings, run_id, result)
        _book(config, result)
        if options.learner is not None:
            config.stash[_REPAIRS_KEY] += options.learner.proposed
        self.user_properties.append(("sentinel_run_id", run_id))
        self.user_properties.append(("sentinel_healed", result.healed))
        if not result.passed:
            raise CardFailure(result)

    def repr_failure(  # type: ignore[override]
        self, excinfo: pytest.ExceptionInfo[BaseException], style: Any = None
    ) -> Any:
        """Show the step report instead of a Python traceback."""
        if isinstance(excinfo.value, CardFailure):
            return format_result(excinfo.value.result)
        return super().repr_failure(excinfo)

    def reportinfo(self) -> tuple[Path, int | None, str]:
        """Location line shown by pytest."""
        return self.path, None, f"card: {self.name}"


def pytest_terminal_summary(terminalreporter: Any, config: pytest.Config) -> None:
    """Report how many tokens the session spent on compiling."""
    totals = config.stash.get(_TOTALS_KEY, None)
    if not totals or not totals["cards"]:
        return
    terminalreporter.write_sep("-", "sentinel")
    terminalreporter.write_line(
        f"{int(totals['cards'])} card(s) run. Claude tokens used: "
        f"{int(totals['input'])} in / {int(totals['output'])} out "
        f"(${totals['cost']:.4f})"
    )
    for note in _NOTES:
        terminalreporter.write_line(note, yellow=True)
    healed = config.stash.get(_HEALED_KEY, [])
    if healed:
        terminalreporter.write_line(
            f"{len(healed)} step(s) passed only after a repair. Review them:",
            yellow=True,
        )
        for line in healed:
            terminalreporter.write_line(f"  - {line}", yellow=True)
    repairs = config.stash.get(_REPAIRS_KEY, [])
    if repairs:
        terminalreporter.write_line(
            f"{len(repairs)} locator change(s) are waiting for approval "
            "(web app: Locators, or 'sentinel locators'):",
            yellow=True,
        )
        for row in repairs:
            number = int(row.doc.get("step_index", 0)) + 1
            terminalreporter.write_line(
                f"  #{row.id} {row.doc.get('card_name', row.card_id)}, "
                f"step {number}: {row.doc.get('step_text', '')}"
            )
            for line in locator_diff(row.before, row.locators):
                terminalreporter.write_line(f"      {line.sign} {line.text}")
