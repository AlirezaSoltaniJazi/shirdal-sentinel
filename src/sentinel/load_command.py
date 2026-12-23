"""The ``sentinel load`` command: an API card run as a load test."""

import argparse
import json
import os
import sys
import threading
from pathlib import Path
from typing import Any

from sentinel.load_profile import LoadShape, percent


def _stop_when_left(run: Any) -> None:
    """End the run when the web app that started it closes its line to it: on
    Stop, and when the web app itself is gone, however it ended."""

    def wait() -> None:
        try:
            while os.read(0, 1):
                pass
        except OSError:
            pass
        run.stop()

    threading.Thread(target=wait, daemon=True).start()


def _tolerance(text: str) -> float:
    try:
        return percent(text)
    except ValueError as error:
        raise argparse.ArgumentTypeError(str(error)) from error


def _cards_named(names: list[str], store: Any) -> tuple[list[Any], str]:
    """The cards of these ids, files and folders, or what is wrong with one.

    A folder stands for the cards in it that have load settings.
    """
    # pylint: disable=import-outside-toplevel
    from sentinel.cards import CARD_SUFFIX, load_card

    found: dict[Path, Any] = {}
    for name in names:
        path = store.find(name) or Path(name)
        if path.is_dir():
            some = {}
            for file in sorted(path.rglob(f"*{CARD_SUFFIX}")):
                hidden_by = store.hides(file)
                if hidden_by is not None:
                    file = hidden_by
                loaded = load_card(file)
                if loaded.card is None:
                    # Left out, it would look like a card that passed.
                    return [], f"{file}: {loaded.error}"
                if loaded.card.load:
                    some[file.resolve()] = loaded.card
            if not some:
                return [], f"No card in '{name}' has load settings."
            found |= some
            continue
        if not path.is_file():
            return [], f"There is no card '{name}'."
        loaded = load_card(path)
        if loaded.card is None:
            return [], f"{path}: {loaded.error}"
        found[path.resolve()] = loaded.card
    files: dict[str, Path] = {}
    for file, card in found.items():
        other = files.setdefault(card.id, file)
        if other != file:
            return [], (
                f"Two cards have the id '{card.id}', so the report of one would "
                f"replace the other's: {other} and {file}. Rename one of them."
            )
    return list(found.values()), ""


def _load(args: argparse.Namespace) -> int:
    """Run API cards as load tests, one after another: many virtual users at
    once. The worst of them decides how the command ends."""
    # pylint: disable=import-outside-toplevel
    # Read only when a load run starts, so other commands start quickly.
    from sentinel.cards import CardStore
    from sentinel.config import load_settings
    from sentinel.load_exports import formats_of
    from sentinel.load_history import to_compare_with
    from sentinel.load_testing import with_changes

    settings = load_settings()
    changes = {
        "shape": args.shape,
        "users": args.users,
        "duration": args.duration,
        "ramp_up": args.ramp_up,
        "think": args.think,
    }
    store = CardStore(settings.cards_dir, settings.local_cards_dir)
    cards, problem = _cards_named(args.card, store)
    formats: list[str] = []
    try:
        cards = [with_changes(card, changes) for card in cards]
        formats = formats_of(args.export)
    except ValueError as error:
        problem = problem or str(error)
    if not problem and args.json and len(cards) > 1:
        problem = "--json is for one card: use --export json for several."
    # Every card's, before the first run: a run takes minutes.
    bases: dict[str, Any] = {}
    for card in cards if args.compare and not problem else []:
        bases[card.id], problem = to_compare_with(settings, card.id, args.compare)
        if problem:
            break
    if problem:
        sys.stderr.write(f"{problem}\n")
        return 2
    ended = 0
    for card in cards:
        if len(cards) > 1:
            sys.stdout.write(f"\n== {card.name}\n")
            sys.stdout.flush()
        code, stopped = _run_card(args, settings, card, formats, bases.get(card.id))
        ended = max(ended, code)
        if stopped and card is not cards[-1]:
            sys.stderr.write("Stopped: the cards after this one did not run.\n")
            return max(ended, 1)
    return ended


