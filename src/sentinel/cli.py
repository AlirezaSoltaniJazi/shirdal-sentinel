"""Command line: ``sentinel ui``, ``run``, ``record``, ``check`` and the rest."""

import argparse
import errno
import socket
import sys
from typing import Any

from sentinel.accessibility import STANDARDS
from sentinel.config import BROWSERS, DEVICES, load_settings
from sentinel.demo import DEMO_HOST, DEMO_PORT
from sentinel.system_info import sentinel_version

_LOOPBACK = ("127.0.0.1", "localhost", "::1")


def _probe_addresses(host: str) -> list[tuple[socket.AddressFamily, str]]:
    """Every address a listener could hold that would shadow ``host``.

    Another program bound to "all addresses" (``0.0.0.0`` or ``::``, which is
    how Docker publishes a port) answers on ``host`` too, yet binding ``host``
    alone still succeeds, so the wildcards are probed as well.
    """
    family = socket.AF_INET6 if ":" in host else socket.AF_INET
    name = "127.0.0.1" if host == "localhost" else host
    addresses = [(family, name), (socket.AF_INET, "0.0.0.0")]
    if socket.has_ipv6:
        addresses.append((socket.AF_INET6, "::"))
        if host in _LOOPBACK:
            addresses.append((socket.AF_INET6, "::1"))
    if host in _LOOPBACK:
        addresses.append((socket.AF_INET, "127.0.0.1"))
    return list(dict.fromkeys(addresses))


def port_is_free(host: str, port: int) -> bool:
    """True when nothing is listening on ``port`` that would answer for ``host``."""
    for family, address in _probe_addresses(host):
        try:
            probe = socket.socket(family, socket.SOCK_STREAM)
        except OSError:
            continue  # this machine has no such address family
        with probe:
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                probe.bind((address, port))
            except OSError as error:
                if error.errno == errno.EADDRNOTAVAIL:
                    continue  # no such address here (IPv6 turned off, say)
                return False
    return True


def free_port(host: str, wanted: int, attempts: int = 50) -> int | None:
    """``wanted`` if it is free, otherwise the next free port after it."""
    for port in range(wanted, min(wanted + attempts, 65536)):
        if port_is_free(host, port):
            return port
    return None


def _ui(args: argparse.Namespace) -> int:
    from sentinel.ui import run_ui

    port = free_port(args.host, args.port)
    if port is None:
        sys.stderr.write(f"No free port found from {args.port} upwards.\n")
        return 1
    if port != args.port:
        sys.stdout.write(f"Port {args.port} is already in use, using {port} instead.\n")
    sys.stdout.write(f"Sentinel is running on http://{args.host}:{port}\n")
    if not args.no_demo:
        from sentinel.demo import start_demo_site

        # The example cards run against the demo site, so it comes along.
        started = start_demo_site() is not None
        note = "is served" if started else "was not started: the port is in use"
        sys.stdout.write(f"Demo site {note} (http://{DEMO_HOST}:{DEMO_PORT})\n")
    sys.stdout.flush()
    run_ui(host=args.host, port=port, show=not args.no_browser)
    return 0


def _run(args: argparse.Namespace) -> int:
    """Run cards through pytest, which is what executes them everywhere."""
    import pytest

    from sentinel.cards import CardStore

    settings = load_settings()
    store = CardStore(settings.cards_dir, settings.local_cards_dir)
    targets = args.cards or [str(folder) for folder in settings.card_folders()]
    # A target is a card id, permanent or personal, or else a path for pytest.
    paths = [str(store.find(target) or target) for target in targets]
    flags = []
    if args.compile:
        flags.append("--sentinel-compile")
    if args.heal:
        flags.append("--sentinel-heal")
    if args.headed:
        flags.append("--sentinel-headed")
    if args.headless:
        flags.append("--sentinel-headless")
    if args.browser:
        flags += ["--sentinel-browser", args.browser]
    if args.device:
        flags += ["--sentinel-device", args.device]
    if args.accessibility:
        flags += ["--sentinel-accessibility", args.accessibility]
    if args.env:
        flags += ["--sentinel-env", args.env]
    if args.keep is not None:
        flags += ["--sentinel-keep", args.keep]
    if args.on:
        return _run_on_several(args, settings, paths, flags)
    # The plugin is already imported by this command, which pytest warns about.
    quiet = ["-W", "ignore::pytest.PytestAssertRewriteWarning"]
    return int(pytest.main([*paths, *flags, *quiet, "--rootdir", str(settings.root)]))


