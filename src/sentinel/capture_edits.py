"""Captures edited after they were taken: pictures with notes, arrows, icons and
markers drawn on them, and videos with their ends trimmed and parts cut out.

The first save keeps the result as a new capture beside the original, with
``-edited`` added to its name, in the format Settings › Screen captures names:

    image-2026-12-06_15-30-45-Pixel-9-Android-16.png
    image-2026-12-06_15-30-45-Pixel-9-Android-16-edited.png

What was done is kept in ``.edits`` under the edited capture's name, with the
name of the capture it was done to: the shapes drawn on a picture, as the
editor on the Captures page (``assets/capture_editor.js``, built on Fabric.js)
sends them, or the cuts made in a video. Opening the edited capture again
shows the original with them, still to change, and saving replaces it. The
original is never changed.
"""

import json
import tempfile
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from sentinel.captures import (
    ENDINGS,
    IMAGE,
    KINDS,
    VIDEO,
    Runner,
    Saved,
    VideoFacts,
    edits_path,
    ffmpeg_time,
    find_capture,
    free_path,
    run_ffmpeg,
    video_codecs,
    video_facts,
    video_filter,
    work_folder,
    write_picture,
)
from sentinel.config import ScreenCaptureSettings

EDITED = "-edited"
SHORTEST = 0.1  # seconds: a shorter part of a video is not kept
_KEPT_AS = {IMAGE: "shapes", VIDEO: "cuts"}


@dataclass(frozen=True)
class Edit:
    """What was done to a capture, and the capture it was done to."""

    source: str  # the original capture's name
    # For a picture, Fabric.js's JSON of the drawing; for a video, its Cuts.
    shapes: dict[str, Any]


@dataclass(frozen=True)
class Cuts:
    """How a video is cut: where it starts and ends, the parts taken out of
    it, and whether its sound is kept. Times are in seconds."""

    start: float = 0.0
    end: float = float("inf")
    removed: tuple[tuple[float, float], ...] = field(default=())
    sound: bool = True

    def as_json(self) -> dict[str, Any]:
        """The cuts as they are kept in ``.edits``."""
        return {
            "start": self.start,
            "end": None if self.end == float("inf") else self.end,
            "removed": [list(part) for part in self.removed],
            "sound": self.sound,
        }

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> "Cuts":
        """The cuts kept in ``.edits``; what cannot be read is left out."""

        def number(value: Any, default: float) -> float:
            ok = isinstance(value, (int, float)) and not isinstance(value, bool)
            return float(value) if ok else default

        removed = []
        for part in data.get("removed") or []:
            if isinstance(part, list) and len(part) == 2:
                removed.append((number(part[0], 0.0), number(part[1], 0.0)))
        return cls(
            start=number(data.get("start"), 0.0),
            end=number(data.get("end"), float("inf")),
            removed=tuple(removed),
            sound=data.get("sound") is not False,
        )


def kind_of(folder: Path, name: str) -> str | None:
    """IMAGE or VIDEO for a capture in the library; None for anything else."""
    path = find_capture(folder, name)
    return None if path is None else KINDS.get(path.suffix.lower())


def is_picture(folder: Path, name: str) -> bool:
    """True when ``name`` is a picture in the library."""
    return kind_of(folder, name) == IMAGE


def read_edit(folder: Path, name: str) -> Edit | None:
    """What was done to make the edited capture ``name``. None when ``name``
    was not made here, or when the capture it was made from is gone."""
    kind = kind_of(folder, name)
    if kind is None:
        return None
    try:
        data = json.loads(edits_path(folder, name).read_text(encoding="utf-8"))
    except OSError, ValueError:
        return None
    if not isinstance(data, dict):
        return None
    source, done = data.get("source"), data.get(_KEPT_AS[kind])
    if not isinstance(source, str) or not isinstance(done, dict):
        return None
    if source == name or kind_of(folder, source) != kind:
        return None
    return Edit(source, done)


def edited_name(name: str, ending: str) -> str:
    """The name an edit of the capture ``name`` is first saved under."""
    stem = Path(name).stem
    if not stem.endswith(EDITED):
        stem += EDITED
    return f"{stem}.{ending}"


@dataclass(frozen=True)
class _Place:
    """Where an edit of the capture the editor opened is saved."""

    opened: str  # the capture the editor opened
    source: str  # the original it was made from
    target: Path
    earlier: Edit | None


def _place(folder: Path, name: str, ending: str) -> _Place:
    earlier = read_edit(folder, name)
    if earlier is None:
        return _Place(name, name, free_path(folder, edited_name(name, ending)), None)
    target = folder / f"{Path(name).stem}.{ending}"
    if target.name != name and target.exists():
        target = free_path(folder, target.name)
    return _Place(name, earlier.source, target, earlier)


