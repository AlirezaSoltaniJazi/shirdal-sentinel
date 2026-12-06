"""The workflows 'sentinel ci' writes, and the action they use."""

from pathlib import Path

import pytest
import yaml

from sentinel import ci
from sentinel.cli import main

ROOT = Path(__file__).resolve().parents[1]
ACTION = yaml.safe_load((ROOT / "action.yml").read_text(encoding="utf-8"))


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
