"""Workflows that run a project's cards on GitHub Actions, one per platform,
and one for its load tests.

``sentinel ci`` writes them into ``.github/workflows`` of the project. Each
uses the action of Sentinel's repository at the version that wrote it, so
the cards run in CI with the Sentinel they were written with, and runs the
cards folder the project's settings name.
"""

import os
from dataclasses import dataclass, field
from pathlib import Path

from sentinel.config import load_settings
from sentinel.system_info import sentinel_version

TEMPLATES = Path(__file__).parent / "ci_templates"
PLATFORMS = ("web", "api", "android", "ios")
WORKFLOWS = (*PLATFORMS, "load")  # load only when it is asked for by name
REPOSITORY = "AlirezaSoltaniJazi/shirdal-sentinel"


def action_ref(version: str | None = None) -> str:
    """``AlirezaSoltaniJazi/shirdal-sentinel@v1.31.0``: the action at a version."""
    return f"{REPOSITORY}@v{version or sentinel_version()}"


def workflow(platform: str, version: str | None = None, cards: str = "cards") -> str:
    """The workflow of one platform, or of the load tests, ready to be
    saved; ``cards`` is the folder of the cards, from the project's own folder."""
    if platform not in WORKFLOWS:
        names = ", ".join(WORKFLOWS)
        raise ValueError(f"no workflow for {platform}: one of {names}")
    text = (TEMPLATES / f"{platform}.yml").read_text(encoding="utf-8")
    return text.replace("{action}", action_ref(version)).replace("{cards}", cards)


@dataclass
class Written:
    """What ``sentinel ci`` did: the files it wrote and the ones it left."""

    written: list[Path] = field(default_factory=list)
    kept: list[Path] = field(default_factory=list)


def write_workflows(
    root: Path,
    platforms: list[str] | None = None,
    force: bool = False,
    version: str | None = None,
    cards: Path | None = None,
) -> Written:
    """Write the workflows of these platforms (all four by default, and the
    one of the load tests when it is named) into the
    project at ``root``, running the cards of ``cards`` (default: the folder
    the project's settings name). A workflow already there is kept unless
    ``force``."""
    done = Written()
    folder = root / ".github" / "workflows"
    cards = cards or load_settings(root).cards_dir
    where = Path(os.path.relpath(cards, root)).as_posix()
    for platform in platforms or PLATFORMS:
        text = workflow(platform, version, where)
        path = folder / f"sentinel-{platform}.yml"
        if path.exists() and not force:
            done.kept.append(path)
            continue
        folder.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        done.written.append(path)
    return done