def _save(
    folder: Path,
    place: _Place,
    done: dict[str, Any],
    write: Callable[[Path], Saved],
) -> Saved:
    """Write the edit, then keep what was done beside it."""
    saved = write(place.target)
    if saved.path is None:
        return saved
    kind = KINDS[place.target.suffix.lower()]
    kept = edits_path(folder, place.target.name)
    kept.parent.mkdir(parents=True, exist_ok=True)
    kept.write_text(
        json.dumps({"source": place.source, _KEPT_AS[kind]: done}, ensure_ascii=False),
        encoding="utf-8",
    )
    if place.target.name != place.opened and place.earlier is not None:
        # The format changed since the last save: the old file is replaced.
        (folder / place.opened).unlink(missing_ok=True)
        edits_path(folder, place.opened).unlink(missing_ok=True)
    return saved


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
    place = _place(folder, name, ENDINGS.get(choices.image_format, "png"))
    return _save(
        folder,
        place,
        shapes,
        lambda target: write_picture(choices, folder, target, picture, run),
    )


# ── cutting a video ───────────────────────────────────────────────────────


def _without(
    part: tuple[float, float], start: float, end: float
) -> list[tuple[float, float]]:
    """``part`` of a video with ``start`` to ``end`` taken out of it."""
    first, last = part
    if end <= first or start >= last:
        return [part]
    left = [(first, start)] if start > first else []
    return left + ([(end, last)] if end < last else [])


def kept_parts(cuts: Cuts, seconds: float) -> list[tuple[float, float]]:
    """The parts of a video ``seconds`` long that the cuts keep, in order."""
    start = min(max(cuts.start, 0.0), seconds)
    parts = [(start, min(max(cuts.end, start), seconds))]
    for removed_start, removed_end in sorted(cuts.removed):
        parts = [
            piece
            for part in parts
            for piece in _without(part, removed_start, removed_end)
        ]
    return [(first, last) for first, last in parts if last - first >= SHORTEST]


def cut_arguments(
    parts: list[tuple[float, float]], sound: bool, video_format: str
) -> list[str]:
    """How FFmpeg keeps ``parts`` of a video, one after the other, and writes
    them in ``video_format``."""
    chains, joined = [], ""
    for number, (first, last) in enumerate(parts):
        span = f"start={first:.3f}:end={last:.3f}"
        chains.append(f"[0:v]trim={span},setpts=PTS-STARTPTS[sv{number}]")
        joined += f"[sv{number}]"
        if sound:
            chains.append(f"[0:a]atrim={span},asetpts=PTS-STARTPTS[sa{number}]")
            joined += f"[sa{number}]"
    picture = video_filter(video_format)
    out = ("[sj]" if picture else "[sv]") + ("[sa]" if sound else "")
    chains.append(f"{joined}concat=n={len(parts)}:v=1:a={int(sound)}{out}")
    if picture:
        chains.append(f"[sj]{picture}[sv]")
    maps = ["-map", "[sv]", *(["-map", "[sa]"] if sound else ["-an"])]
    return ["-filter_complex", ";".join(chains), *maps, *video_codecs(video_format)]


def save_cut(
    choices: ScreenCaptureSettings,
    folder: Path,
    name: str,
    cuts: Cuts,
    run: Runner = run_ffmpeg,
    facts: Callable[[Path], VideoFacts | None] = video_facts,
) -> Saved:
    """Keep a video cut. ``name`` is the video the editor opened: an original
    gives a new ``-edited`` capture, and an edit made here before is replaced,
    cut again from the original it was made from."""
    if kind_of(folder, name) != VIDEO:
        return Saved(error="The video is no longer in the folder.")
    place = _place(folder, name, ENDINGS.get(choices.video_format, "mp4"))
    source = folder / place.source
    about = facts(source)
    if about is None:
        return Saved(error="The video could not be read.")
    parts = kept_parts(cuts, about.seconds)
    if not parts:
        return Saved(error="Nothing would be left of the video.")
    sound = cuts.sound and about.sound and choices.video_format != "gif"

    def write(target: Path) -> Saved:
        with tempfile.TemporaryDirectory(dir=work_folder(folder)) as work:
            written = Path(work) / f"cut{target.suffix}"
            arguments = cut_arguments(parts, sound, choices.video_format)
            code, said = run(
                ["-i", str(source), *arguments, str(written)], ffmpeg_time(source)
            )
            if code != 0 or not written.is_file():
                return Saved(error=said or "The video could not be cut.")
            written.replace(target)
        return Saved(target)

    return _save(folder, place, cuts.as_json(), write)
