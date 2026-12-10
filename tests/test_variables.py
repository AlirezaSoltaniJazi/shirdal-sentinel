"""Variables per environment: saved on this computer, secrets encrypted."""

import json
import os
import stat
from pathlib import Path

import pytest
from cryptography.fernet import Fernet

from sentinel.check import find_cards
from sentinel.config import DEFAULT_ENVIRONMENTS, load_settings
from sentinel.models import Card, Step, StepType
from sentinel.secrets import (
    environment_prefix,
    known_environments,
    read_source,
    resolve,
    split,
)
from sentinel.ui.components.variables_panel import (
    environment_labels,
    shown_value,
    suggestions,
)
from sentinel.variables import (
    ENVIRONMENT_VARIABLE,
    KEY_VARIABLE,
    NO_SECRET_HERE,
    SAMPLE_CSV,
    Variable,
    VariableStore,
    looks_secret,
    open_store,
)


@pytest.fixture(autouse=True)
def _own_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """No key and no environment from the shell the tests are run in."""
    for name in (KEY_VARIABLE, ENVIRONMENT_VARIABLE, "SHOP_PASSWORD", "SHOP_URL"):
        monkeypatch.delenv(name, raising=False)


@pytest.fixture
def store(tmp_path: Path) -> VariableStore:
    """A store in an empty project, its keys in a folder of their own."""
    return VariableStore(
        tmp_path / "project" / "variables.json",
        tmp_path / "keys",
        tmp_path / "project" / "cards" / "variables.yaml",
    )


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


