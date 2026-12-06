"""The addresses behind the Captures page: a capture's file, the small picture
of a video, and the upload of a capture the browser took of the screen.

They read the folder Settings › Screen captures names each time, so a new
folder counts at once. A name is looked up only among the captures in that
folder: no other file can be reached through them.
"""

import asyncio
import tempfile
from pathlib import Path

from fastapi import Request
from fastapi.responses import FileResponse, JSONResponse, Response
from nicegui import app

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
    with tempfile.NamedTemporaryFile(dir=work, suffix=ending, delete=False) as handle:
        path = Path(handle.name)
        async for chunk in request.stream():
            received += len(chunk)
            if received > MOST_BYTES:
                break
            handle.write(chunk)
    try:
        if received > MOST_BYTES:
            saved = Saved(error="The recording is too large to keep.")
        elif kind == IMAGE:
            saved = await asyncio.to_thread(
                save_image,
                settings.screen_captures,
                folder,
                path.read_bytes(),
                this_computer(),
            )
        else:
            saved = await asyncio.to_thread(
                save_video, settings.screen_captures, folder, [path], this_computer()
            )
    finally:
        path.unlink(missing_ok=True)
    name = saved.path.name if saved.path else ""
    return JSONResponse({"name": name, "error": saved.error})


def add_capture_routes() -> None:
    """Make the addresses known to the web app."""
    app.add_api_route("/captures/file/{name}", capture_file, methods=["GET"])
    app.add_api_route("/captures/thumb/{name}", capture_thumb, methods=["GET"])
    app.add_api_route("/captures/upload", capture_upload, methods=["POST"])
