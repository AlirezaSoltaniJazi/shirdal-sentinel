"""Variables per environment: saved on this computer, secrets encrypted."""

import json
import stat
from pathlib import Path

import pytest
from cryptography.fernet import Fernet

from sentinel.config import DEFAULT_ENVIRONMENTS
from sentinel.models import Card, Step, StepType
from sentinel.secrets import read_source, resolve, split
from sentinel.ui.components.variables_panel import (
    environment_labels,
    shown_value,
    suggestions,
)
from sentinel.variables import (
    ENVIRONMENT_VARIABLE,
    KEY_VARIABLE,
    Variable,
    VariableStore,
)


@pytest.fixture(autouse=True)
def _own_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """No key and no environment from the shell the tests are run in."""
    for name in (KEY_VARIABLE, ENVIRONMENT_VARIABLE, "SHOP_PASSWORD", "SHOP_URL"):
        monkeypatch.delenv(name, raising=False)


@pytest.fixture
def store(tmp_path: Path) -> VariableStore:
    """A store in an empty project, its keys in a folder of their own."""
    return VariableStore(tmp_path / "project" / "variables.json", tmp_path / "keys")


def _staging(store: VariableStore) -> VariableStore:
    assert store.add_environment("Staging") == ""
    assert store.set("Staging", "SHOP_PASSWORD", "hunter2", True) == ""
    assert store.set("Staging", "SHOP_URL", "https://staging.example.org", False) == ""
    return store


def _card() -> Card:
    step = Step(type=StepType.ACTION, text="open {{address}}, type {{password}}")
    secrets = {"password": "SHOP_PASSWORD", "address": "SHOP_URL"}
    return Card(name="Shop", steps=[step], secrets=secrets)


class TestEnvironments:
    def test_no_two_default_environments_are_one_entry(self) -> None:
        # Staging is not Pre-prod, UAT is not Validation: each is offered apart.
        for apart in (
            ("Staging", "Pre-prod", "Release Candidate"),
            ("UAT", "Acceptance", "Validation"),
            ("QA", "Regression"),
            ("Performance", "Chaos"),
            ("Beta", "Canary"),
            ("Production", "Blue / Green", "Mirror / Shadow"),
        ):
            assert set(apart) <= set(DEFAULT_ENVIRONMENTS), apart
        assert not any("(" in name for name in DEFAULT_ENVIRONMENTS)
        assert len(set(DEFAULT_ENVIRONMENTS)) == len(DEFAULT_ENVIRONMENTS) == 21
        assert DEFAULT_ENVIRONMENTS[0] == "Development"
        assert DEFAULT_ENVIRONMENTS[-1] == "Production"

    def test_what_is_added_is_no_longer_offered(self, store: VariableStore) -> None:
        offered = ("Staging", "Pre-prod", "Live")
        assert suggestions(store, offered) == ["Staging", "Pre-prod", "Live"]
        store.add_environment("pre-prod")
        assert suggestions(store, offered) == ["Staging", "Live"]

    def test_the_first_one_becomes_the_default(self, store: VariableStore) -> None:
        assert store.default() == "" and store.environments() == []
        assert store.add_environment("  Staging ") == ""
        assert store.add_environment("Client   demo") == ""
        assert store.environments() == ["Staging", "Client demo"]
        assert store.default() == "Staging"
        store.set_default("Client demo")
        assert environment_labels(store) == {
            "Staging": "Staging",
            "Client demo": "Client demo (default)",
        }
        left = suggestions(store, DEFAULT_ENVIRONMENTS)
        assert "Staging" not in left and "UAT" in left

    def test_names_that_cannot_be_added(self, store: VariableStore) -> None:
        store.add_environment("Staging")
        assert "already" in store.add_environment("staging")
        assert "name" in store.add_environment("   ")
        assert "40" in store.add_environment("x" * 41)
        assert store.environments() == ["Staging"]

    def test_removing_the_default_hands_it_on(self, store: VariableStore) -> None:
        store.add_environment("Staging")
        store.add_environment("UAT")
        store.remove_environment("Staging")
        assert store.default() == "UAT" and store.environments() == ["UAT"]
        store.remove_environment("UAT")
        assert store.default() == ""

    def test_a_broken_file_is_an_empty_store(self, store: VariableStore) -> None:
        path = store._path  # pylint: disable=protected-access
        path.parent.mkdir(parents=True)
        path.write_text("not json", encoding="utf-8")
        assert store.environments() == [] and store.add_environment("QA") == ""


