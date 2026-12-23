"""The Sentinel web app: theme, shared services and ``run_ui()``."""

import secrets
from pathlib import Path

from sentinel.load_charts import CHART_CSS
from sentinel.ui.layout import ASSETS_DIR
from sentinel.ui.services import get_settings

# The colours come from the theme: sentinel.ui.themes writes the variables
# (--s-page, --s-accent and the others) that these styles read.
_GLOBAL_CSS = """
body {
    font-family: Inter, ui-sans-serif, system-ui, -apple-system, 'Segoe UI', sans-serif;
    --s-tint: color-mix(in srgb, var(--s-accent) 9%, transparent);
    --s-tint-strong: color-mix(in srgb, var(--s-accent) 15%, transparent);
}
body.body--light, body.body--dark {
    background: var(--s-page) !important; color: var(--s-text);
}
.q-header {
    background: var(--s-header) !important; color: var(--s-text);
    border-bottom: 1px solid var(--s-border); box-shadow: none !important;
}
.q-drawer {
    background: var(--s-header) !important; color: var(--s-text);
}
.q-drawer--bordered { border-color: var(--s-border) !important; }
/* The accent fills a button in one colour and is read as words in another:
   Quasar's own colour is the one for words. Quasar's rules are marked
   important inside the last layer, and only an earlier layer overrules them. */
@layer overrides {
    .bg-primary { background: var(--s-primary) !important; }
    .bg-primary.text-white { color: var(--s-on-primary) !important; }
    /* Good, bad and a warning as words: sentinel.ui.colour_vision gives the
       colours, which a browser can ask for in a set for colour-blind people. */
    .text-positive { color: var(--s-good) !important; }
    .text-negative { color: var(--s-bad) !important; }
    .text-warning { color: var(--s-warn) !important; }
    /* Quasar's greys are too pale on one side or the other. */
    .text-grey, .text-grey-6, .text-grey-7, .text-grey-8 {
        color: var(--s-muted) !important;
    }
    /* What the keyboard is on shows: Quasar takes the outline away. */
    :focus-visible { outline: 2px solid var(--s-accent) !important; outline-offset: 2px; }
    .q-field__native:focus-visible, .q-field__input:focus-visible {
        outline: none !important;  /* a field shows it with its own frame */
    }
}
/* The first stop of the Tab key, seen only while the keyboard is on it. */
.s-skip {
    position: absolute; inset-inline-start: 8px; top: -60px; z-index: 10000; padding: 8px 14px;
    border-radius: 8px; background: var(--s-surface); color: var(--s-accent);
    border: 2px solid var(--s-accent); font-weight: 600;
}
.s-skip:focus { top: 8px; }
#s-main:focus { outline: none; }
/* The name of a tile is a link that looks like the name. */
.s-name-link { color: inherit; text-decoration: none; display: block; }
.s-name-link:hover { text-decoration: underline; }
/* A cell of a table that opens its row. */
.s-row-open {
    background: none; border: 0; padding: 0; margin: 0; color: inherit; font: inherit;
    cursor: pointer; display: block; max-width: 100%; text-align: start;
}
/* Comments in a block of code are read too. */
.codehilite .c, .codehilite .c1, .codehilite .cm, .codehilite .ch {
    color: var(--s-muted) !important;
}
/* A language written from the right: its words in a fitting letter, and
   code, addresses and numbers still from the left. */
[dir="rtl"] body { font-family: Vazirmatn, 'Noto Naskh Arabic', Tahoma, 'Segoe UI', system-ui, sans-serif; }
[dir="rtl"] .s-mono, [dir="rtl"] .s-code, [dir="rtl"] code, [dir="rtl"] pre {
    direction: ltr; text-align: left; unicode-bidi: isolate;
}
@media (prefers-reduced-motion: reduce) {
    .s-fade { animation: none !important; }
    .s-tile { transition: none !important; }
    .s-tile:hover { transform: none !important; }
}
.s-accent { color: var(--s-accent); }
/* A link in the text. A link with a class of its own keeps that class's colour. */
:where(a.nicegui-link) { color: var(--s-accent); }
.q-btn { text-transform: none !important; letter-spacing: 0 !important; }
.q-card {
    border-radius: 12px !important;
    background: var(--s-surface) !important;
    border: 1px solid var(--s-border);
    box-shadow: none !important;
}
.s-muted { color: var(--s-muted); }
/* A dialog's shade is drawn first, under the dialog, by the order of the page
   rather than on a layer below it: the same to see, and a contrast check then
   measures a dialog's text against the dialog and not against the shade. */
.q-dialog__backdrop { z-index: auto; }
/* A notice's own buttons, such as Close, in the notice's text colour: the
   theme's colour does not read on a red or yellow notice. */
.q-notification__actions { color: inherit !important; }
/* Lets a long word, such as a web address, break instead of pushing its box wider. */
.s-wrap { overflow-wrap: anywhere; min-width: 0; }
.s-mono { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 12.5px; }
.s-code { background: var(--s-code); border-radius: 8px; padding: 8px 10px; }
.s-nav { color: var(--s-muted); border-radius: 8px; padding: 6px 12px; font-weight: 500; }
.s-nav:hover { background: var(--s-tint); }
.s-nav-active { color: var(--s-accent) !important; background: var(--s-tint-strong); }
.s-menu-group {
    color: var(--s-muted); font-size: 12px; font-weight: 600;
    letter-spacing: .04em; text-transform: uppercase; padding: 12px 12px 2px;
}
.s-menu-group:first-child { padding-top: 0; }
.s-tile { transition: border-color .15s ease, transform .15s ease; cursor: pointer; }
.s-tile:hover { border-color: var(--s-accent); transform: translateY(-1px); }
.s-step {
    border-inline-start: 4px solid var(--s-accent, var(--s-border));
    border-radius: 12px !important;
}
.s-pill {
    display: inline-flex; align-items: center; gap: 6px; padding: 2px 10px;
    border-radius: 999px; font-size: 12px; font-weight: 600; line-height: 20px; white-space: nowrap;
}
.s-diff-add { color: var(--s-good); }
.s-diff-del { color: var(--s-bad); }
.s-dot { width: 8px; height: 8px; border-radius: 50%; display: inline-block; }
.s-index {
    width: 26px; height: 26px; border-radius: 50%; display: inline-flex; align-items: center;
    justify-content: center; font-size: 12px; font-weight: 700; flex: none;
    background: var(--s-code); color: var(--s-muted);
}
/* ── Charts. Colours were checked for colour-blind separation in both themes. ── */
:root {
    --viz-passed: #2a78d6;
    --viz-error: #eda100;
    --viz-failed: #d03b3b;
    --viz-track: #cde2fb;
    --viz-grid: #e9ebf1;
    --viz-axis: #c5c9d6;
    --viz-up: #006300;
}
.body--dark {
    --viz-passed: #3987e5;
    --viz-error: #c98500;
    --viz-failed: #d03b3b;
    --viz-track: #0d366b;
    --viz-grid: #262939;
    --viz-axis: #3a3e52;
    --viz-up: #0ca30c;
}
.viz-tile-value { font-size: 28px; font-weight: 600; line-height: 1.15; }
.viz-frame { width: 100%; box-sizing: border-box; padding-left: 34px; }
.viz-plot {
    position: relative; height: 180px; width: 100%;
    border-bottom: 1px solid var(--viz-axis);
}
.viz-grid { position: absolute; left: 0; right: 0; border-top: 1px solid var(--viz-grid); }
.viz-tick {
    position: absolute; left: -34px; width: 28px; text-align: right; font-size: 11px;
    color: var(--s-muted); transform: translateY(50%); font-variant-numeric: tabular-nums;
}
.viz-cols { position: absolute; inset: 0; display: flex; align-items: stretch; }
.viz-col {
    flex: 1 1 0; min-width: 0; display: flex; flex-direction: column-reverse;
    align-items: center; outline: none; border-radius: 4px 4px 0 0;
}
.viz-col:hover, .viz-col:focus-visible { background: rgba(127, 127, 140, 0.14); }
.viz-seg { width: min(24px, 72%); flex: none; box-sizing: border-box; min-height: 3px; }
.viz-seg + .viz-seg { border-bottom: 2px solid var(--s-surface); }
.viz-seg-top { border-radius: 4px 4px 0 0; }
.viz-xaxis { display: flex; width: 100%; padding-top: 6px; }
.viz-xlabel {
    flex: 1 1 0; min-width: 0; display: flex; justify-content: center; font-size: 11px;
    color: var(--s-muted); white-space: nowrap; font-variant-numeric: tabular-nums;
}
.viz-swatch { width: 10px; height: 10px; border-radius: 2px; display: inline-block; }
.viz-key { width: 12px; height: 3px; border-radius: 2px; display: inline-block; }
.viz-meter { height: 8px; border-radius: 4px; background: var(--viz-track); overflow: hidden; }
.viz-meter > div { height: 100%; border-radius: 4px; background: var(--viz-passed); }
.viz-bar {
    height: 10px; border-radius: 0 4px 4px 0; background: var(--viz-passed);
    min-width: 3px; flex: none;
}
.viz-num { font-variant-numeric: tabular-nums; }
.viz-head { font-size: 12px; font-weight: 600; color: var(--s-muted); }
.viz-row { border-top: 1px solid var(--s-border); }
/* A check the run made by itself: a block of its own under the step it came after. */
.s-check {
    border: 1px solid var(--s-border);
    border-inline-start: 3px solid var(--s-accent, var(--s-border));
    border-radius: 10px; padding: 12px 14px; background: var(--s-code);
}
.s-check .s-code { background: var(--s-surface); }
/* One finding of a check: a line to scan that opens to show what it is about. */
.s-finding {
    border: 1px solid var(--s-border);
    border-inline-start: 3px solid var(--s-accent, var(--s-border));
    border-radius: 8px; background: var(--s-surface);
}
.s-finding .q-item { padding: 6px 10px; min-height: 0; }
.s-finding .q-expansion-item__content { padding: 0 12px 0 44px; }
/* At least 24 pixels high, as WCAG 2.2 asks of something to press. */
.s-fix-link { display: inline-flex; align-items: center; min-height: 24px; align-self: flex-start; }
/* The chips of a run's page, one per time the card ran. They stay in view while
   the steps scroll, so another run is always one click away. */
.s-run-chips {
    position: sticky; top: 58px; z-index: 5; padding: 10px 0;
    background: var(--s-page); border-bottom: 1px solid var(--s-border);
}
.s-run-chip .q-icon { font-size: 16px; }
/* One thing a search found. */
.s-hit { padding: 8px 10px; border-radius: 8px; color: inherit; }
.s-hit:hover, .s-hit:focus-visible { background: var(--s-tint); }
/* One language of a card that is checked in several. */
.s-language {
    border: 1px solid var(--s-border); border-radius: 8px; padding: 6px 10px;
    background: var(--s-surface);
}
/* A filter chip that is switched on is filled, so it stands out from the others. */
.s-chip.q-chip--selected { background: var(--s-tint-strong) !important; font-weight: 600; }
/* The guide: its list of sections stays in view while the text scrolls. */
.s-guide-list { position: sticky; top: 76px; width: 190px; }
.s-guide-list a:hover { color: var(--s-accent); }
.s-guide table { border-collapse: collapse; width: 100%; margin: 8px 0; font-size: 13.5px; }
.s-guide th, .s-guide td {
    border: 1px solid var(--s-border); padding: 6px 10px; text-align: start; vertical-align: top;
}
.s-guide th { background: var(--s-code); font-weight: 600; }
.s-guide code { background: var(--s-code); border-radius: 4px; padding: 1px 5px; font-size: 12.5px; }
.s-guide h3 { font-size: 15px; font-weight: 600; margin: 14px 0 4px; line-height: 1.4; }
.s-guide p, .s-guide li { font-size: 14px; line-height: 1.6; }
.s-guide ul, .s-guide ol { padding-inline-start: 22px; margin: 6px 0; }
.s-guide ul { list-style: disc; }
.s-guide ol { list-style: decimal; }
.s-guide a[id] { scroll-margin-top: 80px; }
@keyframes sFade { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: none; } }
.s-fade { animation: sFade .25s ease-out; }
/* A theme to choose: a few of its colours, and its name. */
.s-theme {
    border: 2px solid var(--s-border); border-radius: 12px; padding: 10px 12px;
    background: var(--s-surface); color: var(--s-text); cursor: pointer; text-align: start;
    min-width: 150px;
}
.s-theme:hover, .s-theme:focus-visible { border-color: var(--s-accent); }
.s-theme[aria-pressed="true"] { border-color: var(--s-accent); background: var(--s-tint); }
.s-swatch { width: 18px; height: 18px; border-radius: 50%; border: 1px solid var(--s-border); }
"""


