"""The card checker behind ``sentinel check`` and the pre-commit hook."""

from pathlib import Path

from sentinel.cards import save_card
from sentinel.check import check_card, check_cards, format_checks
from sentinel.cli import main
from sentinel.models import (
    Card,
    CompiledAction,
    Locator,
    SessionConfig,
    Step,
    StepMeta,
    StepType,
    Strategy,
    Target,
    Verb,
)


def _compiled(text: str, value: str = "x", needs_review: bool = False) -> Step:
    step = Step(type=StepType.ACTION, text=text)
    target = Target(primary=Locator(strategy=Strategy.CSS, value="#field"))
    step.compiled = CompiledAction(verb=Verb.FILL, target=target, value=value)
    step.meta = StepMeta(
        source_hash=step.source_hash(),
        compiled_at="2026-11-16T00:00:00",
        compiled_by="claude",
        needs_review=needs_review,
    )
    return step


def _write(tmp_path: Path, card: Card, name: str = "card") -> Path:
    path = tmp_path / f"{name}.card.yaml"
    save_card(card, path)
    return path


def _navigate() -> Step:
    return Step(type=StepType.NAVIGATE, text="open example.com")


class TestCheckCard:
    def test_clean_card_has_no_findings(self, tmp_path: Path) -> None:
        card = Card(name="Good", steps=[_navigate(), _compiled("type x in the field")])
        result = check_card(_write(tmp_path, card))
        assert result.success and not result.warnings

    def test_invalid_file_is_an_error(self, tmp_path: Path) -> None:
        path = tmp_path / "bad.card.yaml"
        path.write_text("name: X\nsteps:\n  - type: dance\n")
        result = check_card(path)
        assert not result.success and "invalid" in result.errors[0]

    def test_unreviewed_repair_blocks_the_commit(self, tmp_path: Path) -> None:
        healed = _compiled("type x in the field", needs_review=True)
        result = check_card(
            _write(tmp_path, Card(name="A", steps=[_navigate(), healed]))
        )
        assert not result.success and "not reviewed" in result.errors[0]

    def test_duplicate_step_ids_are_an_error(self, tmp_path: Path) -> None:
        first, second = _navigate(), _navigate()
        second.id = first.id
        result = check_card(_write(tmp_path, Card(name="A", steps=[first, second])))
        assert any("used 2 times" in error for error in result.errors)

    def test_empty_step_and_missing_profile_are_errors(self, tmp_path: Path) -> None:
        card = Card(
            name="A",
            session=SessionConfig(mode="profile"),
            steps=[_navigate(), Step(type=StepType.ASSERT)],
        )
        errors = check_card(_write(tmp_path, card)).errors
        assert any("is empty" in error for error in errors)
        assert any("no profile is named" in error for error in errors)

    def test_uncompiled_steps_only_warn(self, tmp_path: Path) -> None:
        card = Card(
            name="A", steps=[_navigate(), Step(type=StepType.ACTION, text="click Save")]
        )
        result = check_card(_write(tmp_path, card))
        assert result.success and "1 step(s) are not compiled" in result.warnings[0]

    def test_possible_secret_and_missing_navigate_warn(self, tmp_path: Path) -> None:
        card = Card(name="A", steps=[_compiled("fill the password", value="hunter2")])
        warnings = check_card(_write(tmp_path, card)).warnings
        assert any("blank page" in warning for warning in warnings)
        assert any("secret" in warning for warning in warnings)


class TestCheckCommand:
    def test_folder_scan_report_and_exit_code(self, tmp_path: Path, capsys) -> None:  # type: ignore[no-untyped-def]
        _write(tmp_path, Card(name="Good", steps=[_navigate()]), "good")
        (tmp_path / "bad.card.yaml").write_text("steps: 5\n")
        (tmp_path / "notes.yaml").write_text("not: a card\n")
        checks = check_cards([tmp_path])
        assert [check.path.name for check in checks] == [
            "bad.card.yaml",
            "good.card.yaml",
        ]
        assert format_checks(checks).endswith("2 card(s) checked, 1 with errors")
        assert main(["check", str(tmp_path)]) == 1
        assert "bad.card.yaml: error:" in capsys.readouterr().out
        assert main(["check", str(tmp_path / "good.card.yaml")]) == 0
