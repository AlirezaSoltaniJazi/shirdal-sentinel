"""Secrets of a card: named in the card, read from the environment, never kept."""

from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from conftest import FakeLlm

from sentinel.cards import dump_card, load_card, save_card
from sentinel.check import check_card
from sentinel.models import Card, SessionConfig, Step, StepType
from sentinel.recording import Recording, recorded_card
from sentinel.secrets import (
    MASK,
    Discreet,
    Source,
    environment,
    hide,
    hide_in,
    missing_message,
    name_problem,
    own_columns,
    read_env_file,
    resolve,
    used_secrets,
    variable_for,
)
from sentinel.ui.components.secrets_form import (
    add_secret,
    drop_column,
    read_from,
    remove_name,
    secret_rows,
    set_secret,
)


def _type(text: str, value: str) -> Step:
    """A hand-written step that types a value into a field."""
    locator = {"strategy": "label", "value": "Password"}
    options: dict[str, Any] = {"verb": "fill", "value": value, "locator": locator}
    return Step(type=StepType.ACTION, text=text, options=options)


def _sign_in() -> Card:
    steps = [
        Step(type=StepType.NAVIGATE, text="open the shop"),
        _type("type {{password}} into Password", "{{password}}"),
    ]
    secrets = {"password": "SHOP_PASSWORD"}
    return Card(name="Sign in", start_url="http://shop", steps=steps, secrets=secrets)


