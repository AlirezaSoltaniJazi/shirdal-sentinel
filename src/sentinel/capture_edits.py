"""Pictures with notes, arrows, icons and markers drawn on them.

The editor on the Captures page (``assets/capture_editor.js``, built on
Fabric.js) sends the finished picture as PNG and the shapes drawn as JSON. The
first save keeps the picture as a new capture beside the original, with
``-edited`` added to its name, in the format Settings › Screen captures names:

    image-2026-12-06_15-30-45-Pixel-9-Android-16.png
    image-2026-12-06_15-30-45-Pixel-9-Android-16-edited.png

The shapes are kept in ``.edits`` under the edited picture's name, with the
name of the picture they were drawn on. Opening the edited picture again shows
the original with the shapes still movable, and saving replaces it. The
original is never changed.
"""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from sentinel.captures import (
    ENDINGS,
    IMAGE,
    KINDS,
    Runner,
    Saved,
    edits_path,
    find_capture,
    free_path,
    run_ffmpeg,
    write_picture,
)
from sentinel.config import ScreenCaptureSettings

EDITED = "-edited"


@dataclass(frozen=True)
class Edit:
    """The shapes drawn on a picture, and the picture they were drawn on."""

    source: str  # the original capture's name
    shapes: dict[str, Any]  # Fabric.js's JSON of the drawing


def is_picture(folder: Path, name: str) -> bool:
    """True when ``name`` is a picture in the library."""
    path = find_capture(folder, name)
    return path is not None and KINDS.get(path.suffix.lower()) == IMAGE


def read_edit(folder: Path, name: str) -> Edit | None:
    """The shapes drawn on the edited picture ``name``. None when ``name`` was
    not made here, or when the picture it was drawn on is gone."""
    try:
        data = json.loads(edits_path(folder, name).read_text(encoding="utf-8"))
    except OSError, ValueError:
        return None
    if not isinstance(data, dict):
        return None
    source, shapes = data.get("source"), data.get("shapes")
    if not isinstance(source, str) or not isinstance(shapes, dict):
        return None
    if source == name or not is_picture(folder, source):
        return None
    return Edit(source, shapes)


def edited_name(name: str, ending: str) -> str:
    """The name an edit of the picture ``name`` is first saved under."""
    stem = Path(name).stem
    if not stem.endswith(EDITED):
        stem += EDITED
    return f"{stem}.{ending}"


def save_edit(
    choices: ScreenCaptureSettings,
    folder: Path,
    name: str,
    picture: bytes,
    shapes: dict[str, Any],
    run: Runner = run_ffmpeg,
) -> Saved:
    """Keep a picture drawn on. ``name`` is the picture the editor opened: an
    original gives a new ``-edited`` capture, and an edit made here before is
    replaced, keeping the original it was drawn on."""
    if not picture:
        return Saved(error="Nothing was drawn.")
    if not is_picture(folder, name):
        return Saved(error="The picture is no longer in the folder.")
    ending = ENDINGS.get(choices.image_format, "png")
    earlier = read_edit(folder, name)
    if earlier is None:
        source = name
        target = free_path(folder, edited_name(name, ending))
    else:
        source = earlier.source
        target = folder / f"{Path(name).stem}.{ending}"
        if target.name != name and target.exists():
            target = free_path(folder, target.name)
    saved = write_picture(choices, folder, target, picture, run)
    if saved.path is None:
        return saved
    kept = edits_path(folder, target.name)
    kept.parent.mkdir(parents=True, exist_ok=True)
    kept.write_text(
        json.dumps({"source": source, "shapes": shapes}, ensure_ascii=False),
        encoding="utf-8",
    )
    if target.name != name and earlier is not None:
        # The format changed since the last save: the old file is replaced.
        (folder / name).unlink(missing_ok=True)
        edits_path(folder, name).unlink(missing_ok=True)
    return saved