def _run_on_several(
    args: argparse.Namespace, settings: Any, paths: list[str], flags: list[str]
) -> int:
    """Run the cards on the targets of ``--on``: one after another, all at
    once, or spread between them."""
    from pathlib import Path

    import pytest

    from sentinel import devices, spread
    from sentinel.runs import RunStore

    found: list[devices.Device] = []

    def find(text: str) -> spread.Target | None:
        if not found:
            everything = devices.list_devices(devices.find_tools())
            found.extend(d for listing in everything.values() for d in listing.devices)
        device = devices.find(found, text)
        return spread.Target(device.platform, device.id) if device else None

    try:
        targets = [spread.parse_target(text, find) for text in args.on]
    except ValueError as error:
        sys.stderr.write(f"{error}\n")
        return 2
    cards, unloaded = spread.cards_in([Path(path) for path in paths])
    durations: dict[str, list[float]] = {}
    for record in RunStore(settings.db_path).recent(limit=2000):
        durations.setdefault(record.card_id, []).append(record.duration_ms / 1000)
    jobs = spread.weights(cards, durations, args.balance)
    lanes = spread.plan(jobs, targets, args.mode)
    sys.stdout.write(spread.describe(lanes, args.mode, unloaded) + "\n")
    if args.plan:
        return 0
    if not lanes and not unloaded:
        sys.stdout.write("No cards to run.\n")
        return int(pytest.ExitCode.NO_TESTS_COLLECTED)  # as pytest says it
    with spread.appium_for(lanes, settings, args.mode):
        return spread.execute(
            lanes, args.mode, flags, settings.root, _line, unloaded=unloaded
        )


def _line(line: str) -> None:
    sys.stdout.write(line + "\n")
    sys.stdout.flush()


def _init(args: argparse.Namespace) -> int:
    from pathlib import Path

    from sentinel.project import set_up

    done = set_up(Path(args.folder), examples=not args.no_examples)
    say = sys.stdout.write
    say(f"Cards folder: {done.cards_dir}\n")
    if done.copied:
        say(f"Example cards added: {', '.join(done.copied)}\n")
    if done.kept:
        say(f"Already there, left as they are: {', '.join(done.kept)}\n")
    if done.ignored:
        say(f"Added to .gitignore: {', '.join(done.ignored)}\n")
    say(
        "Next: 'playwright install chromium' for a browser, then 'sentinel ui' "
        "for the web app.\n"
    )
    return 0


def _check(args: argparse.Namespace) -> int:
    """Validate card files without running them (used by the pre-commit hook)."""
    from pathlib import Path

    from sentinel.check import check_cards, format_checks

    targets = [Path(item) for item in args.paths] or load_settings().card_folders()
    checks = check_cards(targets)
    sys.stdout.write(format_checks(checks) + "\n")
    return 0 if all(check.success for check in checks) else 1


def _demo(args: argparse.Namespace) -> int:
    """Serve the bundled demo site, a safe target for trying cards out."""
    from sentinel.demo import demo_server

    try:
        server = demo_server(args.host, args.port)
    except OSError as error:
        sys.stderr.write(f"Could not start the demo site: {error}\n")
        return 1
    sys.stdout.write(f"Demo site on http://{args.host}:{args.port} (Ctrl+C to stop)\n")
    sys.stdout.flush()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


def _profile(args: argparse.Namespace) -> int:
    from sentinel.engine.session import open_profile_for_login
    from sentinel.profiles import (
        create_profile,
        find_profile,
        list_profiles,
        normalise_url,
    )

    settings = load_settings()
    if args.profile_command == "list":
        for profile in list_profiles(settings):
            sys.stdout.write(f"{profile.name}\t{profile.id}\t{profile.url}\n")
        return 0
    found = find_profile(settings, args.name)
    if found is None:
        saved = create_profile(settings, args.name, args.url)
        if saved.profile is None:
            sys.stderr.write(f"{saved.error}\n")
            return 1
        found = saved.profile
    url = normalise_url(args.url) or found.url
    error = open_profile_for_login(settings, found.id, url)
    if error:
        sys.stderr.write(f"{error}\n")
        return 1
    return 0


