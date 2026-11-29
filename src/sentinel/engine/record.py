"""Recording a flow: a visible browser in which Playwright's recorder is on."""

from pathlib import Path

from playwright.sync_api import BrowserContext
from playwright.sync_api import Error as PlaywrightError

from sentinel.config import Settings
from sentinel.engine.session import open_session, watch_until_closed
from sentinel.models import SessionConfig

_UNSUPPORTED = (
    "The installed Playwright cannot record from here. Update it with "
    "'uv sync', or record with 'uv run playwright codegen' instead."
)


def start_recorder(context: BrowserContext, out: Path) -> str | None:
    """Switch Playwright's recorder on for a browser context.

    Every action done in the browser from now on is written to ``out``, one
    JSON object per line. Returns an error message, or None when it is on.

    Playwright's Python package has no public call for this: its own
    ``playwright codegen`` command starts the recorder the same way, but only
    in a browser it opens itself. Going through the same internal call keeps
    the recording in Sentinel's session, with its saved profile and device.
    """
    params = {
        "language": "jsonl",
        "mode": "recording",
        "outputFile": str(out),
        "handleSIGINT": False,
    }
    try:
        # pylint: disable=protected-access
        context._sync(context._impl_obj._show_recorder(params))
    except AttributeError:
        return _UNSUPPORTED
    except PlaywrightError as error:
        return f"The recorder did not start: {str(error).splitlines()[0]}"
    return None


def record_flow(
    settings: Settings, session: SessionConfig, url: str, out: Path
) -> str | None:
    """Open a visible browser, record what is done in it until it is closed.

    The browser is the one a card with ``session`` would run in, so a saved
    profile is signed in the same way. Returns an error message, or None when
    the window was closed normally and ``out`` holds the recording.
    """
    with open_session(settings, session, headless=False) as opened:
        if opened.driver is None:
            return opened.error
        context = opened.driver.page.context
        problem = start_recorder(context, out)
        if problem:
            return problem
        if url:
            opened.driver.goto(url)
        watch_until_closed(context, opened.saved_folder)
    return None
