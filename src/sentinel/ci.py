"""Workflows that run a project's cards on GitHub Actions, one per platform.

``sentinel ci`` writes them into ``.github/workflows`` of the project. Each
uses the action of Sentinel's repository at the version that wrote it, so
the cards run in CI with the Sentinel they were written with.
"""

from dataclasses import dataclass, field
from pathlib import Path

from sentinel.system_info import sentinel_version

TEMPLATES = Path(__file__).parent / "ci_templates"
PLATFORMS = ("web", "api", "android", "ios")
REPOSITORY = "AlirezaSoltaniJazi/shirdal-sentinel"


def action_ref(version: str | None = None) -> str:
    """``AlirezaSoltaniJazi/shirdal-sentinel@v1.30.0``: the action at a version."""
    return f"{REPOSITORY}@v{version or sentinel_version()}"


def workflow(platform: str, version: str | None = None) -> str:
    """The workflow of one platform, ready to be saved."""
    if platform not in PLATFORMS:
        raise ValueError(f"no workflow for {platform}: one of {', '.join(PLATFORMS)}")
    text = (TEMPLATES / f"{platform}.yml").read_text(encoding="utf-8")
    return text.replace("{action}", action_ref(version))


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
) -> Written:
    """Write the workflows of these platforms (all four by default) into the
    project at ``root``. A workflow already there is kept unless ``force``."""
    done = Written()
    folder = root / ".github" / "workflows"
    for platform in platforms or PLATFORMS:
        text = workflow(platform, version)
        path = folder / f"sentinel-{platform}.yml"
        if path.exists() and not force:
            done.kept.append(path)
            continue
        folder.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        done.written.append(path)
    return done