class TestEnvFile:
    def test_names_and_values_are_read(self, tmp_path: Path) -> None:
        path = tmp_path / ".env"
        path.write_text(
            "# the shop\n"
            "SHOP_PASSWORD=hunter2\n"
            "\n"
            "export API_KEY = 'abc def'\n"
            'QUOTED="a=b#c"\n'
            "EMPTY=\n"
            "not a variable\n",
            encoding="utf-8",
        )
        assert read_env_file(path) == {
            "SHOP_PASSWORD": "hunter2",
            "API_KEY": "abc def",
            "QUOTED": "a=b#c",
            "EMPTY": "",
        }

    def test_a_missing_file_is_no_variables(self, tmp_path: Path) -> None:
        assert read_env_file(tmp_path / ".env") == {}

    def test_the_real_environment_wins(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        (tmp_path / ".env").write_text("ONE=file\nTWO=file\n", encoding="utf-8")
        monkeypatch.setenv("TWO", "shell")
        monkeypatch.delenv("ONE", raising=False)
        found = environment(tmp_path)
        assert found["ONE"] == "file" and found["TWO"] == "shell"


class TestResolve:
    def test_values_come_from_the_named_variables(self) -> None:
        values, missing = resolve(_sign_in(), {"SHOP_PASSWORD": "hunter2"})
        assert values == {"password": "hunter2"} and not missing

    def test_an_unset_or_empty_variable_is_missing(self) -> None:
        for env in ({}, {"SHOP_PASSWORD": ""}):
            values, missing = resolve(_sign_in(), env)
            assert not values and missing == ["password (SHOP_PASSWORD)"]
        said = missing_message(["password (SHOP_PASSWORD)"])
        assert "password (SHOP_PASSWORD)" in said and ".env" in said

    def test_a_secret_no_step_uses_is_not_asked_for(self) -> None:
        card = _sign_in()
        card.secrets["token"] = "SHOP_TOKEN"
        assert used_secrets(card) == ["password"]
        assert resolve(card, {"SHOP_PASSWORD": "x1y2"}) == ({"password": "x1y2"}, [])

    def test_a_free_cards_description_counts_as_use(self) -> None:
        card = Card(name="Free", description="sign in with {{password}}")
        card.secrets["password"] = "SHOP_PASSWORD"
        assert used_secrets(card) == ["password"]


class TestHiding:
    def test_every_value_is_replaced(self) -> None:
        values = {"password": "hunter2", "pin": "hunter2-long"}
        said = "Expected 'hunter2-long' but found 'hunter2'"
        assert hide(said, values) == f"Expected '{MASK}' but found '{MASK}'"

    def test_empty_texts_and_very_short_values_are_left(self) -> None:
        assert hide(None, {"a": "hunter2"}) is None
        assert hide("row 12 of 20", {"pin": "12"}) == "row 12 of 20"

    def test_texts_inside_lists_and_dictionaries(self) -> None:
        details = {"found": ["hunter2", 3], "more": {"text": "is hunter2"}}
        assert hide_in(details, {"password": "hunter2"}) == {
            "found": [MASK, 3],
            "more": {"text": f"is {MASK}"},
        }

    def test_claude_is_asked_without_the_values(self) -> None:
        llm = FakeLlm(lambda prompt: {})
        Discreet(llm, {"password": "hunter2"}).ask("system", "typed: hunter2", {})
        assert llm.prompts == [f"typed: {MASK}"]

    def test_a_leftover_data_column_is_not_part_of_a_row(self) -> None:
        row = {"user": "ada", "password": "plain"}
        assert own_columns(row, _sign_in()) == {"user": "ada"}


class TestTheCard:
    def test_only_names_are_saved(self, tmp_path: Path) -> None:
        path = tmp_path / "sign-in.card.yaml"
        save_card(_sign_in(), path)
        text = path.read_text(encoding="utf-8")
        assert "password: SHOP_PASSWORD" in text
        loaded = load_card(path).card
        assert loaded is not None and loaded.secrets == {"password": "SHOP_PASSWORD"}

    def test_a_card_without_secrets_says_nothing_about_them(self) -> None:
        assert "secrets" not in dump_card(Card(name="Plain"))

    @pytest.mark.parametrize(
        "secrets",
        [{"my password": "A"}, {"password": "SHOP PASSWORD"}, {"language": "A"}],
    )
    def test_bad_names_are_refused(self, secrets: dict[str, str]) -> None:
        with pytest.raises(ValidationError):
            Card(name="A", secrets=secrets)

    def test_a_variable_is_named_after_the_card(self) -> None:
        assert variable_for("Admin: sign in", "password") == "ADMIN_SIGN_IN_PASSWORD"
        assert variable_for("2 factor", "code") == "SECRET_2_FACTOR_CODE"

    def test_a_recorded_password_becomes_a_secret(self) -> None:
        recording = Recording(steps=[_type("type it", "{{password}}")])
        recording.secrets.append("password")
        card = recorded_card("Shop sign in", recording, SessionConfig())
        assert card.secrets == {"password": "SHOP_SIGN_IN_PASSWORD"}
        assert "SHOP_SIGN_IN_PASSWORD" in recording.notes[0]
        assert "SHOP_SIGN_IN_PASSWORD" in card.description


class TestVariablesOfACard:
    def test_a_card_names_what_may_be_shown_apart_from_its_secrets(
        self, tmp_path: Path
    ) -> None:
        card = _sign_in()
        card.variables["address"] = "SHOP_URL"
        assert card.outside() == {"address": "SHOP_URL", "password": "SHOP_PASSWORD"}
        path = tmp_path / "a.card.yaml"
        save_card(card, path)
        assert "variables:\n  address: SHOP_URL" in path.read_text(encoding="utf-8")
        loaded = load_card(path).card
        assert loaded is not None and loaded.variables == {"address": "SHOP_URL"}

    def test_a_name_is_a_secret_or_a_variable_never_both(self) -> None:
        with pytest.raises(ValidationError, match="both a secret and a variable"):
            Card(name="A", secrets={"x": "A"}, variables={"x": "B"})
        with pytest.raises(ValidationError):
            Card(name="A", variables={"language": "A"})

    def test_the_form_moves_a_name_between_the_two(self) -> None:
        card = _sign_in()
        assert add_secret(card, "address", "SHOP_URL", secret=False) == ""
        assert card.variables == {"address": "SHOP_URL"}
        assert "already" in add_secret(card, "address", "OTHER")
        set_secret(card, "address", True)
        assert not card.variables and card.secrets["address"] == "SHOP_URL"
        set_secret(card, "password", False)
        assert card.variables == {"password": "SHOP_PASSWORD"}
        rows = secret_rows(card, Source({}))
        assert [(row.name, row.secret) for row in rows] == [
            ("password", False),
            ("address", True),
        ]
        remove_name(card, "password")
        remove_name(card, "address")
        assert not card.outside()

    def test_a_variable_is_no_data_column(self, tmp_path: Path) -> None:
        card = _sign_in()
        card.variables["address"] = "SHOP_URL"
        card.steps[0].text = "open {{address}}"
        path = tmp_path / "a.card.yaml"
        save_card(card, path)
        assert check_card(path).success, check_card(path).errors
        card.data = [{"address": "https://x.example.org"}]
        save_card(card, path)
        errors = check_card(path).errors
        assert len(errors) == 1 and "variable of the card" in errors[0]
        assert own_columns({"address": "x", "user": "ada"}, card) == {"user": "ada"}


class TestCheck:
    def test_a_secret_needs_no_data_column(self, tmp_path: Path) -> None:
        path = tmp_path / "a.card.yaml"
        save_card(_sign_in(), path)
        result = check_card(path)
        assert result.success, result.errors
        assert not any("secret" in warning for warning in result.warnings)

    def test_a_value_still_in_the_data_rows_is_an_error(self, tmp_path: Path) -> None:
        card = _sign_in()
        card.steps.append(_type("type {{user}} into User", "{{user}}"))
        card.data = [{"user": "ada", "password": "hunter2"}]
        path = tmp_path / "a.card.yaml"
        save_card(card, path)
        result = check_card(path)
        assert len(result.errors) == 1 and "plain text" in result.errors[0]

    def test_a_secret_nothing_uses_is_a_warning(self, tmp_path: Path) -> None:
        card = _sign_in()
        card.secrets["token"] = "SHOP_TOKEN"
        path = tmp_path / "a.card.yaml"
        save_card(card, path)
        result = check_card(path)
        assert result.success
        assert "secret 'token' (SHOP_TOKEN) is never used" in result.warnings


class TestTheForm:
    def test_rows_say_what_is_set_and_never_the_value(self) -> None:
        card = _sign_in()
        card.secrets["token"] = "SHOP_TOKEN"
        card.data = [{"token": "old"}]
        source = Source(
            {"SHOP_PASSWORD": "hunter2"}, places={"SHOP_PASSWORD": "your shell"}
        )
        rows = secret_rows(card, source)
        assert [(row.name, row.variable, row.is_set, row.in_data) for row in rows] == [
            ("password", "SHOP_PASSWORD", True, False),
            ("token", "SHOP_TOKEN", False, True),
        ]
        assert read_from(rows[0]) == "read from SHOP_PASSWORD, set in your shell"
        assert read_from(rows[1]) == "read from SHOP_TOKEN"
        assert "hunter2" not in repr(rows)

    def test_adding_a_secret(self) -> None:
        card = Card(name="Shop sign in")
        assert add_secret(card, " {{password}} ", "") == ""
        assert add_secret(card, "token", "SHOP_TOKEN") == ""
        assert card.secrets == {
            "password": "SHOP_SIGN_IN_PASSWORD",
            "token": "SHOP_TOKEN",
        }

    def test_what_cannot_be_added(self) -> None:
        card = _sign_in()
        assert "name" in add_secret(card, "", "X")
        assert "already" in add_secret(card, "password", "OTHER")
        assert "letters" in add_secret(card, "pass word", "X")
        assert "environment variable" in add_secret(card, "pin", "SHOP-PIN")
        assert "language" in name_problem("language_key", "X", card)
        assert card.secrets == {"password": "SHOP_PASSWORD"}

    def test_the_old_data_column_can_be_removed(self) -> None:
        card = _sign_in()
        card.data = [{"user": "ada", "password": "a"}, {"user": "bob", "password": "b"}]
        drop_column(card, "password")
        assert card.data == [{"user": "ada"}, {"user": "bob"}]
        drop_column(card, "user")
        assert not card.data
