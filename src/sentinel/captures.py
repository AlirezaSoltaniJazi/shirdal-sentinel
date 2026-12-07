"""Screenshots and screen recordings, kept in a library of their own.

A capture shows the whole screen, a web page, an Android device or an iOS
simulator. It is saved in the format Settings › Screen captures names, in the
folder named there, under a name that says what it is, when it was taken and
what it shows:

    image-2026-12-06_15-30-45-Pixel-9-Android-16.png
    video-2026-12-06_15-31-02-macOS-27.2.mp4

FFmpeg converts them: the build the ``imageio-ffmpeg`` package brings, which
writes every format offered here.
"""

import platform
import re
import shutil
import subprocess
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from sentinel.config import ScreenCaptureSettings

IMAGE = "image"
VIDEO = "video"
# The file ending of each format, and what kind of capture it holds.
ENDINGS: dict[str, str] = {
    "png": "png",
    "jpeg": "jpg",
    "webp": "webp",
    "mp4": "mp4",
    "webm": "webm",
    "gif": "gif",
}
KINDS: dict[str, str] = {
    ".png": IMAGE,
    ".jpg": IMAGE,
    ".jpeg": IMAGE,
    ".webp": IMAGE,
    ".mp4": VIDEO,
    ".webm": VIDEO,
    ".gif": VIDEO,
    ".mov": VIDEO,
}
STAMP = "%Y-%m-%d_%H-%M-%S"
THUMBS = ".thumbs"  # small pictures of the videos, made once
WORK = ".work"  # what is still being saved
EDITS = ".edits"  # the shapes drawn on an edited picture, to change them later
_SECONDS_PER_MB = 2.0  # time FFmpeg is given per megabyte, at the least a minute
_PLAIN_NAME = re.compile(r"^[^/\\:]+$")


@dataclass(frozen=True)
class Capture:
    """One screenshot or recording in the library."""

    path: Path
    kind: str  # IMAGE or VIDEO
    size: int  # bytes
    taken: float  # when the file was written, in seconds since 1970

    @property
    def name(self) -> str:
        """The file's name."""
        return self.path.name


# ── names ─────────────────────────────────────────────────────────────────


def slug(text: str) -> str:
    """Words made safe for a file name: ``Pixel 9`` becomes ``Pixel-9``."""
    return re.sub(r"[^A-Za-z0-9.]+", "-", text).strip("-.")


def this_computer() -> str:
    """The system of this computer and its version, such as ``macOS 27.2``."""
    system = platform.system()
    if system == "Darwin":
        return f"macOS {platform.mac_ver()[0]}".strip()
    if system == "Linux":
        try:
            release = platform.freedesktop_os_release()
        except OSError:
            return f"Linux {platform.release()}".strip()
        return f"{release.get('NAME', 'Linux')} {release.get('VERSION_ID', '')}".strip()
    return f"{system} {platform.release()}".strip()


def capture_name(kind: str, taken: datetime, about: str, ending: str) -> str:
    """``image`` or ``video``, the time to the second, then what it shows."""
    parts = [kind, taken.strftime(STAMP)]
    if slug(about):
        parts.append(slug(about))
    return f"{'-'.join(parts)}.{ending}"


def free_path(folder: Path, name: str) -> Path:
    """``name`` in ``folder``, or ``name-2``, ``name-3``… when it is taken."""
    path = folder / name
    number = 2
    while path.exists():
        path = folder / f"{Path(name).stem}-{number}{Path(name).suffix}"
        number += 1
    return path


# ── the library ───────────────────────────────────────────────────────────


def list_captures(folder: Path) -> list[Capture]:
    """Every capture in ``folder``, the newest first."""
    if not folder.is_dir():
        return []
    found = []
    for path in folder.iterdir():
        kind = KINDS.get(path.suffix.lower())
        if kind is None or path.name.startswith(".") or not path.is_file():
            continue
        facts = path.stat()
        found.append(Capture(path, kind, facts.st_size, facts.st_mtime))
    found.sort(key=lambda capture: (-capture.taken, capture.name))
    return found


def find_capture(folder: Path, name: str) -> Path | None:
    """The capture called ``name`` in ``folder``; None for any other file."""
    if not _PLAIN_NAME.match(name) or name.startswith(".") or name in ("..", "."):
        return None
    if Path(name).suffix.lower() not in KINDS:
        return None
    path = folder / name
    return path if path.is_file() else None


def thumb_path(folder: Path, name: str) -> Path:
    """Where the small picture of a video is kept."""
    return folder / THUMBS / f"{name}.jpg"


def edits_path(folder: Path, name: str) -> Path:
    """Where the shapes drawn on an edited picture are kept."""
    return folder / EDITS / f"{name}.json"


def delete_capture(folder: Path, name: str) -> bool:
    """Delete a capture, its small picture and the shapes drawn on it. False
    when there is none."""
    path = find_capture(folder, name)
    if path is None:
        return False
    path.unlink()
    thumb_path(folder, name).unlink(missing_ok=True)
    edits_path(folder, name).unlink(missing_ok=True)
    return True


# ── FFmpeg ────────────────────────────────────────────────────────────────