class TestVariables:
    def test_a_secret_is_not_written_as_it_is(
        self, store: VariableStore, tmp_path: Path
    ) -> None:
        _staging(store)
        path = tmp_path / "project" / "variables.json"
        text = path.read_text(encoding="utf-8")
        assert "hunter2" not in text and "https://staging.example.org" in text
        kept = json.loads(text)["environments"]["Staging"]["SHOP_PASSWORD"]
        assert kept["secret"] and kept["value"].startswith("enc:v1:")
        assert store.variables("Staging") == [
            Variable("SHOP_PASSWORD", "hunter2", True),
            Variable("SHOP_URL", "https://staging.example.org", False),
        ]

    def test_the_key_is_outside_the_project_and_private(
        self, store: VariableStore, tmp_path: Path
    ) -> None:
        _staging(store)
        keys = list((tmp_path / "keys").iterdir())
        assert len(keys) == 1 and not list((tmp_path / "project").glob("*.key"))
        assert stat.S_IMODE(keys[0].stat().st_mode) == 0o600
        data = tmp_path / "project" / "variables.json"
        assert stat.S_IMODE(data.stat().st_mode) == 0o600
        assert store.key_place() == str(keys[0])

    def test_without_the_key_a_secret_cannot_be_read(
        self, store: VariableStore, tmp_path: Path
    ) -> None:
        _staging(store)
        for key in (tmp_path / "keys").iterdir():
            key.unlink()
        secret, plain = store.variables("Staging")
        assert secret == Variable("SHOP_PASSWORD", "", True, False)
        assert plain.value == "https://staging.example.org"
        assert shown_value(secret) == "cannot be read on this computer"
        values, open_names = store.for_run("Staging")
        assert values == {"SHOP_URL": "https://staging.example.org"}
        assert open_names == {"SHOP_URL"}

    def test_the_key_can_come_from_the_environment(
        self, store: VariableStore, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv(KEY_VARIABLE, Fernet.generate_key().decode())
        _staging(store)
        assert not (tmp_path / "keys").exists() and KEY_VARIABLE in store.key_place()
        assert store.variables("Staging")[0].value == "hunter2"
        monkeypatch.setenv(KEY_VARIABLE, Fernet.generate_key().decode())
        assert not store.variables("Staging")[0].readable  # another key
        monkeypatch.setenv(KEY_VARIABLE, "not a key")
        assert "not saved" in store.set("Staging", "PIN", "1234", True)

    def test_a_variable_is_replaced_and_removed(self, store: VariableStore) -> None:
        _staging(store)
        assert store.set("Staging", "SHOP_PASSWORD", "other", True) == ""
        assert store.variables("Staging")[0].value == "other"
        store.remove("Staging", "SHOP_PASSWORD")
        assert [item.name for item in store.variables("Staging")] == ["SHOP_URL"]

    def test_what_cannot_be_saved(self, store: VariableStore) -> None:
        _staging(store)
        assert "environment" in store.set("Nowhere", "A", "1", False)
        assert "letters" in store.set("Staging", "2bad", "1", False)
        assert "value" in store.set("Staging", "EMPTY", "", True)

    def test_a_secret_is_never_shown(self) -> None:
        assert shown_value(Variable("A", "hunter2", True)) == "••••••"
        assert shown_value(Variable("A", "visible", False)) == "visible"


class TestWhatARunReads:
    def test_the_default_environment_is_read(
        self, store: VariableStore, tmp_path: Path
    ) -> None:
        _staging(store)
        source = read_source(tmp_path, store)
        assert source.environment == "Staging" and not source.problem
        values, missing = resolve(_card(), source.values)
        assert not missing
        hidden, shown = split(_card(), values, source)
        assert hidden == {"password": "hunter2"}
        assert shown == {"address": "https://staging.example.org"}
        assert source.place("SHOP_URL") == "Staging, under Test data"

    def test_another_environment_can_be_asked_for(
        self, store: VariableStore, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _staging(store)
        store.add_environment("UAT")
        store.set("UAT", "SHOP_URL", "https://uat.example.org", False)
        assert (
            read_source(tmp_path, store, "uat")
            .values["SHOP_URL"]
            .startswith("https://uat")
        )
        monkeypatch.setenv(ENVIRONMENT_VARIABLE, "UAT")
        assert read_source(tmp_path, store).environment == "UAT"
        assert read_source(tmp_path, store, "Staging").environment == "Staging"
        unknown = read_source(tmp_path, store, "Moon")
        assert "no environment called 'Moon'" in unknown.problem
        assert "Staging, UAT" in unknown.problem

    def test_the_shell_and_the_env_file_win_and_are_secrets(
        self, store: VariableStore, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _staging(store)
        (tmp_path / ".env").write_text("SHOP_PASSWORD=from-file\n", encoding="utf-8")
        monkeypatch.setenv("SHOP_URL", "https://ci.example.org")
        source = read_source(tmp_path, store)
        values, _ = resolve(_card(), source.values)
        assert values == {"password": "from-file", "address": "https://ci.example.org"}
        # What comes from outside the list is hidden: nothing says it may be shown.
        assert split(_card(), values, source) == (values, {})
        assert source.place("SHOP_URL") == "your shell"
        assert source.place("SHOP_PASSWORD") == "the .env file"

    def test_no_environment_at_all(self, store: VariableStore, tmp_path: Path) -> None:
        source = read_source(tmp_path, store)
        assert source.environment == "" and not source.problem
        assert resolve(_card(), source.values)[1] == [
            "password (SHOP_PASSWORD)",
            "address (SHOP_URL)",
        ]
