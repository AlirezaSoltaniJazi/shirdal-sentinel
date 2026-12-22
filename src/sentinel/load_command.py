"""The ``sentinel load`` command: an API card run as a load test."""

import argparse
import json
import os
import sys
import threading
from pathlib import Path
from typing import Any

from sentinel.load_profile import LoadShape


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


def _load(args: argparse.Namespace) -> int:
    """Run an API card as a load test: many virtual users at once."""
    # pylint: disable=import-outside-toplevel
    # Read only when a load run starts, so other commands start quickly.
    from sentinel.cards import CardStore, load_card
    from sentinel.config import load_settings
    from sentinel.load_testing import prepare_run, progress, save_report, summary
    from sentinel.load_testing import with_changes

    settings = load_settings()
    store = CardStore(settings.cards_dir, settings.local_cards_dir)
    path = store.find(args.card) or Path(args.card)
    if not path.is_file():
        sys.stderr.write(f"There is no card '{args.card}'.\n")
        return 2
    loaded = load_card(path)
    if loaded.card is None:
        sys.stderr.write(f"{path}: {loaded.error}\n")
        return 2
    changes = {
        "shape": args.shape,
        "users": args.users,
        "duration": args.duration,
        "ramp_up": args.ramp_up,
        "think": args.think,
    }
    try:
        card = with_changes(loaded.card, changes)
    except ValueError as error:
        sys.stderr.write(f"{error}\n")
        return 2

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
        return 2
    if args.watched:
        _stop_when_left(ready.run)
    report = ready.run.run()
    saved = save_report(settings, report, args.run_id)
    tell("finished", passed=report["passed"])
    sys.stdout.write("\n" + summary(report) + "\n")
    sys.stdout.write(f"\nReport: {saved}\n")
    if args.json:
        Path(args.json).write_text(json.dumps(report, indent=2), encoding="utf-8")
        sys.stdout.write(f"JSON: {args.json}\n")
    return 0 if report["passed"] else 1


def add_load_command(commands: Any) -> None:
    """The ``load`` command: an API card run by many virtual users at once."""
    parser = commands.add_parser(
        "load",
        help="Run an API card as a load test: many virtual users at once, "
        "with thresholds on speed and errors",
    )
    parser.add_argument("card", help="The card's id or file")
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
        "--quiet", action="store_true", help="Leave out the line printed every second"
    )
    # Between the web app and the run it starts: not for typing.
    for name in ("--run-id", "--events"):
        parser.add_argument(name, default="", help=argparse.SUPPRESS)
    parser.add_argument("--watched", action="store_true", help=argparse.SUPPRESS)
    parser.set_defaults(handler=_load)