def _record(args: argparse.Namespace) -> int:
    """Record a flow in a visible browser and save it as a new card."""
    import json
    import tempfile
    from pathlib import Path

    from sentinel.cards import CardStore
    from sentinel.engine.record import record_flow
    from sentinel.models import SessionConfig
    from sentinel.profiles import find_profile, normalise_url
    from sentinel.recording import read_actions, recorded_card, to_recording

    settings = load_settings()
    session = SessionConfig()
    if args.profile:
        found = find_profile(settings, args.profile)
        if found is None:
            sys.stderr.write(f"No profile named '{args.profile}'.\n")
            return 1
        session = SessionConfig(mode="profile", profile=found.id)
    with tempfile.TemporaryDirectory(prefix="sentinel-record-") as folder:
        out = Path(folder) / "flow.jsonl"
        error = record_flow(settings, session, normalise_url(args.url), out)
        recording = to_recording(read_actions(out))
    if error or not recording.steps:
        sys.stderr.write(f"{error or 'Nothing was recorded.'}\n")
        return 1
    card = recorded_card(args.name, recording, session, args.group)
    store = CardStore(settings.cards_dir, settings.local_cards_dir)
    path = store.save(card, permanent=args.permanent)
    if args.json:
        result = {"card": card.id, "steps": len(card.steps), "notes": recording.notes}
        sys.stdout.write(json.dumps(result) + "\n")
        return 0
    sys.stdout.write(f"Saved {len(card.steps)} steps as card '{card.id}': {path}\n")
    for note in recording.notes:
        sys.stdout.write(f"  Note: {note}\n")
    return 0


def _locators(args: argparse.Namespace) -> int:
    """List locator repairs waiting for approval, or decide on them."""
    from sentinel.cards import CardStore
    from sentinel.locator_store import LocatorStore, approve, locator_diff, reject

    settings = load_settings()
    store = LocatorStore(settings.locators_path)
    waiting = store.pending()
    if args.locators_command in (None, "list"):
        if not waiting:
            sys.stdout.write("No locator changes are waiting for approval.\n")
        for row in waiting:
            number = int(row.doc.get("step_index", 0)) + 1
            sys.stdout.write(
                f"#{row.id} {row.doc.get('card_name', row.card_id)}, step {number}: "
                f"{row.doc.get('step_text', '')}\n  {row.page}\n"
                f"  {row.doc.get('reason', '')}\n"
            )
            for line in locator_diff(row.before, row.locators):
                sys.stdout.write(f"    {line.sign} {line.text}\n")
        return 0
    if args.which == "all":
        chosen = [row.id for row in waiting]
    elif args.which.isdigit():
        chosen = [int(args.which)]
    else:
        sys.stderr.write("Give the number of a change, or 'all'.\n")
        return 2
    failed = 0
    for row_id in chosen:
        if args.locators_command == "approve":
            cards = CardStore(settings.cards_dir, settings.local_cards_dir)
            decision = approve(store, cards, row_id)
        else:
            decision = reject(store, row_id)
        if decision.success:
            sys.stdout.write(f"#{row_id}: {args.locators_command}d\n")
        else:
            failed += 1
            sys.stderr.write(f"#{row_id}: {decision.error}\n")
    return 1 if failed else 0


def _compare(args: argparse.Namespace) -> int:
    """Compare what two cards exported, the first being the one to trust."""
    from pathlib import Path

    from sentinel.compare import compare_folders, summary, write_report

    settings = load_settings()

    def folder(name: str) -> Path:
        given = Path(name)
        return given if given.is_dir() else settings.exports_dir / name

    source, target = folder(args.source), folder(args.target)
    result = compare_folders(source, target, tuple(args.ignore or ()))
    sys.stdout.write(summary(result, source.name, target.name) + "\n")
    if result.error:
        return 2
    out = settings.exports_dir / f"compare-{source.name}-vs-{target.name}"
    written = write_report(result, out, source.name, target.name)
    sys.stdout.write(
        f"Report: {written[0]}\n"
        f"One table per field, ready to import as data rows: {out / 'by-field'}\n"
    )
    return 1 if result.differences or result.only_in_source else 0