def _run_card(
    args: argparse.Namespace, settings: Any, card: Any, formats: list[str], base: Any
) -> tuple[int, bool]:
    """One load run, from its first user to its report and the files asked for.
    Returns how it ended, and whether it was stopped by hand."""
    # pylint: disable=import-outside-toplevel
    from sentinel.load_exports import export
    from sentinel.load_history import can_be_baseline, compare, prune, set_baseline
    from sentinel.load_testing import prepare_run, progress, save_report, summary
    from sentinel.runs import new_run_id

    def tell(event: str, **values: Any) -> None:
        """Say how it goes to the web app, when that started the run."""
        if args.events:
            with open(args.events, "a", encoding="utf-8") as events:
                events.write(json.dumps({"event": event, **values}) + "\n")

    def tick(state: dict[str, Any]) -> None:
        tell("tick", **state)
        if not args.quiet:
            sys.stdout.write(progress(state) + "\n")
            sys.stdout.flush()

    ready = prepare_run(
        card, settings, args.env or "", args.allow_production, args.max_users, tick
    )
    if ready.run is None:
        tell("problem", text=ready.problem)
        sys.stderr.write(f"{ready.problem}\n")
        return 2, False
    if args.watched:
        _stop_when_left(ready.run)
    report = {"run_id": args.run_id or new_run_id(), **ready.run.run()}
    if base is not None:
        report["comparison"] = compare(report, base, args.tolerance)
        worse = report["comparison"]["worse"]
        if report["shape"] == base["shape"] == "breakpoint":
            # Where it breaks is what such a run is to find, and no failure.
            report["passed"] = can_be_baseline(report) and not worse
        else:
            report["passed"] = report["passed"] and not worse
    saved = save_report(settings, report, report["run_id"])
    marked = args.set_baseline and can_be_baseline(report)
    if marked and base is not None and report["comparison"]["worse"]:
        marked = False
    if marked:
        set_baseline(settings, card.id, report["run_id"])
    prune(settings, report["run_id"])
    sys.stdout.write("\n" + summary(report) + "\n")
    sys.stdout.write(f"\nReport: {saved}\n")
    if args.json:
        Path(args.json).write_text(json.dumps(report, indent=2), encoding="utf-8")
        sys.stdout.write(f"JSON: {args.json}\n")
    for path in export(report, formats, Path(args.export_to)) if formats else []:
        sys.stdout.write(f"Written: {path.as_posix()}\n")
    if args.set_baseline:
        sys.stdout.write(
            "It is the card's baseline now.\n"
            if marked
            else "It did not pass or was cut short, so it is not made the "
            "baseline.\n"
        )
    tell("finished", passed=report["passed"])
    return 0 if report["passed"] else 1, report["ended"] == "stopped"


def add_load_command(commands: Any) -> None:
    """The ``load`` command: an API card run by many virtual users at once."""
    parser = commands.add_parser(
        "load",
        help="Run an API card as a load test: many virtual users at once, "
        "with thresholds on speed and errors",
    )
    parser.add_argument(
        "card",
        nargs="+",
        help="Cards by id or file, or a folder: every card in it that has load "
        "settings. Several run one after another",
    )
    parser.add_argument(
        "--shape",
        choices=[shape.value for shape in LoadShape if shape is not LoadShape.CUSTOM],
        help="How the users change: smoke (one user, a short while), load "
        "(up, held, down), stress (past the users and back), spike (a sudden "
        "burst), soak (held for long), breakpoint (more until a threshold "
        "breaks). Default: the card's, else load",
    )
    parser.add_argument("--users", type=int, help="How many virtual users")
    parser.add_argument(
        "--duration", help="How long the users are held, such as 30s, 5m or 1h"
    )
    parser.add_argument(
        "--ramp-up", help="How long the users take to start, such as 10s"
    )
    parser.add_argument(
        "--think", help="A pause between one user's turns: 1s, or 1s-3s at random"
    )
    parser.add_argument(
        "--env",
        metavar="ENVIRONMENT",
        help="The environment under Test data whose variables the card reads",
    )
    parser.add_argument(
        "--allow-production",
        action="store_true",
        help="Run even when the environment is named production, prod or live",
    )
    parser.add_argument(
        "--max-users",
        type=int,
        help="The most users allowed at once (default: load.max_users in the "
        "settings, 500)",
    )
    parser.add_argument("--json", metavar="FILE", help="Also write the report here")
    parser.add_argument(
        "--export",
        default="",
        metavar="FORMATS",
        help="Also write the report as html, json, csv or junit: one, or several "
        "with commas",
    )
    parser.add_argument(
        "--export-to",
        default="load-report",
        metavar="FOLDER",
        help="Where --export writes, a file or two per card (default: load-report)",
    )
    parser.add_argument(
        "--compare",
        default="",
        metavar="RUN",
        help="Fail when the run is worse than an earlier one: baseline (the "
        "card's), the id of a kept run, or a report's JSON file or a folder of "
        "them",
    )
    parser.add_argument(
        "--tolerance",
        type=_tolerance,
        default="20%",
        help="How much worse --compare lets the p95 and the rate be (default: 20%%)",
    )
    parser.add_argument(
        "--set-baseline",
        action="store_true",
        help="Compare the card's later runs with this one, when it passes",
    )
    parser.add_argument(
        "--quiet", action="store_true", help="Leave out the line printed every second"
    )
    # Between the web app and the run it starts: not for typing.
    for name in ("--run-id", "--events"):
        parser.add_argument(name, default="", help=argparse.SUPPRESS)
    parser.add_argument("--watched", action="store_true", help=argparse.SUPPRESS)
    parser.set_defaults(handler=_load)