class TestWhetherAnythingChanged:
    def test_the_files_are_looked_at_without_being_read(
        self, store: VariableStore, tmp_path: Path
    ) -> None:
        # Every open page asks every two seconds whether the default changed.
        before = store.stamp()
        assert store.stamp() == before
        _staging(store)
        written = store.stamp()
        assert written != before and store.stamp() == written
        (tmp_path / "project" / "variables.json").unlink()
        assert store.stamp() != written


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
        data = tmp_path / "project" / "variables.json"
        # Windows keeps no such modes: there the key is private by where it
        # lies, in the person's own folder.
        if os.name != "nt":
            assert stat.S_IMODE(keys[0].stat().st_mode) == 0o600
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

    def test_one_environment_beats_all_and_the_shell_beats_the_rest(
        self, store: VariableStore, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _staging(store)  # Test data: SHOP_PASSWORD (secret) and SHOP_URL
        env = tmp_path / ".env"

        def url() -> tuple[str, str]:
            source = read_source(tmp_path, store)
            return source.values["SHOP_URL"], source.place("SHOP_URL")

        env.write_text("SHOP_URL=https://all.example.org\n", encoding="utf-8")
        assert url() == ("https://staging.example.org", "Staging, under Test data")
        env.write_text(
            "SHOP_URL=https://all.example.org\nSTAGING__SHOP_URL=https://file.example.org\n",
            encoding="utf-8",
        )
        assert url() == (
            "https://file.example.org",
            "the .env file, as STAGING__SHOP_URL",
        )
        monkeypatch.setenv("SHOP_URL", "https://shell.example.org")
        assert url() == ("https://shell.example.org", "your shell")
        monkeypatch.setenv("STAGING__SHOP_URL", "https://one.example.org")
        assert url() == ("https://one.example.org", "your shell, as STAGING__SHOP_URL")

    def test_the_plain_env_file_is_for_what_no_environment_sets(
        self, store: VariableStore, tmp_path: Path
    ) -> None:
        _staging(store)
        (tmp_path / ".env").write_text(
            "SHOP_PASSWORD=from-file\nMFA_CODE=123456\nUAT__SHOP_URL=https://uat.example.org\n",
            encoding="utf-8",
        )
        source = read_source(tmp_path, store)
        assert source.values["SHOP_PASSWORD"] == "hunter2"  # Staging has its own
        assert source.values["MFA_CODE"] == "123456"  # nobody else sets it
        assert source.values["SHOP_URL"] == "https://staging.example.org"
        assert source.place("MFA_CODE") == "the .env file"
        # An environment that only the settings offer takes its values from
        # the prefixed names.
        uat = read_source(tmp_path, store, "uat", offered=("Staging", "UAT"))
        assert uat.environment == "UAT" and not uat.problem
        assert uat.values["SHOP_URL"] == "https://uat.example.org"
        assert uat.values["SHOP_PASSWORD"] == "from-file"

    def test_the_prefix_of_an_environment(self) -> None:
        assert environment_prefix("UAT (QA)") == "UAT_QA__"
        assert environment_prefix("Pre-prod") == "PRE_PROD__"
        assert environment_prefix("Blue / Green") == "BLUE_GREEN__"
        assert environment_prefix("") == "" and environment_prefix("()") == ""

    def test_what_may_be_shown(self, store: VariableStore, tmp_path: Path) -> None:
        _staging(store)
        store.set("Staging", "SHOP_USER", "ada@example.org", False)
        (tmp_path / ".env").write_text("SHOP_REGION=emea\n", encoding="utf-8")
        step = Step(
            type=StepType.ACTION,
            text="{{url}} {{user}} {{region}} {{password}} {{pin}}",
        )
        card = Card(
            name="Shop",
            steps=[step],
            # The card calls the password a variable, but Test data says secret.
            variables={
                "url": "SHOP_URL",
                "region": "SHOP_REGION",
                "pin": "SHOP_PASSWORD",
            },
            secrets={"user": "SHOP_USER", "password": "SHOP_PASSWORD"},
        )
        source = read_source(tmp_path, store)
        values, missing = resolve(card, source.values)
        assert not missing
        hidden, shown = split(card, values, source)
        assert sorted(shown) == ["region", "url", "user"]
        assert sorted(hidden) == ["password", "pin"]

    def test_the_environment_of_the_runs_can_be_switched(
        self, store: VariableStore
    ) -> None:
        _staging(store)
        assert known_environments(store, ("staging", "UAT")) == ["Staging", "UAT"]
        assert store.use("UAT") == "" and store.default() == "UAT"
        assert store.environments() == ["Staging", "UAT"]
        assert store.use("staging") == "" and store.default() == "Staging"
        assert "name" in store.use("  ")

    def test_no_environment_at_all(self, store: VariableStore, tmp_path: Path) -> None:
        source = read_source(tmp_path, store)
        assert source.environment == "" and not source.problem
        assert resolve(_card(), source.values)[1] == [
            "password (SHOP_PASSWORD)",
            "address (SHOP_URL)",
        ]


class TestFiles:
    def test_everything_comes_back_on_another_computer(
        self, store: VariableStore, tmp_path: Path
    ) -> None:
        _staging(store)
        store.add_environment("Empty one")
        text = store.to_csv(with_secrets=True)
        assert text.splitlines()[0] == "environment,name,value,secret,permanent"
        assert "Staging,SHOP_PASSWORD,hunter2,yes,no" in text
        assert "Empty one,,,," in text
        other = VariableStore(tmp_path / "other" / "variables.json", tmp_path / "keys2")
        done = other.from_csv(text)
        assert (done.added, done.replaced, done.skipped) == (2, 0, [])
        assert done.environments == ["Staging", "Empty one"]
        assert other.variables("Staging") == store.variables("Staging")
        assert other.environments() == ["Staging", "Empty one"]
        assert other.default() == "Staging"
        saved = (tmp_path / "other" / "variables.json").read_text(encoding="utf-8")
        assert "hunter2" not in saved  # encrypted again on the way in

    def test_an_export_without_secrets_holds_none(self, store: VariableStore) -> None:
        _staging(store)
        text = store.to_csv()
        assert "hunter2" not in text and "Staging,SHOP_PASSWORD,,yes,no" in text
        assert "https://staging.example.org" in text
        again = store.from_csv(text)
        assert (again.added, again.replaced) == (0, 1)  # the address
        assert len(again.skipped) == 1 and "SHOP_PASSWORD" in again.skipped[0]
        assert store.variables("Staging")[0].value == "hunter2"  # left as it was
        assert "1 left out" in again.summary()

    def test_the_sample_file_can_be_imported(self, store: VariableStore) -> None:
        done = store.from_csv(SAMPLE_CSV)
        assert not done.problem and not done.skipped and done.added == 6
        assert store.environments() == ["Staging", "UAT"]
        by_name = {item.name: item for item in store.variables("UAT")}
        assert by_name["SHOP_PASSWORD"].secret and not by_name["SHOP_URL"].secret
        # The sample makes the address permanent, and nothing else.
        assert [item.name for item in by_name.values() if item.permanent] == [
            "SHOP_URL"
        ]

    def test_files_from_a_spreadsheet(self, store: VariableStore) -> None:
        text = "\ufeffEnvironment;Name;Value\nQA;SHOP_URL;https://qa.example.org\n"
        done = store.from_csv(text)
        assert done.added == 1 and done.environments == ["QA"]
        # Nothing says secret, and the name does not either: it is saved as it is.
        assert store.variables("QA") == [
            Variable("SHOP_URL", "https://qa.example.org", False)
        ]

    def test_a_value_is_a_secret_when_marked_or_when_its_name_says_so(
        self, store: VariableStore
    ) -> None:
        for name in ("SHOP_PASSWORD", "password", "API_KEY", "AUTH_TOKEN", "KEY"):
            assert looks_secret(name), name
        for name in ("SHOP_URL", "ADMIN_EMAIL", "MONKEY_NAME", "KEYBOARD", "address"):
            assert not looks_secret(name), name
        text = (
            "environment,name,value,secret\n"
            "QA,SHOP_PASSWORD,hunter2,\n"
            "QA,SHOP_URL,https://qa.example.org,\n"
            "QA,SHOP_TOKEN,visible-on-purpose,no\n"
            "QA,SHOP_USER,ada,yes\n"
        )
        assert store.from_csv(text).added == 4
        assert {item.name: item.secret for item in store.variables("QA")} == {
            "SHOP_PASSWORD": True,
            "SHOP_URL": False,
            "SHOP_TOKEN": False,
            "SHOP_USER": True,
        }

    def test_rows_that_cannot_be_used_do_not_stop_the_others(
        self, store: VariableStore
    ) -> None:
        text = (
            "environment,name,value,secret\n"
            "QA,2bad,x,no\n"
            ",SHOP_URL,x,no\n"
            "QA,SHOP_URL,https://qa.example.org,no\n"
        )
        done = store.from_csv(text)
        assert done.added == 1 and len(done.skipped) == 2
        assert "row 2 (2bad)" in done.skipped[0] and "row 3" in done.skipped[1]

    def test_a_file_that_is_something_else(self, store: VariableStore) -> None:
        for text in ("", "name,value\nA,1\n", "environment,name,value\n"):
            assert "columns environment, name and value" in store.from_csv(text).problem
        assert store.environments() == []


class TestPermanentVariables:
    def _friend(self, tmp_path: Path) -> VariableStore:
        """The same project cloned by someone else: only the committed file."""
        return VariableStore(
            tmp_path / "clone" / "variables.json",
            tmp_path / "keys-of-the-friend",
            tmp_path / "project" / "cards" / "variables.yaml",
        )

    def test_a_permanent_variable_is_in_the_file_that_is_committed(
        self, store: VariableStore, tmp_path: Path
    ) -> None:
        store.add_environment("UAT")
        assert (
            store.set("UAT", "SHOP_URL", "https://uat.example.org", False, True) == ""
        )
        assert store.set("UAT", "SHOP_USER", "ada@example.org", False) == ""
        shared = tmp_path / "project" / "cards" / "variables.yaml"
        text = shared.read_text(encoding="utf-8")
        assert (
            text.startswith("# Permanent variables") and "Never put a password" in text
        )
        assert "UAT:\n  SHOP_URL: https://uat.example.org" in text
        assert "ada@example.org" not in text
        personal = (tmp_path / "project" / "variables.json").read_text(encoding="utf-8")
        assert "uat.example.org" not in personal and "ada@example.org" in personal
        assert store.variables("UAT") == [
            Variable("SHOP_URL", "https://uat.example.org", False, permanent=True),
            Variable("SHOP_USER", "ada@example.org", False),
        ]
        assert store.permanent_place() == str(shared)

    def test_someone_who_clones_the_project_has_them(
        self, store: VariableStore, tmp_path: Path
    ) -> None:
        store.add_environment("UAT")
        store.set("UAT", "SHOP_URL", "https://uat.example.org", False, True)
        store.set("UAT", "SHOP_PASSWORD", "hunter2", True)
        friend = self._friend(tmp_path)
        assert friend.environments() == ["UAT"] and friend.default() == ""
        assert friend.variables("UAT") == [
            Variable("SHOP_URL", "https://uat.example.org", False, permanent=True)
        ]
        assert friend.use("UAT") == "" and friend.default() == "UAT"
        source = read_source(tmp_path / "clone", friend)
        assert source.values == source.values | {"SHOP_URL": "https://uat.example.org"}
        assert source.place("SHOP_URL") == "UAT, under Test data (permanent)"
        assert "SHOP_PASSWORD" not in friend.for_run("UAT")[0]

    def test_a_secret_is_never_permanent(
        self, store: VariableStore, tmp_path: Path
    ) -> None:
        store.add_environment("UAT")
        assert (
            store.set("UAT", "SHOP_PASSWORD", "hunter2", True, True) == NO_SECRET_HERE
        )
        assert store.variables("UAT") == []
        store.set("UAT", "SHOP_PASSWORD", "hunter2", True)
        assert store.make_permanent("UAT", "SHOP_PASSWORD", True) == NO_SECRET_HERE
        assert not (tmp_path / "project" / "cards" / "variables.yaml").exists()
        only_personal = VariableStore(tmp_path / "x" / "variables.json", tmp_path / "k")
        only_personal.add_environment("UAT")
        assert "no file" in only_personal.set("UAT", "SHOP_URL", "x", False, True)

    def test_your_own_value_takes_the_place_of_the_permanent_one(
        self, store: VariableStore, tmp_path: Path
    ) -> None:
        store.add_environment("UAT")
        store.set("UAT", "SHOP_USER", "team@example.org", False, True)
        store.set("UAT", "SHOP_USER", "me@example.org", False)
        assert store.variables("UAT") == [
            Variable("SHOP_USER", "me@example.org", False, overrides=True)
        ]
        assert store.for_run("UAT")[0] == {"SHOP_USER": "me@example.org"}
        assert self._friend(tmp_path).for_run("UAT")[0] == {
            "SHOP_USER": "team@example.org"
        }
        store.remove("UAT", "SHOP_USER")  # my own value first
        assert store.variables("UAT")[0].value == "team@example.org"
        store.remove("UAT", "SHOP_USER")  # then the permanent one
        assert store.variables("UAT") == []
        assert not (tmp_path / "project" / "cards" / "variables.yaml").exists()

    def test_a_variable_moves_between_the_two_places(
        self, store: VariableStore
    ) -> None:
        store.add_environment("UAT")
        store.set("UAT", "SHOP_URL", "https://uat.example.org", False)
        assert store.make_permanent("UAT", "SHOP_URL", True) == ""
        assert store.variables("UAT")[0].permanent
        assert store.make_permanent("UAT", "SHOP_URL", False) == ""
        assert store.variables("UAT") == [
            Variable("SHOP_URL", "https://uat.example.org", False)
        ]

    def test_where_a_permanent_value_stands_in_the_order(
        self, store: VariableStore, tmp_path: Path
    ) -> None:
        root = tmp_path / "project"
        store.add_environment("UAT")
        store.set("UAT", "SHOP_URL", "https://permanent.example.org", False, True)
        (root / ".env").write_text(
            "SHOP_URL=https://all.example.org\n", encoding="utf-8"
        )
        assert (
            read_source(root, store).values["SHOP_URL"].startswith("https://permanent")
        )
        store.set("UAT", "SHOP_URL", "https://mine.example.org", False)
        assert read_source(root, store).values["SHOP_URL"].startswith("https://mine")
        (root / ".env").write_text(
            "UAT__SHOP_URL=https://file.example.org\n", encoding="utf-8"
        )
        assert read_source(root, store).values["SHOP_URL"].startswith("https://file")

    def test_an_environment_goes_with_its_permanent_variables(
        self, store: VariableStore, tmp_path: Path
    ) -> None:
        store.add_environment("UAT")
        store.add_environment("Staging")
        store.set("UAT", "SHOP_URL", "https://uat.example.org", False, True)
        store.remove_environment("UAT")
        assert store.environments() == ["Staging"] and store.default() == "Staging"
        assert self._friend(tmp_path).environments() == []

    def test_a_file_carries_what_is_permanent(
        self, store: VariableStore, tmp_path: Path
    ) -> None:
        text = (
            "environment,name,value,secret,permanent\n"
            "UAT,SHOP_URL,https://uat.example.org,no,yes\n"
            "UAT,SHOP_PASSWORD,hunter2,yes,yes\n"
            "UAT,SHOP_USER,ada@example.org,no,\n"
        )
        done = store.from_csv(text)
        assert done.added == 2 and len(done.skipped) == 1
        assert "cannot be permanent" in done.skipped[0]
        assert "UAT,SHOP_URL,https://uat.example.org,no,yes" in store.to_csv()
        assert "UAT,SHOP_USER,ada@example.org,no,no" in store.to_csv()

    def test_the_file_is_next_to_the_cards_and_is_no_card(self, tmp_path: Path) -> None:
        settings = load_settings(tmp_path)
        store = open_store(settings)
        store.add_environment("UAT")
        store.set("UAT", "SHOP_URL", "https://uat.example.org", False, True)
        assert (
            settings.permanent_variables_path == tmp_path / "cards" / "variables.yaml"
        )
        assert settings.permanent_variables_path.is_file()
        assert find_cards([tmp_path / "cards"]) == []


class TestWhetherAnythingChangedAtTheEdges:
    def test_either_file_changes_the_stamp(
        self, store: VariableStore, tmp_path: Path
    ) -> None:
        nothing = store.stamp()
        assert nothing == ((0, 0), (0, 0))
        shared = tmp_path / "project" / "cards" / "variables.yaml"
        shared.parent.mkdir(parents=True)
        shared.write_text("Live:\n  url: https://shop.example.org\n", "utf-8")
        with_shared = store.stamp()
        assert with_shared[0] == (0, 0) and with_shared[1] != (0, 0)
        _staging(store)
        assert store.stamp()[0] != (0, 0)

    def test_a_store_with_personal_variables_only(self, tmp_path: Path) -> None:
        alone = VariableStore(tmp_path / "variables.json", tmp_path / "keys")
        assert alone.stamp() == ((0, 0), (0, 0))
        (tmp_path / "variables.json").write_text("{}", encoding="utf-8")
        assert alone.stamp()[0][1] == 2 and alone.stamp()[1] == (0, 0)
