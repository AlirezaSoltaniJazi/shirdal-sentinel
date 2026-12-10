"""The addresses behind the Captures page: a capture's file, the small picture
of a video, the upload of a capture the browser took of the screen, and the
shapes drawn on a picture in the editor.

They read the folder Settings › Screen captures names each time, so a new
folder counts at once. A name is looked up only among the captures in that
folder: no other file can be reached through them.
"""

import asyncio
import json
import tempfile
from pathlib import Path

from fastapi import Request
from fastapi.responses import FileResponse, JSONResponse, Response
from nicegui import app
from starlette.datastructures import UploadFile

from sentinel.capture_edits import is_picture, read_edit, save_edit
from sentinel.capture_sources import PNG_START
from sentinel.captures import (
    IMAGE,
    VIDEO,
    WORK,
    Saved,
    find_capture,
    make_thumb,
    save_image,
    save_video,
    this_computer,
)
from sentinel.ui.services import get_settings

# The most one recording sent from the browser may hold.
MOST_BYTES = 4 * 1024**3
# The most an edited picture and its shapes may hold together.
MOST_EDIT_BYTES = 512 * 1024**2
_ENDINGS = {"video/mp4": ".mp4", "video/webm": ".webm", "image/png": ".png"}


def _missing() -> Response:
    return Response(status_code=404)


async def capture_file(name: str, download: bool = False) -> Response:
    """A capture, to show in the page or, with ``download``, to save."""
    path = find_capture(get_settings().captures_dir, name)
    if path is None:
        return _missing()
    if download:
        return FileResponse(path, filename=name)
    return FileResponse(path)


async def capture_thumb(name: str) -> Response:
    """The small picture of a video, made the first time it is asked for."""
    thumb = await asyncio.to_thread(make_thumb, get_settings().captures_dir, name)
    return _missing() if thumb is None else FileResponse(thumb)


async def capture_upload(request: Request, kind: str) -> JSONResponse:
    """Keep a picture or a recording of the screen that the browser sends."""
    if kind not in (IMAGE, VIDEO):
        return JSONResponse({"name": "", "error": "Unknown kind of capture."}, 400)
    settings = get_settings()
    folder = settings.captures_dir
    work = folder / WORK
    work.mkdir(parents=True, exist_ok=True)
    ending = _ENDINGS.get(
        request.headers.get("content-type", "").split(";")[0], ".webm"
    )
    received = 0
    path: Path | None = None
    # From before the first byte is taken: an upload that is cut off, as when
    # its tab is closed, leaves no half file behind either.
    try:
        with tempfile.NamedTemporaryFile(
            dir=work, suffix=ending, delete=False
        ) as handle:
            path = Path(handle.name)
            async for chunk in request.stream():
                received += len(chunk)
                if received > MOST_BYTES:
                    break
                handle.write(chunk)
        if received > MOST_BYTES:
            saved = Saved(error="The recording is too large to keep.")
        elif kind == IMAGE:
            picture = path.read_bytes()
            if not picture.startswith(PNG_START):
                # The page sends a PNG. Anything else would be kept under a
                # picture's name, and be none.
                saved = Saved(error="What was sent is not a picture.")
            else:
                saved = await asyncio.to_thread(
                    save_image,
                    settings.screen_captures,
                    folder,
                    picture,
                    this_computer(),
                )
        else:
            saved = await asyncio.to_thread(
                save_video, settings.screen_captures, folder, [path], this_computer()
            )
    finally:
        if path is not None:
            path.unlink(missing_ok=True)
    name = saved.path.name if saved.path else ""
    return JSONResponse({"name": name, "error": saved.error})


async def capture_edits(name: str) -> Response:
    """What the editor opens for a picture: the picture to draw on and, for an
    edit made before, the shapes drawn on it."""
    folder = get_settings().captures_dir
    if not is_picture(folder, name):
        return _missing()
    earlier = read_edit(folder, name)
    source = earlier.source if earlier else name
    version = int((folder / source).stat().st_mtime)
    shapes = earlier.shapes if earlier else None
    return JSONResponse({"source": source, "version": version, "shapes": shapes})


async def capture_edit_save(request: Request, name: str) -> JSONResponse:
    """Keep a picture drawn on in the editor: the picture as PNG and the
    shapes as JSON, sent as the form fields ``picture`` and ``shapes``."""
    if int(request.headers.get("content-length") or 0) > MOST_EDIT_BYTES:
        return JSONResponse({"name": "", "error": "The picture is too large."}, 413)
    async with request.form(max_files=2, max_fields=2) as form:
        picture, shapes = form.get("picture"), form.get("shapes")
        if not isinstance(picture, UploadFile) or not isinstance(shapes, UploadFile):
            return JSONResponse({"name": "", "error": "Nothing was sent."}, 400)
        drawn = await picture.read()
        try:
            drawing = json.loads(await shapes.read())
        except ValueError:
            drawing = None
    if not isinstance(drawing, dict):
        return JSONResponse({"name": "", "error": "The shapes could not be read."}, 400)
    settings = get_settings()
    saved = await asyncio.to_thread(
        save_edit,
        settings.screen_captures,
        settings.captures_dir,
        name,
        drawn,
        drawing,
    )
    kept = saved.path.name if saved.path else ""
    return JSONResponse({"name": kept, "error": saved.error})


def add_capture_routes() -> None:
    """Make the addresses known to the web app."""
    app.add_api_route("/captures/file/{name}", capture_file, methods=["GET"])
    app.add_api_route("/captures/thumb/{name}", capture_thumb, methods=["GET"])
    app.add_api_route("/captures/upload", capture_upload, methods=["POST"])
    app.add_api_route("/captures/edits/{name}", capture_edits, methods=["GET"])
    app.add_api_route("/captures/edits/{name}", capture_edit_save, methods=["POST"])