def ffmpeg() -> str:
    """The FFmpeg program: the one ``imageio-ffmpeg`` brings."""
    # Imported here: finding the program looks at the disk.
    import imageio_ffmpeg  # pylint: disable=import-outside-toplevel

    return str(imageio_ffmpeg.get_ffmpeg_exe())


Runner = Callable[[list[str], float], tuple[int, str]]


def run_ffmpeg(arguments: list[str], timeout_s: float = 600.0) -> tuple[int, str]:
    """Run FFmpeg. Returns its exit code and its last line of error."""
    command = [ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", *arguments]
    try:
        # A fixed program, its arguments as a list, and no shell.
        done = subprocess.run(  # nosec B603
            command, capture_output=True, timeout=timeout_s, check=False
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        return 1, str(error)
    said = done.stderr.decode(errors="replace").strip().splitlines()
    return done.returncode, said[-1] if said else ""


def ffmpeg_time(path: Path) -> float:
    """How long FFmpeg is given to work through the file at ``path``."""
    return max(60.0, path.stat().st_size / 1_000_000 * _SECONDS_PER_MB)


def image_arguments(image_format: str, quality: int) -> list[str]:
    """How FFmpeg writes a picture in ``image_format``."""
    if image_format == "jpeg":
        # FFmpeg's JPEG scale runs from 2 (best) to 31.
        scale = round(2 + (100 - quality) * 29 / 99)
        return ["-c:v", "mjpeg", "-q:v", str(scale), "-pix_fmt", "yuvj444p"]
    if image_format == "webp":
        return ["-c:v", "libwebp", "-quality", str(quality)]
    return ["-c:v", "png"]


def video_filter(video_format: str) -> str:
    """What is done to the picture of a video before it is written in
    ``video_format``: an FFmpeg filter, or nothing."""
    if video_format == "gif":
        return (
            "fps=10,scale='min(1280,iw)':-2:flags=lanczos,"
            "split[a][b];[a]palettegen[p];[b][p]paletteuse"
        )
    if video_format == "webm":
        return ""
    # H.264 wants an even width and height.
    return "scale=trunc(iw/2)*2:trunc(ih/2)*2"


def video_codecs(video_format: str) -> list[str]:
    """How FFmpeg encodes a video in ``video_format``."""
    if video_format == "webm":
        return [
            "-c:v", "libvpx-vp9", "-crf", "34", "-b:v", "0", "-row-mt", "1",
            "-deadline", "good", "-cpu-used", "4", "-c:a", "libopus",
        ]  # fmt: skip
    if video_format == "gif":
        return ["-loop", "0", "-an"]
    return [
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        "-c:a", "aac", "-b:a", "128k",
    ]  # fmt: skip


def video_arguments(video_format: str, stretch: float = 1.0) -> list[str]:
    """How FFmpeg writes a video in ``video_format``, each moment of it
    ``stretch`` times as long as the recording says."""
    picture = video_filter(video_format)
    if stretch != 1.0:
        picture = ",".join(filter(None, [f"setpts=PTS*{stretch:.4f}", picture]))
    return (["-vf", picture] if picture else []) + video_codecs(video_format)


@dataclass(frozen=True)
class VideoFacts:
    """How long a video lasts, and whether it has sound."""

    seconds: float
    sound: bool


_DURATION = re.compile(r"Duration: (\d+):(\d\d):(\d\d(?:\.\d+)?)")
_PLAYED = re.compile(r"time=(\d+):(\d\d):(\d\d(?:\.\d+)?)")


def _said(arguments: list[str]) -> str:
    """Everything FFmpeg says about ``arguments``, for reading facts from."""
    command = [ffmpeg(), "-hide_banner", *arguments]
    try:
        # A fixed program, its arguments as a list, and no shell.
        done = subprocess.run(  # nosec B603
            command, capture_output=True, timeout=300, check=False
        )
    except OSError, subprocess.TimeoutExpired:
        return ""
    return done.stderr.decode(errors="replace")


def _seconds(hours: str, minutes: str, seconds: str) -> float:
    return int(hours) * 3600 + int(minutes) * 60 + float(seconds)


def video_facts(path: Path) -> VideoFacts | None:
    """How long the video at ``path`` lasts and whether it has sound; None when
    FFmpeg cannot read it. A recording a browser wrote may not say how long it
    is: then it is read to the end to find out."""
    said = _said(["-i", str(path)])
    if "Stream #" not in said:
        return None
    sound = re.search(r"Stream #\S+.*: Audio:", said) is not None
    length = _DURATION.search(said)
    if length is None:
        played = _PLAYED.findall(
            _said(["-i", str(path), "-map", "0:v:0", "-c", "copy", "-f", "null", "-"])
        )
        if not played:
            return None
        return VideoFacts(_seconds(*played[-1]), sound)
    return VideoFacts(_seconds(*length.groups()), sound)


@dataclass
class Saved:
    """What saving a capture gave: its file, or why there is none."""

    path: Path | None = None
    error: str = ""


def save_image(
    choices: ScreenCaptureSettings,
    folder: Path,
    picture: bytes,
    about: str,
    run: Runner = run_ffmpeg,
) -> Saved:
    """Keep a picture, given as PNG, in the format the settings name."""
    if not picture:
        return Saved(error="No picture was taken.")
    folder.mkdir(parents=True, exist_ok=True)
    ending = ENDINGS.get(choices.image_format, "png")
    target = free_path(folder, capture_name(IMAGE, datetime.now(), about, ending))
    return write_picture(choices, folder, target, picture, run)


def write_picture(
    choices: ScreenCaptureSettings,
    folder: Path,
    target: Path,
    picture: bytes,
    run: Runner = run_ffmpeg,
) -> Saved:
    """Write a picture, given as PNG, to ``target`` in the format the settings
    name. A file already there is replaced only once the new one is whole."""
    with tempfile.TemporaryDirectory(dir=work_folder(folder)) as work:
        source = Path(work) / "picture.png"
        source.write_bytes(picture)
        written = Path(work) / f"written{target.suffix}"
        if choices.image_format in ("png", ""):
            written = source
        else:
            arguments = image_arguments(choices.image_format, choices.image_quality)
            code, said = run(
                ["-i", str(source), "-frames:v", "1", *arguments, str(written)], 60.0
            )
            if code != 0 or not written.is_file():
                return Saved(error=said or "The picture could not be saved.")
        written.replace(target)
    return Saved(target)


def save_video(  # pylint: disable=too-many-arguments
    choices: ScreenCaptureSettings,
    folder: Path,
    parts: list[Path],
    about: str,
    run: Runner = run_ffmpeg,
    *,
    lasted: float = 0.0,
) -> Saved:
    """Keep a recording, given as one or more files in a row, in the format the
    settings name. The given files are left where they are.

    ``lasted``, when given, is how long the recording really took. A recorder
    whose clock is wrong, as Appium's of an iPhone can be, gives a video that
    plays too fast or too slow: it is played at the speed it was recorded.
    """
    parts = [part for part in parts if part.is_file() and part.stat().st_size]
    if not parts:
        return Saved(error="Nothing was recorded.")
    folder.mkdir(parents=True, exist_ok=True)
    ending = ENDINGS.get(choices.video_format, "mp4")
    target = free_path(folder, capture_name(VIDEO, datetime.now(), about, ending))
    with tempfile.TemporaryDirectory(dir=work_folder(folder)) as work:
        source = parts[0]
        if len(parts) > 1:
            source = Path(work) / f"joined{parts[0].suffix}"
            listing = Path(work) / "parts.txt"
            listing.write_text(
                "".join(f"file '{_quoted(part)}'\n" for part in parts), encoding="utf-8"
            )
            code, said = run(
                [
                    "-f",
                    "concat",
                    "-safe",
                    "0",
                    "-i",
                    str(listing),
                    "-c",
                    "copy",
                    str(source),
                ],
                sum(ffmpeg_time(part) for part in parts),
            )
            if code != 0:
                return Saved(
                    error=said or "The parts of the recording could not be joined."
                )
        stretch = _stretch(source, lasted)
        if stretch == 1.0 and _already(source, choices.video_format):
            shutil.copyfile(source, target)
            return Saved(target)
        arguments = video_arguments(choices.video_format, stretch)
        code, said = run(
            ["-i", str(source), *arguments, str(target)], ffmpeg_time(source)
        )
    if code != 0 or not target.is_file():
        target.unlink(missing_ok=True)
        return Saved(error=said or "The recording could not be saved.")
    return Saved(target)


def _stretch(source: Path, lasted: float) -> float:
    """How many times longer the video must play to last ``lasted`` seconds;
    1 when it nearly does already, or when that is not known."""
    facts = video_facts(source) if lasted > 0 else None
    if facts is None or facts.seconds <= 0:
        return 1.0
    stretch = lasted / facts.seconds
    return 1.0 if abs(stretch - 1.0) < 0.05 else stretch


def _already(source: Path, video_format: str) -> bool:
    """True when a recording is already in the wanted format: an MP4 from a
    device's own recorder, which writes H.264."""
    return video_format == "mp4" and source.suffix.lower() == ".mp4"


def _quoted(path: Path) -> str:
    """A path as FFmpeg's list of files reads it."""
    return str(path.resolve()).replace("'", "'\\''")


def work_folder(folder: Path) -> Path:
    """Where what is still being saved in ``folder`` is kept."""
    work = folder / WORK
    work.mkdir(parents=True, exist_ok=True)
    return work


def make_thumb(folder: Path, name: str, run: Runner = run_ffmpeg) -> Path | None:
    """A small picture of a video's first moment; None when it cannot be made."""
    path = find_capture(folder, name)
    if path is None:
        return None
    thumb = thumb_path(folder, name)
    if thumb.is_file() and thumb.stat().st_mtime >= path.stat().st_mtime:
        return thumb
    thumb.parent.mkdir(parents=True, exist_ok=True)
    code, _ = run(
        [
            "-i",
            str(path),
            "-frames:v",
            "1",
            "-vf",
            "scale='min(480,iw)':-2",
            str(thumb),
        ],
        60.0,
    )
    return thumb if code == 0 and thumb.is_file() else None