def _devices(args: argparse.Namespace) -> int:
    """List the devices of this computer, or start or stop one of them."""
    from sentinel import devices

    tools = devices.find_tools()
    if args.action in ("connect", "disconnect", "pair"):
        address = args.device or ""
        if args.action == "pair":
            done = devices.pair(tools, address, args.code or "")
        elif args.action == "connect":
            done = devices.connect(tools, address)
        else:
            done = devices.disconnect(tools, address)
        (sys.stdout if done.success else sys.stderr).write(done.message + "\n")
        return 0 if done.success else 1
    found = devices.list_devices(tools)
    if not args.action:
        sys.stdout.write(devices.format_listing(found) + "\n")
        return 0
    everything = [item for listing in found.values() for item in listing.devices]
    device = devices.find(everything, args.device or "")
    if device is None:
        sys.stderr.write(
            f"No device called '{args.device}'. 'sentinel devices' lists them.\n"
        )
        return 2
    if args.action == "stop":
        done = devices.stop(device, tools)
    else:
        logs = load_settings().data_dir / "devices"
        done = devices.start(device, tools, not args.no_window, logs)
        if done.success and device.state == devices.OFF and not args.no_wait:
            sys.stdout.write(f"{done.message}. Waiting until it is running…\n")
            sys.stdout.flush()
            done = devices.wait_until_running(device, tools)
    (sys.stdout if done.success else sys.stderr).write(done.message + "\n")
    return 0 if done.success else 1


def _one_running(wanted: str) -> tuple[Any, Any, str]:
    """The running device a person means, the tools, and why there is none.

    Without a name it is the one device that is running.
    """
    from sentinel import devices

    tools = devices.find_tools()
    found = devices.list_devices(tools)
    running = [d for listing in found.values() for d in listing.devices if d.running]
    device = devices.find(running, wanted) if wanted else None
    if device is None and len(running) == 1 and not wanted:
        device = running[0]
    if device is not None:
        return device, tools, ""
    names = ", ".join(item.name for item in running) or "none"
    return (
        None,
        tools,
        (
            "Name a device that is running. Running now: "
            f"{names}. 'sentinel devices' lists them all."
        ),
    )


def _logs(args: argparse.Namespace) -> int:
    """Follow the log of a device that is running, until Ctrl-C."""
    from pathlib import Path

    from sentinel import device_logs

    device, tools, problem = _one_running(args.device or "")
    if problem:
        sys.stderr.write(problem + "\n")
        return 2
    wanted = device_logs.Filter(
        app=args.app or "", level=device_logs.level_of(args.level), words=args.grep
    )
    stream = device_logs.LogStream(device, tools)
    problem = stream.start()
    if problem:
        sys.stderr.write(problem + "\n")
        return 1
    kept = device_logs.follow(stream, wanted, sys.stdout.write, args.seconds)
    if args.save:
        count = device_logs.save(kept, Path(args.save))
        sys.stderr.write(f"Saved {count} lines to {args.save}\n")
    return 0


def _network_device(wanted: str) -> tuple[Any, Any, str]:
    """The device a network log is asked for, the tools, and why there is none."""
    from sentinel import devices

    tools = devices.find_tools()
    if not wanted:
        return None, tools, ""
    found = devices.list_devices(tools)
    running = [d for listing in found.values() for d in listing.devices if d.running]
    device = devices.find(running, wanted)
    names = ", ".join(item.name for item in running) or "none"
    problem = "" if device else f"'{wanted}' is not running. Running now: {names}."
    return device, tools, problem


def _say(done: Any) -> None:
    """Print what a change to a device came to, with the steps left to a person."""
    (sys.stdout if done.success else sys.stderr).write(done.message + "\n")
    for number, step in enumerate(done.steps, start=1):
        sys.stdout.write(f"  {number}. {step}\n")


