"""Captures edited after they were taken: pictures drawn on in the editor and
videos cut. The name an edit is kept under, what is kept beside it, saving it
again, and the addresses the editor uses."""

import asyncio
import json
from collections.abc import Coroutine
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import pytest
from starlette.requests import Request

from sentinel.capture_edits import (
    Cuts,
    edited_name,
    kept_parts,
    read_edit,
    save_cut,
    save_edit,
)
from sentinel.captures import (
    delete_capture,
    edits_path,
    find_capture,
    list_captures,
    run_ffmpeg,
    video_facts,
)
from sentinel.config import ScreenCaptureSettings, load_settings
from sentinel.ui import capture_routes
from sentinel.ui.components.video_cutter import clock, span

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


VIDEO = "video-2026-12-06_15-31-02-iPhone-17-iOS-26.5.mp4"


def _recording(path: Path, seconds: int = 3, sound: bool = True) -> Path:
    """A real video, with a tone for its sound."""
    made = ["-f", "lavfi", "-i", "testsrc=size=160x120:rate=10"]
    if sound:
        made += ["-f", "lavfi", "-i", "sine=frequency=440"]
    code, said = run_ffmpeg([*made, "-t", str(seconds), "-shortest", str(path)])
    assert code == 0, said
    return path


class TestKeptParts:
    def test_the_ends_are_trimmed_and_a_part_is_cut_out(self) -> None:
        cuts = Cuts(start=0.5, end=2.5, removed=((1.0, 1.5),))
        assert kept_parts(cuts, 3.0) == [(0.5, 1.0), (1.5, 2.5)]

    def test_parts_cut_out_may_overlap_or_reach_past_the_ends(self) -> None:
        cuts = Cuts(removed=((1.0, 2.0), (1.5, 2.5), (-1.0, 0.5), (2.8, 9.0)))
        assert kept_parts(cuts, 3.0) == [(0.5, 1.0), (2.5, 2.8)]

    def test_a_part_too_short_to_see_is_not_kept(self) -> None:
        cuts = Cuts(removed=((0.05, 2.0),))
        assert kept_parts(cuts, 3.0) == [(2.0, 3.0)]

    def test_an_end_past_the_video_is_its_end(self) -> None:
        assert kept_parts(Cuts(start=1.0), 3.0) == [(1.0, 3.0)]
        assert not kept_parts(Cuts(start=2.0, end=1.0), 3.0)

    def test_the_cuts_are_kept_and_read_back(self) -> None:
        cuts = Cuts(start=0.5, removed=((1.0, 1.5),), sound=False)
        kept = json.loads(json.dumps(cuts.as_json()))
        assert kept["end"] is None
        assert Cuts.from_json(kept) == cuts

    def test_cuts_that_cannot_be_read_are_left_out(self) -> None:
        read = Cuts.from_json(
            {"start": "soon", "end": True, "removed": [[1, 2], "x", [3]]}
        )
        assert read == Cuts(removed=((1.0, 2.0),))

    def test_a_time_is_shown_to_the_tenth_of_a_second(self) -> None:
        assert clock(62.34) == "1:02.3"
        assert clock(3725.0) == "1:02:05.0"
        assert span((2.0, 4.5)) == "0:02.0 – 0:04.5"


class TestVideoFacts:
    def test_the_length_and_the_sound_are_read(self, tmp_path: Path) -> None:
        facts = video_facts(_recording(tmp_path / "a.mp4"))
        assert facts is not None and facts.sound
        assert abs(facts.seconds - 3.0) < 0.1
        quiet = video_facts(_recording(tmp_path / "b.mp4", sound=False))
        assert quiet is not None and not quiet.sound

    def test_a_recording_that_does_not_say_its_length_is_read_through(
        self, tmp_path: Path
    ) -> None:
        live = tmp_path / "live.webm"
        made = ["-f", "lavfi", "-i", "testsrc=size=160x120:rate=10", "-t", "2"]
        code, said = run_ffmpeg([*made, "-live", "1", str(live)])
        assert code == 0, said
        facts = video_facts(live)
        assert facts is not None and abs(facts.seconds - 2.0) < 0.2

    def test_a_file_that_is_no_video_has_no_facts(self, tmp_path: Path) -> None:
        (tmp_path / "x.mp4").write_bytes(b"not a video")
        assert video_facts(tmp_path / "x.mp4") is None


