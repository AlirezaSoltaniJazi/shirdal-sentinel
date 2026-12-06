"""Pictures drawn on in the editor: the name an edit is kept under, the shapes
kept beside it, saving it again, and the addresses the editor uses."""

import asyncio
import json
from collections.abc import Coroutine
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import pytest
from starlette.requests import Request

from sentinel.capture_edits import edited_name, read_edit, save_edit
from sentinel.captures import (
    delete_capture,
    edits_path,
    find_capture,
    list_captures,
    run_ffmpeg,
)
from sentinel.config import ScreenCaptureSettings, load_settings
from sentinel.ui import capture_routes

ORIGINAL = "image-2026-12-06_15-30-45-Pixel-9-Android-16.png"
SHAPES = {"version": "7.4.0", "objects": [{"type": "Rect", "sentinelKind": "box"}]}
PNG = ScreenCaptureSettings()
JPEG = ScreenCaptureSettings(image_format="jpeg", image_quality=80)


def _picture(folder: Path, size: str = "64x48") -> bytes:
    path = folder / f"made-{size}.png"
    code, said = run_ffmpeg(
        ["-f", "lavfi", "-i", f"testsrc=size={size}", "-frames:v", "1", str(path)]
    )
    assert code == 0, said
    data = path.read_bytes()
    path.unlink()
    return data


def _answer(work: Coroutine[Any, Any, Any]) -> Any:
    """Run a coroutine away from the event loop the browser tests hold."""
    with ThreadPoolExecutor(1) as pool:
        return pool.submit(asyncio.run, work).result()


@pytest.fixture(name="folder")
def _folder(tmp_path: Path) -> Path:
    folder = tmp_path / "captures"
    folder.mkdir()
    (folder / ORIGINAL).write_bytes(_picture(tmp_path))
    return folder


class TestNames:
    def test_an_edit_is_named_after_its_picture(self) -> None:
        assert edited_name(ORIGINAL, "png") == ORIGINAL.replace(".png", "-edited.png")
        assert edited_name("image-a.png", "jpg") == "image-a-edited.jpg"

    def test_an_edit_of_an_edit_is_not_named_edited_twice(self) -> None:
        assert edited_name("image-a-edited.png", "png") == "image-a-edited.png"


class TestSaving:
    def test_the_first_save_keeps_a_new_picture_and_the_shapes(
        self, folder: Path, tmp_path: Path
    ) -> None:
        before = (folder / ORIGINAL).read_bytes()
        drawn = _picture(tmp_path, "64x47")
        saved = save_edit(PNG, folder, ORIGINAL, drawn, SHAPES)
        assert saved.error == "" and saved.path is not None
        assert saved.path.name == ORIGINAL.replace(".png", "-edited.png")
        assert saved.path.read_bytes() == drawn
        assert (folder / ORIGINAL).read_bytes() == before
        kept = read_edit(folder, saved.path.name)
        assert kept is not None
        assert kept.source == ORIGINAL and kept.shapes == SHAPES
        assert [capture.name for capture in list_captures(folder)].count(
            saved.path.name
        ) == 1

    def test_saving_an_edit_again_replaces_it_and_keeps_the_original(
        self, folder: Path, tmp_path: Path
    ) -> None:
        first = save_edit(PNG, folder, ORIGINAL, _picture(tmp_path), SHAPES).path
        assert first is not None
        more = {"version": "7.4.0", "objects": [*SHAPES["objects"], {"type": "Path"}]}
        drawn = _picture(tmp_path, "64x46")
        again = save_edit(PNG, folder, first.name, drawn, more)
        assert again.path == first and first.read_bytes() == drawn
        kept = read_edit(folder, first.name)
        assert kept is not None and kept.source == ORIGINAL and kept.shapes == more
        assert len(list_captures(folder)) == 2

    def test_the_original_edited_again_gives_a_second_edit(
        self, folder: Path, tmp_path: Path
    ) -> None:
        save_edit(PNG, folder, ORIGINAL, _picture(tmp_path), SHAPES)
        second = save_edit(PNG, folder, ORIGINAL, _picture(tmp_path), SHAPES).path
        assert second is not None and second.name.endswith("-edited-2.png")

    def test_an_edit_is_saved_in_the_format_settings_name(
        self, folder: Path, tmp_path: Path
    ) -> None:
        saved = save_edit(JPEG, folder, ORIGINAL, _picture(tmp_path), SHAPES).path
        assert saved is not None and saved.suffix == ".jpg"
        assert saved.read_bytes()[:3] == b"\xff\xd8\xff"

    def test_a_new_format_replaces_the_earlier_edit(
        self, folder: Path, tmp_path: Path
    ) -> None:
        first = save_edit(PNG, folder, ORIGINAL, _picture(tmp_path), SHAPES).path
        assert first is not None
        again = save_edit(JPEG, folder, first.name, _picture(tmp_path), SHAPES).path
        assert again is not None and again.suffix == ".jpg"
        assert not first.exists() and not edits_path(folder, first.name).exists()
        kept = read_edit(folder, again.name)
        assert kept is not None and kept.source == ORIGINAL

    def test_a_failed_save_leaves_the_earlier_edit_whole(
        self, folder: Path, tmp_path: Path
    ) -> None:
        first = save_edit(PNG, folder, ORIGINAL, _picture(tmp_path), SHAPES).path
        assert first is not None
        before = first.read_bytes()

        def broken(_arguments: list[str], _timeout: float) -> tuple[int, str]:
            return 1, "Encoder not found"

        failed = save_edit(JPEG, folder, first.name, b"png", SHAPES, run=broken)
        assert failed.path is None and failed.error == "Encoder not found"
        assert first.read_bytes() == before

    def test_only_a_picture_in_the_library_is_edited(
        self, folder: Path, tmp_path: Path
    ) -> None:
        (folder / "video-a.mp4").write_bytes(b"not really")
        for name in ("video-a.mp4", "missing.png", "../captures.png"):
            saved = save_edit(PNG, folder, name, _picture(tmp_path), SHAPES)
            assert saved.path is None and saved.error
        assert save_edit(PNG, folder, ORIGINAL, b"", SHAPES).error