def _network(args: argparse.Namespace) -> int:
    """Read what a device asks of the internet, until Ctrl-C."""
    from pathlib import Path

    from sentinel import network, network_devices

    device, tools, problem = _network_device(args.device or "")
    if problem:
        sys.stderr.write(problem + " 'sentinel devices' lists them all.\n")
        return 2
    port = args.port or load_settings().proxy.port
    proxy = network.Proxy(port=port, open_to_network=args.open)
    if args.untrust:
        if device is None:
            sys.stderr.write("Name the device that is to forget the certificate.\n")
            return 2
        done = network_devices.untrust(
            device, tools, proxy.authority, manual=args.by_hand
        )
        _say(done)
        return 0 if done.success else 1
    problem = proxy.start()
    if problem:
        sys.stderr.write(problem + "\n")
        return 1
    pointed = False
    try:
        if device is not None and args.trust:
            _say(
                network_devices.trust(
                    device, tools, proxy.authority, manual=args.by_hand
                )
            )
        if device is not None and network_devices.can_point(device):
            done = network_devices.point(device, tools, port)
            pointed = done.success
            _say(done)
        else:
            where = f"{network.own_address() if args.open else '127.0.0.1'}:{port}"
            sys.stderr.write(f"The proxy reads at {where}.\n")
            if device is not None:
                for step in network_devices.by_hand(device, where, port):
                    sys.stderr.write(f"  {step}\n")
        wanted = network.Filter(
            host=args.host,
            method=args.method,
            answer="failed" if args.failed else "",
            words=args.grep,
        )
        kept = network.follow(proxy, wanted, sys.stdout.write, args.seconds)
    finally:
        if pointed:
            _say(network_devices.unpoint(device, tools, port))
        proxy.stop()
    if args.save:
        count = network.save(kept, Path(args.save))
        sys.stderr.write(f"Saved {count} exchanges to {args.save}\n")
    return 0


def _add_network(commands: Any) -> None:
    """The ``network`` command: what a device asks of the internet, live."""
    parser = commands.add_parser(
        "network",
        help="Read what an Android or iOS device asks of the internet, and the answers",
    )
    parser.add_argument(
        "device",
        nargs="?",
        help="The device to send through the proxy; without one, only the "
        "proxy is started",
    )
    parser.add_argument(
        "--trust",
        action="store_true",
        help="First make the device trust the proxy's certificate, to read HTTPS",
    )
    parser.add_argument(
        "--untrust",
        action="store_true",
        help="Only take that trust away from the device again",
    )
    parser.add_argument(
        "--by-hand",
        action="store_true",
        help="With --trust or --untrust on Android: on the device's own screen, "
        "also where it could be done from here. Chrome reads only such a one",
    )
    parser.add_argument("--host", default="", help="Only requests to this server")
    parser.add_argument("--method", default="", help="Only this method, such as POST")
    parser.add_argument(
        "--failed", action="store_true", help="Only what went wrong or was not read"
    )
    parser.add_argument("--grep", default="", help="Only exchanges with these words")
    parser.add_argument("--save", metavar="FILE", help="Also write them here, as HAR")
    parser.add_argument(
        "--seconds", type=float, default=0, help="Stop after this long (default: never)"
    )
    parser.add_argument("--port", type=int, default=0, help="The proxy's port")
    parser.add_argument(
        "--open",
        action="store_true",
        help="Let other devices on the network use the proxy, as an iPhone must",
    )
    parser.set_defaults(handler=_network)


def _show_file(local: Any, args: argparse.Namespace) -> int:
    """Print what a copied file of an app holds."""
    from sentinel import app_data

    kind = app_data.kind_of(local)
    if kind == app_data.DATABASE and args.query:
        result = app_data.query(local, args.query)
        if result.problem:
            sys.stderr.write(result.problem + "\n")
            return 1
        rows = app_data.to_csv(result) if args.csv else app_data.as_lines(result) + "\n"
        sys.stdout.write(rows)
        if result.more:
            sys.stderr.write(f"Only the first {len(result.rows)} rows were fetched.\n")
    elif kind == app_data.DATABASE:
        tables, problem = app_data.tables(local)
        for table in tables:
            columns = ", ".join(table.columns)
            sys.stdout.write(f"{table.name}  {table.rows} rows  ({columns})\n")
        if problem:
            sys.stderr.write(problem + "\n")
            return 1
    elif kind == app_data.PREFERENCES:
        settings, problem = app_data.preferences(local)
        for one in settings:
            sys.stdout.write(f"{one.name}  {one.kind}  {one.value}\n")
        if problem:
            sys.stderr.write(problem + "\n")
            return 1
    elif kind == app_data.TEXT:
        sys.stdout.write(app_data.preview(local)[0] + "\n")
    else:
        sys.stderr.write("It is not text. Copy it with --save to open it.\n")
    return 0