@pytest.fixture(name="videos")
def _videos(tmp_path: Path) -> Path:
    folder = tmp_path / "captures"
    folder.mkdir()
    _recording(folder / VIDEO)
    return folder


class TestCutting:
    CUTS = Cuts(start=0.5, end=2.5, removed=((1.0, 1.5),))

    def _facts(self, path: Path | None) -> Any:
        assert path is not None
        facts = video_facts(path)
        assert facts is not None
        return facts

    def test_a_cut_keeps_a_new_video_and_the_cuts(self, videos: Path) -> None:
        before = (videos / VIDEO).read_bytes()
        saved = save_cut(ScreenCaptureSettings(), videos, VIDEO, self.CUTS)
        assert saved.error == "" and saved.path is not None
        assert saved.path.name == VIDEO.replace(".mp4", "-edited.mp4")
        facts = self._facts(saved.path)
        assert abs(facts.seconds - 1.5) < 0.15 and facts.sound
        assert (videos / VIDEO).read_bytes() == before
        kept = read_edit(videos, saved.path.name)
        assert kept is not None and kept.source == VIDEO
        assert Cuts.from_json(kept.shapes) == self.CUTS

    def test_the_sound_can_be_left_out(self, videos: Path) -> None:
        quiet = Cuts(start=0.5, end=2.5, sound=False)
        saved = save_cut(ScreenCaptureSettings(), videos, VIDEO, quiet)
        assert not self._facts(saved.path).sound

    @pytest.mark.parametrize("video_format", ("webm", "gif"))
    def test_a_cut_is_saved_in_the_format_settings_name(
        self, videos: Path, video_format: str
    ) -> None:
        choices = ScreenCaptureSettings(video_format=video_format)
        saved = save_cut(choices, videos, VIDEO, self.CUTS)
        assert saved.path is not None and saved.path.suffix == f".{video_format}"
        facts = self._facts(saved.path)
        assert abs(facts.seconds - 1.5) < 0.2
        assert facts.sound == (video_format == "webm")

    def test_cutting_an_edit_again_cuts_the_original_again(self, videos: Path) -> None:
        first = save_cut(ScreenCaptureSettings(), videos, VIDEO, self.CUTS).path
        assert first is not None
        again = save_cut(ScreenCaptureSettings(), videos, first.name, Cuts(start=1.0))
        assert again.path == first
        assert abs(self._facts(first).seconds - 2.0) < 0.15
        kept = read_edit(videos, first.name)
        assert kept is not None and kept.source == VIDEO
        assert len(list_captures(videos)) == 2

    def test_nothing_is_saved_when_nothing_would_be_left(self, videos: Path) -> None:
        saved = save_cut(ScreenCaptureSettings(), videos, VIDEO, Cuts(start=3, end=3))
        assert saved.path is None and saved.error
        assert len(list_captures(videos)) == 1

    def test_only_a_video_in_the_library_is_cut(self, videos: Path) -> None:
        (videos / ORIGINAL).write_bytes(b"\x89PNG")
        for name in (ORIGINAL, "missing.mp4"):
            saved = save_cut(ScreenCaptureSettings(), videos, name, self.CUTS)
            assert saved.path is None and saved.error

    def test_a_picture_edit_is_not_read_as_a_video_edit(self, videos: Path) -> None:
        saved = save_cut(ScreenCaptureSettings(), videos, VIDEO, self.CUTS).path
        assert saved is not None
        edits_path(videos, saved.name).write_text(
            json.dumps({"source": VIDEO, "shapes": {"objects": []}}), encoding="utf-8"
        )
        assert read_edit(videos, saved.name) is None
