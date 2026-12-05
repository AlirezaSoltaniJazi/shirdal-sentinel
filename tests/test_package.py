"""The package as it is published: what the built files hold, and a new project."""

import shutil
import subprocess
import tarfile
import tomllib
import zipfile
from collections.abc import Iterator
from pathlib import Path

import pytest

from sentinel import system_info
from sentinel.cards import CARD_SUFFIX, load_card
from sentinel.cli import main
from sentinel.project import IGNORED, example_cards, ignore_lines, set_up

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = sorted(path.name for path in (ROOT / "cards").glob(f"*{CARD_SUFFIX}"))


@pytest.fixture(scope="module")
def built(tmp_path_factory: pytest.TempPathFactory) -> Iterator[tuple[Path, Path]]:
    """The wheel and the source archive, built as a release builds them."""
    uv = shutil.which("uv")
    if uv is None:
        pytest.skip("uv is not installed")
    out = tmp_path_factory.mktemp("dist")
    subprocess.run(
        [uv, "build", "--out-dir", str(out)], cwd=ROOT, check=True, capture_output=True
    )
    yield next(out.glob("*.whl")), next(out.glob("*.tar.gz"))


class TestTheWheel:
    def test_it_carries_what_the_code_reads_at_run_time(
        self, built: tuple[Path, Path]
    ) -> None:
        names = set(zipfile.ZipFile(built[0]).namelist())
        for needed in (
            "sentinel/ui/guide.md",
            "sentinel/locales/guide/de.md",
            "sentinel/locales/de.json",
            "sentinel/engine/js/snapshot.js",
            "sentinel/demo_site/index.html",
            "sentinel/demo_site/account.html",
            "sentinel/demo_app/record-shop.apk",
            "sentinel/demo_app/record-shop-ios.zip",
            "sentinel/CHANGELOG.md",
            *(f"sentinel/examples/{name}" for name in EXAMPLES),
        ):
            assert needed in names, needed

    def test_it_carries_nothing_personal_and_no_tooling(
        self, built: tuple[Path, Path]
    ) -> None:
        for archive in (
            zipfile.ZipFile(built[0]).namelist(),
            tarfile.open(built[1]).getnames(),
        ):
            for name in archive:
                parts = Path(name).parts
                assert "local" not in parts and ".sentinel" not in parts, name
                assert ".env" not in parts and ".github" not in parts, name
                assert "tests" not in parts and ".agents" not in parts, name

    def test_every_example_card_is_named_in_the_build(self) -> None:
        # The cards are listed one by one in pyproject.toml, so that personal
        # cards can never be taken along; a new example has to be added there.
        project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        wheel = project["tool"]["hatch"]["build"]["targets"]["wheel"]
        listed = sorted(
            Path(source).name
            for source in wheel["force-include"]
            if source.startswith("cards/")
        )
        assert listed == EXAMPLES

    def test_its_details_are_what_the_package_index_shows(
        self, built: tuple[Path, Path]
    ) -> None:
        wheel = zipfile.ZipFile(built[0])
        name = next(item for item in wheel.namelist() if item.endswith("METADATA"))
        details = wheel.read(name).decode()
        assert "Name: shirdal-sentinel\n" in details
        assert f"Version: {system_info.sentinel_version()}\n" in details
        assert "License-Expression: MIT\n" in details
        assert "Project-URL: Repository, https://github.com/" in details
        assert "Description-Content-Type: text/markdown" in details
        entries = wheel.read(name.replace("METADATA", "entry_points.txt")).decode()
        assert "sentinel = sentinel.cli:main" in entries
        assert "sentinel = sentinel.pytest_plugin" in entries


class TestANewProject:
    def test_the_examples_and_the_ignore_rules_are_added(self, tmp_path: Path) -> None:
        assert [path.name for path in example_cards()] == EXAMPLES
        done = set_up(tmp_path)
        assert done.cards_dir == tmp_path / "cards" and done.copied == EXAMPLES
        assert done.ignored == list(IGNORED) and not done.kept
        for name in EXAMPLES:
            assert load_card(tmp_path / "cards" / name).card is not None
        ignore = (tmp_path / ".gitignore").read_text(encoding="utf-8")
        assert all(f"\n{line}\n" in ignore for line in IGNORED)

    def test_nothing_that_is_there_is_replaced(self, tmp_path: Path) -> None:
        (tmp_path / ".gitignore").write_text("node_modules\n/.env", encoding="utf-8")
        mine = tmp_path / "cards" / EXAMPLES[0]
        mine.parent.mkdir()
        mine.write_text("name: Mine\n", encoding="utf-8")
        done = set_up(tmp_path)
        assert done.kept == [EXAMPLES[0]] and done.copied == EXAMPLES[1:]
        assert mine.read_text(encoding="utf-8") == "name: Mine\n"
        ignore = (tmp_path / ".gitignore").read_text(encoding="utf-8")
        assert ignore.startswith("node_modules\n/.env\n\n# Sentinel")
        assert ".env" not in done.ignored and ignore.count(".env") == 1
        again = set_up(tmp_path)
        assert not again.copied and not again.ignored
        assert (tmp_path / ".gitignore").read_text(encoding="utf-8") == ignore

    def test_the_cards_folder_follows_the_settings(self, tmp_path: Path) -> None:
        (tmp_path / "pyproject.toml").write_text(
            '[tool.sentinel]\ncards_dir = "e2e"\n', encoding="utf-8"
        )
        done = set_up(tmp_path, examples=False)
        assert done.cards_dir == tmp_path / "e2e" and done.cards_dir.is_dir()
        assert not done.copied and not list(done.cards_dir.iterdir())

    def test_lines_that_are_still_needed(self) -> None:
        assert ignore_lines("") == list(IGNORED)
        assert ignore_lines(".sentinel/\n  cards/local/  \n") == [".env", ".nicegui/"]

    def test_the_command(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        assert main(["init", str(tmp_path), "--no-examples"]) == 0
        said = capsys.readouterr().out
        assert f"Cards folder: {tmp_path / 'cards'}" in said
        assert "Added to .gitignore: .sentinel/" in said and "sentinel ui" in said
        assert "Example cards added" not in said


class TestReleaseNotes:
    def test_the_changelog_is_found(self) -> None:
        path = system_info.changelog_path()
        assert path is not None
        newest = system_info.releases(path.read_text(encoding="utf-8"))
        assert newest[0][0] == system_info.UNRELEASED
