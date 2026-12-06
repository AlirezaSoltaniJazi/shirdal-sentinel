"""The workflows 'sentinel ci' writes, and the action they use."""

import re
from pathlib import Path

import pytest
import yaml

from sentinel import ci
from sentinel.cli import main
from sentinel.system_info import sentinel_version

ROOT = Path(__file__).resolve().parents[1]
ACTION = yaml.safe_load((ROOT / "action.yml").read_text(encoding="utf-8"))
# The first release whose tag has action.yml: an older tag has no action.
FIRST_WITH_THE_ACTION = (1, 31, 0)


def _steps_of_the_action(text: str) -> list[dict]:  # type: ignore[type-arg]
    jobs = yaml.safe_load(text)["jobs"]
    return [
        step
        for job in jobs.values()
        for step in job["steps"]
        if str(step.get("uses", "")).startswith(ci.REPOSITORY)
    ]


@pytest.mark.parametrize("platform", ci.PLATFORMS)
def test_a_workflow_uses_the_action_at_this_version_with_what_it_takes(
    platform: str,
) -> None:
    text = ci.workflow(platform, "1.30.0")
    assert "{action}" not in text
    steps = _steps_of_the_action(text)
    assert [step["uses"] for step in steps] == [
        "AlirezaSoltaniJazi/shirdal-sentinel@v1.30.0"
    ]
    given = steps[0]["with"]
    assert given["platform"] == platform
    assert set(given) <= set(ACTION["inputs"])
    # A workflow says when it runs, and keeps what a failed run left.
    loaded = yaml.safe_load(text)
    assert "workflow_dispatch" in loaded[True]  # YAML reads 'on' as True
    assert ".sentinel/runs" in text


def test_the_android_workflow_runs_the_cards_inside_the_emulator() -> None:
    text = ci.workflow("android", "1.30.0")
    assert _steps_of_the_action(text)[0]["with"]["run"] == "false"
    assert "reactivecircus/android-emulator-runner@v2" in text
    assert "pytest cards -m android --sentinel-headless" in text


def test_the_ios_workflow_runs_on_a_mac_of_a_named_version() -> None:
    jobs = yaml.safe_load(ci.workflow("ios", "1.30.0"))["jobs"]
    assert jobs["ios"]["runs-on"].startswith("macos-")
    assert jobs["ios"]["runs-on"] != "macos-latest"


def test_the_action_offers_each_platform_and_runs_through_pytest() -> None:
    assert ACTION["runs"]["using"] == "composite"
    assert {"platform", "cards", "browser", "markers", "run", "sentinel"} <= set(
        ACTION["inputs"]
    )
    run = next(s for s in ACTION["runs"]["steps"] if s.get("name") == "Run the cards")
    assert "pytest $CARDS" in run["run"] and "--sentinel-headless" in run["run"]
    # Inputs reach the scripts through the environment, never pasted into
    # them, so a value cannot become a command.
    for step in ACTION["runs"]["steps"]:
        assert "${{ inputs." not in step.get("run", "")


def test_the_action_wakes_the_simulator_service_before_it_looks() -> None:
    """On a fresh runner the first simctl call can outlast Sentinel's listing,
    which then finds no simulator: the action makes that call first."""
    boot = next(
        s for s in ACTION["runs"]["steps"] if s.get("name") == "Boot the simulator"
    )["run"]
    assert boot.index("xcrun simctl list") < boot.index("from sentinel import devices")
    assert "::error::No iPhone simulator" in boot


def test_workflows_are_written_once_unless_forced(tmp_path: Path) -> None:
    done = ci.write_workflows(tmp_path, version="1.30.0")
    folder = tmp_path / ".github" / "workflows"
    assert done.written == [folder / f"sentinel-{p}.yml" for p in ci.PLATFORMS]
    (folder / "sentinel-web.yml").write_text("mine", encoding="utf-8")
    again = ci.write_workflows(tmp_path, ["web", "api"], version="1.30.0")
    assert again.written == [] and len(again.kept) == 2
    assert (folder / "sentinel-web.yml").read_text(encoding="utf-8") == "mine"
    forced = ci.write_workflows(tmp_path, ["web"], force=True, version="1.30.0")
    assert forced.written == [folder / "sentinel-web.yml"]
    with pytest.raises(ValueError):
        ci.workflow("windows")


def test_the_command(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "pyproject.toml").write_text("[tool.sentinel]\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    assert main(["ci", "api"]) == 0
    said = capsys.readouterr().out
    assert "Written: .github/workflows/sentinel-api.yml" in said
    assert ci.action_ref() in said
    assert main(["ci", "api"]) == 0
    assert "left as it is" in capsys.readouterr().out


@pytest.mark.parametrize("platform", ci.PLATFORMS)
def test_a_workflow_runs_the_cards_folder_it_is_given(platform: str) -> None:
    text = ci.workflow(platform, "1.31.0", "e2e/cards")
    assert "{cards}" not in text
    if platform == "android":
        # Inside the emulator's step: pytest itself, on that folder.
        assert "script: pytest e2e/cards -m android --sentinel-headless" in text
    else:
        assert _steps_of_the_action(text)[0]["with"]["cards"] == "e2e/cards"


def test_the_command_writes_the_cards_folder_of_the_settings(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "pyproject.toml").write_text(
        '[tool.sentinel]\ncards_dir = "e2e/cards"\n', encoding="utf-8"
    )
    monkeypatch.chdir(tmp_path)
    assert main(["ci"]) == 0
    folder = tmp_path / ".github" / "workflows"
    for platform in ci.PLATFORMS:
        text = (folder / f"sentinel-{platform}.yml").read_text(encoding="utf-8")
        assert "e2e/cards" in text and " cards -m" not in text, platform


def test_the_docs_use_the_action_at_a_version_that_has_it() -> None:
    # A version from before the action, or one not released yet, is a tag
    # GitHub cannot find the action in: a workflow copied from the docs fails.
    pages = [ROOT / "README.md", *sorted((ROOT / "docs").rglob("*.md"))]
    cited = {
        (page.relative_to(ROOT).as_posix(), version)
        for page in pages
        for version in re.findall(
            r"uses: *" + re.escape(ci.REPOSITORY) + r"@v(\d+\.\d+\.\d+)",
            page.read_text(encoding="utf-8"),
        )
    }
    assert cited, "the docs show how to use the action"
    this = tuple(int(part) for part in sentinel_version().split(".")[:3])
    wrong = [
        (page, version)
        for page, version in cited
        if not FIRST_WITH_THE_ACTION
        <= tuple(int(part) for part in version.split("."))
        <= this
    ]
    assert not wrong, wrong