class TestKeptShapes:
    def test_the_shapes_go_when_their_picture_is_deleted(
        self, folder: Path, tmp_path: Path
    ) -> None:
        edit = save_edit(PNG, folder, ORIGINAL, _picture(tmp_path), SHAPES).path
        assert edit is not None
        assert delete_capture(folder, edit.name)
        assert not edits_path(folder, edit.name).exists()
        assert find_capture(folder, ORIGINAL) is not None

    def test_an_edit_whose_original_is_gone_opens_as_a_picture_of_its_own(
        self, folder: Path, tmp_path: Path
    ) -> None:
        edit = save_edit(PNG, folder, ORIGINAL, _picture(tmp_path), SHAPES).path
        assert edit is not None
        delete_capture(folder, ORIGINAL)
        assert read_edit(folder, edit.name) is None
        again = save_edit(PNG, folder, edit.name, _picture(tmp_path), SHAPES).path
        assert again is not None and again.name.endswith("-edited-2.png")

    def test_shapes_that_cannot_be_read_are_left_out(self, folder: Path) -> None:
        path = edits_path(folder, "image-x-edited.png")
        path.parent.mkdir(parents=True)
        for text in ("not json", "[]", '{"source": 1, "shapes": {}}'):
            path.write_text(text, encoding="utf-8")
            assert read_edit(folder, "image-x-edited.png") is None


def _form(picture: bytes, shapes: bytes) -> Request:
    boundary = "sentinel-test-boundary"
    body = b""
    for field, file_name, kind, data in (
        ("picture", "picture.png", "image/png", picture),
        ("shapes", "shapes.json", "application/json", shapes),
    ):
        body += (
            (
                f"--{boundary}\r\nContent-Disposition: form-data; "
                f'name="{field}"; filename="{file_name}"\r\n'
                f"Content-Type: {kind}\r\n\r\n"
            ).encode()
            + data
            + b"\r\n"
        )
    body += f"--{boundary}--\r\n".encode()
    sent = [body]

    async def receive() -> dict[str, Any]:
        part = sent.pop(0) if sent else b""
        return {"type": "http.request", "body": part, "more_body": False}

    scope = {
        "type": "http",
        "method": "POST",
        "path": "/captures/edits/x",
        "headers": [
            (b"content-type", f"multipart/form-data; boundary={boundary}".encode()),
            (b"content-length", str(len(body)).encode()),
        ],
        "query_string": b"",
    }
    return Request(scope, receive)


class TestAddresses:
    @pytest.fixture(autouse=True)
    def _settings(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        settings = load_settings(tmp_path)
        monkeypatch.setattr(capture_routes, "get_settings", lambda: settings)
        self.folder = settings.captures_dir
        self.folder.mkdir(parents=True)
        (self.folder / ORIGINAL).write_bytes(_picture(tmp_path))
        self.tmp = tmp_path

    def _opened(self, name: str) -> Any:
        return _answer(capture_routes.capture_edits(name))

    def test_the_editor_opens_an_original_without_shapes(self) -> None:
        said = json.loads(self._opened(ORIGINAL).body)
        assert said["source"] == ORIGINAL and said["shapes"] is None
        assert isinstance(said["version"], int)
        for name in ("missing.png", "../pyproject.toml"):
            assert self._opened(name).status_code == 404

    def test_the_editor_saves_and_opens_an_edit_with_its_shapes(self) -> None:
        sent = _form(_picture(self.tmp), json.dumps(SHAPES).encode())
        answer = _answer(capture_routes.capture_edit_save(sent, ORIGINAL))
        said = json.loads(answer.body)
        assert said["error"] == "" and said["name"].endswith("-edited.png")
        opened = json.loads(self._opened(said["name"]).body)
        assert opened["source"] == ORIGINAL and opened["shapes"] == SHAPES

    def test_shapes_that_are_not_json_are_refused(self) -> None:
        sent = _form(_picture(self.tmp), b"not json")
        answer = _answer(capture_routes.capture_edit_save(sent, ORIGINAL))
        assert answer.status_code == 400
        assert len(list_captures(self.folder)) == 1
