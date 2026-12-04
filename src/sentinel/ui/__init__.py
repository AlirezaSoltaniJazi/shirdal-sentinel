"""The Sentinel web app: theme, shared services and ``run_ui()``."""

import secrets
from pathlib import Path

from sentinel.ui.layout import ASSETS_DIR
from sentinel.ui.services import get_settings

_GLOBAL_CSS = """
:root {
    --s-border: #e3e6ee;
    --s-muted: #667085;
    --s-surface: #ffffff;
    --s-code: #f4f5f9;
}
.body--dark {
    --s-border: #2a2d3e;
    --s-muted: #9aa3b8;
    --s-surface: #181a27;
    --s-code: #11121b;
}
body { font-family: Inter, ui-sans-serif, system-ui, -apple-system, 'Segoe UI', sans-serif; }
.body--light { background: #f6f7fb !important; }
.body--dark { background: #0e0f17 !important; }
.body--dark .q-header { background: #12131d !important; border-bottom: 1px solid var(--s-border); }
.body--light .q-header { background: #ffffff !important; border-bottom: 1px solid var(--s-border); }
.q-header { box-shadow: none !important; }
.q-btn { text-transform: none !important; letter-spacing: 0 !important; }
.q-card {
    border-radius: 12px !important;
    background: var(--s-surface) !important;
    border: 1px solid var(--s-border);
    box-shadow: none !important;
}
.s-muted { color: var(--s-muted); }
/* Lets a long word, such as a web address, break instead of pushing its box wider. */
.s-wrap { overflow-wrap: anywhere; min-width: 0; }
.s-mono { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 12.5px; }
.s-code { background: var(--s-code); border-radius: 8px; padding: 8px 10px; }
.s-nav { color: var(--s-muted); border-radius: 8px; padding: 6px 12px; font-weight: 500; }
.s-nav:hover { background: rgba(79, 70, 229, 0.08); }
.s-nav-active { color: #4f46e5 !important; background: rgba(79, 70, 229, 0.1); }
.body--dark .s-nav-active { color: #a5b4fc !important; }
.s-tile { transition: border-color .15s ease, transform .15s ease; cursor: pointer; }
.s-tile:hover { border-color: #4f46e5; transform: translateY(-1px); }
.s-step { border-left: 4px solid var(--s-accent, var(--s-border)); border-radius: 12px !important; }
.s-pill {
    display: inline-flex; align-items: center; gap: 6px; padding: 2px 10px;
    border-radius: 999px; font-size: 12px; font-weight: 600; line-height: 20px; white-space: nowrap;
}
.s-diff-add { color: #15803d; }
.s-diff-del { color: #b91c1c; }
.body--dark .s-diff-add { color: #4ade80; }
.body--dark .s-diff-del { color: #f87171; }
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
    border: 1px solid var(--s-border); border-left: 3px solid var(--s-accent, var(--s-border));
    border-radius: 10px; padding: 12px 14px; background: var(--s-code);
}
.s-check .s-code { background: var(--s-surface); }
/* One finding of a check: a line to scan that opens to show what it is about. */
.s-finding {
    border: 1px solid var(--s-border); border-left: 3px solid var(--s-accent, var(--s-border));
    border-radius: 8px; background: var(--s-surface);
}
.s-finding .q-item { padding: 6px 10px; min-height: 0; }
.s-finding .q-expansion-item__content { padding: 0 12px 0 44px; }
/* The chips of a run's page, one per time the card ran. They stay in view while
   the steps scroll, so another run is always one click away. */
.s-run-chips {
    position: sticky; top: 58px; z-index: 5; padding: 10px 0;
    background: #f6f7fb; border-bottom: 1px solid var(--s-border);
}
.body--dark .s-run-chips { background: #0e0f17; }
.s-run-chip .q-icon { font-size: 16px; }
/* One thing a search found. */
.s-hit { padding: 8px 10px; border-radius: 8px; color: inherit; }
.s-hit:hover, .s-hit:focus-visible { background: rgba(79, 70, 229, 0.08); }
/* One language of a card that is checked in several. */
.s-language {
    border: 1px solid var(--s-border); border-radius: 8px; padding: 6px 10px;
    background: var(--s-surface);
}
/* A filter chip that is switched on is filled, so it stands out from the others. */
.s-chip.q-chip--selected { background: rgba(79, 70, 229, 0.16) !important; font-weight: 600; }
/* The guide: its list of sections stays in view while the text scrolls. */
.s-guide-list { position: sticky; top: 76px; width: 190px; }
.s-guide-list a:hover { color: #4f46e5; }
.s-guide table { border-collapse: collapse; width: 100%; margin: 8px 0; font-size: 13.5px; }
.s-guide th, .s-guide td {
    border: 1px solid var(--s-border); padding: 6px 10px; text-align: left; vertical-align: top;
}
.s-guide th { background: var(--s-code); font-weight: 600; }
.s-guide code { background: var(--s-code); border-radius: 4px; padding: 1px 5px; font-size: 12.5px; }
.s-guide h3 { font-size: 15px; font-weight: 600; margin: 14px 0 4px; line-height: 1.4; }
.s-guide p, .s-guide li { font-size: 14px; line-height: 1.6; }
.s-guide ul, .s-guide ol { padding-left: 22px; margin: 6px 0; }
.s-guide ul { list-style: disc; }
.s-guide ol { list-style: decimal; }
.s-guide a[id] { scroll-margin-top: 80px; }
@keyframes sFade { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: none; } }
.s-fade { animation: sFade .25s ease-out; }
"""


def _storage_secret(data_dir: Path) -> str:
    """A per-project secret for browser storage, created on first use."""
    path = data_dir / "ui-secret"
    if not path.is_file():
        data_dir.mkdir(parents=True, exist_ok=True)
        path.write_text(secrets.token_hex(32), encoding="utf-8")
    return path.read_text(encoding="utf-8").strip()


def run_ui(host: str = "127.0.0.1", port: int = 8080, show: bool = True) -> None:
    """Start the web app and block until it is stopped."""
    from nicegui import app, ui

    # Importing a page module registers its routes.
    from sentinel.ui.pages import (  # noqa: F401
        app_data,
        board,
        card_editor,
        dashboard,
        device_log,
        devices,
        guide,
        inspector,
        locators,
        network as network_page,
        profiles,
        runs,
        settings as settings_page,
        system,
        testdata,
    )

    del app_data, board, card_editor, dashboard, device_log, devices, guide, locators
    app.on_shutdown(inspector.close_all)
    del profiles, runs
    del settings_page
    del system, testdata
    settings = get_settings()
    settings.runs_dir.mkdir(parents=True, exist_ok=True)
    app.add_static_files("/artifacts", settings.runs_dir)
    app.add_static_files("/assets", ASSETS_DIR)
    # A device that still points at a proxy that is gone has no internet.
    app.on_shutdown(network_page.Shared.release)
    ui.add_css(_GLOBAL_CSS, shared=True)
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