def _appdata(args: argparse.Namespace) -> int:
    """List what an app keeps on a device, or show one of its files."""
    import shutil
    import tempfile
    from pathlib import Path

    from sentinel import app_data

    device, tools, problem = _one_running(args.device or "")
    if problem:
        sys.stderr.write(problem + "\n")
        return 2
    if not args.app:
        sys.stdout.write("\n".join(app_data.installed(device, tools)) + "\n")
        return 0
    way, problem = app_data.reach(device, tools, args.app)
    found = app_data.listing(way, tools) if way else app_data.Listing(problem=problem)
    if found.problem:
        sys.stderr.write(found.problem + "\n")
        return 1
    if not args.file:
        for entry in found.entries:
            size = app_data.size_text(entry.size)
            sys.stdout.write(
                f"{entry.kind:<12} {size:>9}  {entry.when}  {entry.path}\n"
            )
        return 0
    wanted = [e for e in found.entries if args.file in (e.path, e.name)]
    if len(wanted) != 1:
        sys.stderr.write(
            f"'{args.file}' is {'more than one' if wanted else 'not a'} file of "
            f"{args.app}. Give its whole path, as the list shows it.\n"
        )
        return 2
    with tempfile.TemporaryDirectory() as work:
        local, problem = app_data.fetch(way, tools, wanted[0], Path(work), found)
        if local is None:
            sys.stderr.write(problem + "\n")
            return 1
        if args.save:
            shutil.copyfile(local, args.save)
            sys.stderr.write(f"Copied {wanted[0].path} to {args.save}\n")
            if not args.query:
                return 0
        return _show_file(local, args)


def _add_appdata(commands: Any) -> None:
    """The ``appdata`` command: what an app keeps on a device."""
    parser = commands.add_parser(
        "appdata",
        help="List what an app keeps on a device, show a file, or query a database",
    )
    parser.add_argument(
        "device", nargs="?", help="The device; not needed when one is running"
    )
    parser.add_argument(
        "--app",
        help="The app: its package or bundle id. Without it, the apps are listed",
    )
    parser.add_argument(
        "--file", help="A file of the app to show: its path, or its name if only one"
    )
    parser.add_argument("--query", help="SQL to run on the file, when it is a database")
    parser.add_argument("--csv", action="store_true", help="Print the rows as CSV")
    parser.add_argument("--save", metavar="FILE", help="Copy the file to this computer")
    parser.set_defaults(handler=_appdata)


def _add_logs(commands: Any) -> None:
    """The ``logs`` command: the log of a device, live and filtered."""
    parser = commands.add_parser(
        "logs", help="Follow the log of an Android or iOS device that is running"
    )
    parser.add_argument(
        "device", nargs="?", help="The device; not needed when one is running"
    )
    parser.add_argument(
        "--app", help="Only this app: its package, bundle id or process name"
    )
    parser.add_argument(
        "--level",
        default="verbose",
        help="This serious or more: verbose, debug, info, warning, error or fatal",
    )
    parser.add_argument("--grep", default="", help="Only lines with these words")
    parser.add_argument("--save", metavar="FILE", help="Also write the lines here")
    parser.add_argument(
        "--seconds", type=float, default=0, help="Stop after this long (default: never)"
    )
    parser.set_defaults(handler=_logs)


def _health(args: argparse.Namespace) -> int:
    """Say what each platform needs on this computer, and what is missing."""
    import json

    from sentinel import health

    found = health.check(load_settings(), only=args.platform)
    if args.json:
        sys.stdout.write(json.dumps(health.as_dicts(found), indent=2) + "\n")
    else:
        if sys.platform != "darwin":
            sys.stdout.write(health.OTHER_SYSTEM + "\n\n")
        sys.stdout.write(health.format_sections(found) + "\n")
    return 0 if health.healthy(found, bool(args.platform)) else 1


def _add_health(commands: Any) -> None:
    """The ``health`` command: the platform health check of the System page."""
    from sentinel.health import SECTIONS

    parser = commands.add_parser(
        "health",
        help="Check that everything is installed that each platform needs",
    )
    parser.add_argument(
        "platform",
        nargs="*",
        choices=SECTIONS,
        help="Only these. A platform named here must be ready; without a name, "
        "one that was never set up on this computer is no fault",
    )
    parser.add_argument("--json", action="store_true", help="Print it as JSON")
    parser.set_defaults(handler=_health)