def _storage_secret(data_dir: Path) -> str:
    """A per-project secret for browser storage, created on first use."""
    path = data_dir / "ui-secret"
    if not path.is_file():
        data_dir.mkdir(parents=True, exist_ok=True)
        path.write_text(secrets.token_hex(32), encoding="utf-8")
    return path.read_text(encoding="utf-8").strip()


def run_ui(
    host: str = "127.0.0.1",
    port: int = 8080,
    show: bool = True,
    allowed: tuple[str, ...] = (),
) -> None:
    """Start the web app and block until it is stopped.

    ``allowed`` are names the web app also answers to, beside this
    computer's own: the name a proxy in front of it is reached by, say.
    """
    from nicegui import app, ui

    from sentinel.ui.capture_routes import add_capture_routes
    from sentinel.ui.load_control import Loads
    from sentinel.ui.own_address import OwnAddressOnly, own_names

    # Importing a page module registers its routes.
    from sentinel.ui.pages import (  # noqa: F401
        app_data,
        board,
        capture_editor,
        captures,
        card_editor,
        dashboard,
        device_log,
        devices,
        distribution,
        guide,
        inspector,
        load_report,
        locators,
        network as network_page,
        page_checks,
        performance,
        profiles,
        runs,
        settings as settings_page,
        system,
        testdata,
    )

    app.on_shutdown(app_data.forget_copies)
    del app_data, board, card_editor, dashboard, device_log, devices, guide, locators
    del load_report, performance
    del distribution, page_checks, captures, capture_editor
    add_capture_routes()
    # Before everything else: a request not meant for this computer, or a
    # change asked for by a page from elsewhere, reaches no page and no file.
    app.add_middleware(OwnAddressOnly, names=own_names(host, allowed))
    app.on_shutdown(inspector.close_all)
    app.on_shutdown(Loads.stop)  # nobody would be left to stop it
    del profiles, runs
    del settings_page
    del system, testdata
    settings = get_settings()
    settings.runs_dir.mkdir(parents=True, exist_ok=True)
    app.add_static_files("/artifacts", settings.runs_dir)
    app.add_static_files("/assets", ASSETS_DIR)
    # A device that still points at a proxy that is gone has no internet.
    app.on_shutdown(network_page.Shared.release)
    ui.add_css(_GLOBAL_CSS + CHART_CSS, shared=True)
    ui.run(
        host=host,
        port=port,
        show=show,
        reload=False,
        title="Sentinel",
        favicon=ASSETS_DIR / "logo.png",
        storage_secret=_storage_secret(settings.data_dir),
        show_welcome_message=False,
    )