def _ci(args: argparse.Namespace) -> int:
    from sentinel.ci import action_ref, write_workflows

    settings = load_settings()
    done = write_workflows(settings.root, args.platform or None, args.force)
    say = sys.stdout.write
    for path in done.written:
        say(f"Written: {path.relative_to(settings.root)}\n")
    for path in done.kept:
        say(
            f"Already there, left as it is: {path.relative_to(settings.root)} "
            "(--force writes over it)\n"
        )
    say(
        f"They run the cards with the action {action_ref()}. Commit them, and "
        "add the secrets the cards read under the repository's Settings, "
        "Secrets and variables, Actions.\n"
    )
    return 0


def _add_ci(commands: Any) -> None:
    """The ``ci`` command: workflows that run the cards on GitHub Actions."""
    parser = commands.add_parser(
        "ci",
        help="Write GitHub Actions workflows that run the cards: web, api, "
        "android, ios",
    )
    parser.add_argument(
        "platform",
        nargs="*",
        choices=("web", "api", "android", "ios"),
        help="Only these (default: all four)",
    )
    parser.add_argument(
        "--force", action="store_true", help="Write over workflows already there"
    )
    parser.set_defaults(handler=_ci)


def _add_devices(commands: Any) -> None:
    """The ``devices`` command: list, start and stop emulators and simulators."""
    parser = commands.add_parser(
        "devices", help="List, start and stop Android emulators and iOS simulators"
    )
    parser.add_argument(
        "action",
        nargs="?",
        choices=("start", "stop", "connect", "disconnect", "pair"),
        help="start or stop an emulator or a simulator; connect, disconnect or "
        "pair an Android phone over the network",
    )
    parser.add_argument(
        "device",
        nargs="?",
        help="The device: its name, or its id from the list. For a phone on "
        "the network: its address, such as 192.168.1.23:37199",
    )
    parser.add_argument("--code", help="The pairing code the phone shows, for 'pair'")
    parser.add_argument(
        "--no-window", action="store_true", help="Start it without its window"
    )
    parser.add_argument(
        "--no-wait", action="store_true", help="Do not wait until it is running"
    )
    parser.set_defaults(handler=_devices)
    _add_logs(commands)
    _add_network(commands)
    _add_appdata(commands)
    _add_health(commands)


def _add_init(commands: Any) -> None:
    """The ``init`` command and its options."""
    init = commands.add_parser(
        "init", help="Set up a folder: example cards and what git must ignore"
    )
    init.add_argument("folder", nargs="?", default=".", help="Default: this folder")
    init.add_argument(
        "--no-examples", action="store_true", help="Do not add the example cards"
    )
    init.set_defaults(handler=_init)


def _add_record(commands: Any) -> None:
    """The ``record`` command and its options."""
    record = commands.add_parser(
        "record",
        help="Record what you do in a browser and save it as a new card",
    )
    record.add_argument("name", help="Name of the new card")
    record.add_argument("--url", default="", help="Page to open first")
    record.add_argument(
        "--profile", default="", help="Saved profile to record in (default: clean)"
    )
    record.add_argument("--group", default="", help="Board tab to file the card under")
    record.add_argument(
        "--permanent", action="store_true", help="Save into the committed cards folder"
    )
    record.add_argument("--json", action="store_true", help=argparse.SUPPRESS)
    record.set_defaults(handler=_record)


def _add_run(commands: Any) -> None:
    """The ``run`` command and its options."""
    run = commands.add_parser("run", help="Run cards (all of them by default)")
    run.add_argument("cards", nargs="*", help="Card ids or file paths")
    run.add_argument(
        "--compile", action="store_true", help="Let Claude compile new steps"
    )
    run.add_argument(
        "--heal", action="store_true", help="Let Claude repair broken locators"
    )
    window = run.add_mutually_exclusive_group()
    window.add_argument(
        "--headed", action="store_true", help="Show the browser for every card"
    )
    window.add_argument(
        "--headless", action="store_true", help="Hide the browser for every card"
    )
    run.add_argument("--browser", choices=sorted(BROWSERS), help="Browser to use")
    run.add_argument("--device", choices=sorted(DEVICES), help="Device to emulate")
    run.add_argument(
        "--accessibility",
        choices=sorted(STANDARDS),
        metavar="STANDARD",
        help="Also scan every card's pages for accessibility problems, against "
        f"one of: {', '.join(STANDARDS)}",
    )
    run.add_argument(
        "--env",
        metavar="ENVIRONMENT",
        help="The environment under Test data whose variables the cards read, "
        "such as Staging (default: the default environment)",
    )
    run.add_argument(
        "--keep",
        metavar="WHAT",
        help="What every card keeps of this run, whatever the settings and the "
        "cards say: any of video, network, console, log, with commas between "
        "them, or none",
    )
    run.add_argument(
        "--on",
        action="append",
        metavar="TARGET",
        help="Run on this device or browser; give it again for each one. A "
        "device by its name, id or serial ('sentinel devices' lists them), "
        "or android:ID, ios:ID, or a browser such as firefox",
    )
    run.add_argument(
        "--mode",
        choices=("sequential", "parallel", "spread"),
        default="parallel",
        help="With several --on: sequential runs every card on each target, "
        "one target after another; parallel runs every card on each target, "
        "all at once; spread shares the cards out between the targets, so "
        "each runs once (default: parallel)",
    )
    run.add_argument(
        "--balance",
        choices=("time", "steps", "count"),
        default="time",
        help="How spread weighs a card: time (its last runs), steps, or count "
        "(default: time)",
    )
    run.add_argument(
        "--plan",
        action="store_true",
        help="With --on: say which target would run which card, and run nothing",
    )
    run.set_defaults(handler=_run)


def build_parser() -> argparse.ArgumentParser:
    """Define the command-line interface."""
    parser = argparse.ArgumentParser(
        prog="sentinel", description="Agentic browser testing with test cards."
    )
    parser.add_argument(
        "--version", action="version", version=f"sentinel {sentinel_version()}"
    )
    commands = parser.add_subparsers(dest="command", required=True)

    _add_init(commands)
    _add_devices(commands)
    _add_ci(commands)
    ui = commands.add_parser("ui", help="Start the web app")
    ui.add_argument("--host", default="127.0.0.1")
    ui.add_argument("--port", type=int, default=8080)
    ui.add_argument(
        "--no-browser", action="store_true", help="Do not open a browser tab"
    )
    ui.add_argument(
        "--no-demo",
        action="store_true",
        help="Do not serve the demo site that the example cards run against",
    )
    ui.set_defaults(handler=_ui)

    _add_run(commands)

    check = commands.add_parser("check", help="Validate card files without running")
    check.add_argument("paths", nargs="*", help="Card files or folders (default: all)")
    check.set_defaults(handler=_check)

    demo = commands.add_parser("demo", help="Serve the bundled demo site")
    demo.add_argument("--host", default=DEMO_HOST)
    demo.add_argument("--port", type=int, default=DEMO_PORT)
    demo.set_defaults(handler=_demo)

    profile = commands.add_parser("profile", help="Manage saved browser profiles")
    profile_commands = profile.add_subparsers(dest="profile_command", required=True)
    profile_commands.add_parser("list", help="List saved profiles")
    opener = profile_commands.add_parser(
        "open", help="Open a profile in a visible browser to sign in by hand"
    )
    opener.add_argument("name")
    opener.add_argument("--url", default="", help="Page to open first")
    profile.set_defaults(handler=_profile)

    _add_record(commands)

    compare = commands.add_parser(
        "compare",
        help="Compare the files two cards exported; the first is the one to trust",
    )
    compare.add_argument("source", help="Card id or folder holding the trusted exports")
    compare.add_argument("target", help="Card id or folder to bring in line")
    compare.add_argument(
        "--ignore", nargs="*", metavar="FIELD", help="Field names to leave out"
    )
    compare.set_defaults(handler=_compare)

    locators = commands.add_parser(
        "locators", help="Show or decide on locator repairs waiting for approval"
    )
    locator_commands = locators.add_subparsers(dest="locators_command")
    locator_commands.add_parser("list", help="List the changes that are waiting")
    for verb, text in (
        ("approve", "Put a repair into its card"),
        ("reject", "Turn a repair down; the card keeps its locators"),
    ):
        decide = locator_commands.add_parser(verb, help=text)
        decide.add_argument("which", help="The change's number, or 'all'")
    locators.set_defaults(handler=_locators)
    return parser


def main(argv: list[str] | None = None) -> int:
    """Entry point of the ``sentinel`` command."""
    args = build_parser().parse_args(argv)
    return int(args.handler(args))


if __name__ == "__main__":
    sys.exit(main())
