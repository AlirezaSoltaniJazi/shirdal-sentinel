"""Static checks on card files, run before a commit. No browser, no AI."""

import json
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from sentinel.elements import FILE_NAME, ElementLibrary, ElementProblem
from sentinel.cards import CARD_SUFFIX, load_card
from sentinel.compiler.api_rules import build_api_step
from sentinel.data_rows import placeholders
from sentinel.tokens import secret_fields
from sentinel.models import (
    BROWSER_ONLY_VERBS,
    BROWSER_VALUE_VERBS,
    LANGUAGE_COLUMNS,
    Card,
    CardKind,
    CompiledRequest,
    StepType,
)
from sentinel.platforms import DEVICES, Platform, is_available, not_built

_SECRET_WORDS = re.compile(r"pass(word|wd)?|secret|token|api[_ -]?key", re.IGNORECASE)


@dataclass
class CardCheck:
    """What is wrong with one card file."""

    path: Path
    errors: list[str] = field(default_factory=list)  # block the commit
    warnings: list[str] = field(default_factory=list)  # worth knowing

    @property
    def success(self) -> bool:
        """True when nothing blocks the commit."""
        return not self.errors


def _step_label(card: Card, index: int) -> str:
    text = card.steps[index].text.strip()
    return f"step {index + 1} ({text})" if text else f"step {index + 1}"


def _is_secret(value: str, card: Card) -> bool:
    """True when what a typed value holds is not written in the card file:
    secrets of the card, and values a step keeps from an answer."""
    kept = card.kept()
    names = placeholders(value)
    return bool(names) and all(name in card.outside() or name in kept for name in names)


def _check_steps(card: Card, result: CardCheck) -> None:
    ids = Counter(step.id for step in card.steps)
    for step_id, count in ids.items():
        if count > 1:
            result.errors.append(f"step id '{step_id}' is used {count} times")
    pending = 0
    for index, step in enumerate(card.steps):
        label = _step_label(card, index)
        if not step.text.strip() and not step.options:
            result.errors.append(f"{label} is empty")
        if step.meta is not None and step.meta.needs_review and not step.is_stale():
            result.errors.append(
                f"{label} was repaired by Claude and not reviewed yet: open the card "
                "and approve the new locator, or compile the step again"
            )
        if step.is_stale() and card.needs_ai(step):
            pending += 1
        filled = getattr(step.compiled, "value", None)
        if (
            filled
            and step.type is StepType.ACTION
            and _SECRET_WORDS.search(step.text)
            and not _is_secret(str(filled), card)
        ):
            result.warnings.append(
                f"{label} may type a secret, stored in the card file as plain "
                "text: name it under the card's secrets and keep the value in "
                "an environment variable"
            )
    if pending:
        result.warnings.append(
            f"{pending} step(s) are not compiled; a plain 'pytest cards' run will "
            "stop there"
        )


def check_card(path: Path) -> CardCheck:
    """Check one card file."""
    result = CardCheck(path=path)
    loaded = load_card(path)
    if loaded.card is None:
        result.errors.append(loaded.error or "cannot be read")
        return result
    card = loaded.card
    if not card.name.strip():
        result.errors.append("the card has no name")
    if card.kind is CardKind.FREE:
        if not card.description.strip():
            result.errors.append("a free card needs a description")
        elif card.plan_stale():
            result.warnings.append(
                "the description is not compiled; a plain 'pytest cards' run "
                "will not run this card"
            )
    elif not card.steps:
        result.warnings.append("the card has no steps")
    if card.session.mode == "profile" and not card.session.profile:
        result.errors.append("session mode is 'profile' but no profile is named")
    if _starts_blank(card):
        result.warnings.append(
            "the first step in the browser is not a navigate step, so the card "
            "starts on a blank page"
        )
    if card.kind is CardKind.FREE and card.platform is not Platform.WEB:
        result.errors.append(
            "a free card is worked out in a browser: write a card of another "
            "platform as steps"
        )
    _check_steps(card, result)
    _check_elements(card, path, result)
    _check_api(card, result)
    _check_app(card, result)
    _check_data(card, result)
    _check_load(card, result)
    for platform in card.platforms():
        if not is_available(platform):
            what = "card" if platform is card.platform else "step"
            result.warnings.append(not_built(platform, what, ran=False))
    return result


def library_for(card_path: Path) -> ElementLibrary:
    """The saved elements a card reads: the file beside it, or beside the
    folder it is in, as for a personal card under ``cards/local``."""
    for folder in (card_path.parent, card_path.parent.parent):
        if (folder / FILE_NAME).is_file():
            return ElementLibrary(folder / FILE_NAME)
    return ElementLibrary(card_path.parent / FILE_NAME)


def _check_elements(card: Card, path: Path, result: CardCheck) -> None:
    """A step that names a saved element must find it in the library, with a
    locator for the platform the step runs on."""
    named = [
        (index, step) for index, step in enumerate(card.steps) if step.uses_element()
    ]
    if not named:
        return
    library = library_for(path)
    for index, step in named:
        label = _step_label(card, index)
        try:
            library.target(str(step.options["element"]), card.platform_of(step))
        except ElementProblem as error:
            result.errors.append(f"{label}: {error}")
        if "locator" in step.options:
            result.warnings.append(
                f"{label}: it names an element and gives a locator; the element "
                "is the one that is used"
            )


def _starts_blank(card: Card) -> bool:
    """True when the first thing a card does in the browser is not opening a page.

    Handing the browser a cookie or a header comes before the first page on
    purpose, so those steps do not count.
    """
    for step in card.steps:
        if card.platform_of(step) is not Platform.WEB:
            continue
        verb = step.options.get("verb")
        if verb in {verb.value for verb in BROWSER_VALUE_VERBS}:
            continue
        return step.type is not StepType.NAVIGATE
    return False


def _plain_secrets(request: CompiledRequest) -> list[str]:
    """The fields of a request that hold a secret written into the card."""
    sent = {"headers": request.headers, "form": request.form, "body": request.body}
    return [name for name, value in secret_fields(sent) if not placeholders(value)] + [
        name
        for name, value in request.headers.items()
        if name.lower() == "authorization" and not placeholders(value)
    ]


def _check_app(card: Card, result: CardCheck) -> None:
    """A card with steps in an app names the app, and asks what an app can do."""
    if not card.uses_device():
        return
    if card.app is None or not card.app.id.strip():
        result.errors.append(
            "the card has steps in an app but names no app: give it one under "
            "Card settings, or in the file as app: {id: com.example.shop}"
        )
    if len(card.device_platforms()) > 1:
        result.errors.append(
            "the card has steps on Android and on iOS: a card tests one app, so "
            "write one card for each"
        )
    browser_only = {verb.value for verb in BROWSER_ONLY_VERBS}
    for index, step in enumerate(card.steps):
        if card.platform_of(step) not in DEVICES:
            continue
        label = _step_label(card, index)
        if step.type in (StepType.ACCESSIBILITY, StepType.EXTRACT):
            result.errors.append(
                f"{label}: a step of type {step.type.value} works in a browser, "
                "not in an app"
            )
        verb = step.options.get("verb") or getattr(step.compiled, "verb", None)
        if verb in browser_only:
            result.errors.append(f"{label}: '{verb}' works in a browser, not in an app")


def _check_api(card: Card, result: CardCheck) -> None:
    """A step on the API must be written out well enough to run."""
    for index, step in enumerate(card.steps):
        if card.platform_of(step) is not Platform.API:
            continue
        label = _step_label(card, index)
        try:
            compiled = build_api_step(step)
        except ValueError as error:
            result.errors.append(f"{label}: {str(error).splitlines()[0]}")
            continue
        if not isinstance(compiled, CompiledRequest):
            continue
        if compiled.url.startswith("/") and not card.start_url.strip():
            result.errors.append(
                f"{label}: the address is a path, and the card has no start URL "
                "to add it to"
            )
        plain = _plain_secrets(compiled)
        if plain:
            result.warnings.append(
                f"{label} sends {', '.join(dict.fromkeys(plain))} as plain text "
                "stored in the card file: name it under the card's secrets and "
                "keep the value in an environment variable"
            )


def _check_load(card: Card, result: CardCheck) -> None:
    """A card with load settings must be one a load run can send."""
    if card.load is None:
        return
    from sentinel.engine.load import (  # pylint: disable=import-outside-toplevel
        load_problems,
        request_lines,
        stages_of,
        total_seconds,
    )

    result.errors += [f"load: {problem}" for problem in load_problems(card)]
    known = request_lines(card)
    for line in card.load.requests:
        if line not in known:
            result.errors.append(
                f"load: the thresholds for '{line}' name no request of the card "
                f"(it has: {', '.join(known) or 'none'})"
            )
    limits = [card.load.thresholds, *card.load.requests.values()]
    if card.load.shape.value != "smoke" and not any(item.named() for item in limits):
        result.warnings.append(
            "load: there are no thresholds, so a load run cannot fail on speed "
            "or errors"
        )
    if total_seconds(stages_of(card.load)) <= 0:
        result.errors.append("load: the run would last no time at all")


def _check_kept(card: Card, columns: list[str], result: CardCheck) -> set[str]:
    """A value a step keeps must be kept before it is used. Returns the names."""
    kept: dict[str, int] = {}
    for index, step in enumerate(card.steps):
        for name in step.keeps():
            kept.setdefault(name, index)
    taken = [*columns, *card.outside()]
    used: set[str] = set()
    for index, step in enumerate(card.steps):
        names = placeholders(" ".join([step.text, json.dumps(step.options)]))
        for name in names:
            if name not in kept or name in taken:
                continue
            used.add(name)
            if kept[name] >= index:
                result.errors.append(
                    f"{{{{{name}}}}} is used in {_step_label(card, index)}, before "
                    f"step {kept[name] + 1} keeps it"
                )
    for name, index in kept.items():
        if name in taken:
            result.warnings.append(
                f"step {index + 1} keeps a value as '{name}', which the card "
                "already has: the kept value takes its place from that step on"
            )
        elif name not in used:
            result.warnings.append(
                f"step {index + 1} keeps a value as '{name}', which no later "
                "step uses"
            )
    return set(kept)


def _check_data(card: Card, result: CardCheck) -> None:
    """Placeholders and data rows must fit each other."""
    used = placeholders(" ".join(card.texts()))
    columns = list(card.data[0]) if card.data else []
    kept = _check_kept(card, columns, result)
    named = [name for name in used if name in LANGUAGE_COLUMNS]
    if named and card.localization is None:
        result.errors.append(
            f"{{{{{named[0]}}}}} is used but the card is not checked in any language"
        )
    _check_secrets(card, used, columns, result)
    # The language of a run is filled in by the run, a secret is read from the
    # environment: neither comes from a data row.
    used = [
        name
        for name in used
        if name not in LANGUAGE_COLUMNS
        and name not in card.outside()
        and (name not in kept or name in columns)
    ]
    columns = [name for name in columns if name not in card.outside()]
    for name in used:
        if name not in columns:
            result.errors.append(
                f"{{{{{name}}}}} is used but the card's data rows have no column "
                f"called '{name}'"
            )
    for name in columns:
        if name not in used:
            result.warnings.append(f"data column '{name}' is never used")
    # A blank cell is allowed: the steps using it are left out for that row.
    # A column that is blank in every row does nothing at all, though.
    for name in used:
        if card.data and not any(row.get(name, "").strip() for row in card.data):
            result.warnings.append(f"no data row has a value for '{name}'")


def _check_secrets(
    card: Card, used: list[str], columns: list[str], result: CardCheck
) -> None:
    """A secret or variable must be used, and must not also be a data column."""
    for name, variable in card.outside().items():
        kind = "secret" if name in card.secrets else "variable"
        if name not in used:
            result.warnings.append(f"{kind} '{name}' ({variable}) is never used")
        if name in columns and kind == "secret":
            result.errors.append(
                f"'{name}' is a secret, but the data rows still have a column "
                f"called '{name}' with its value in plain text: remove the column"
            )
        elif name in columns:
            result.errors.append(
                f"'{name}' is a variable of the card, but the data rows have a "
                f"column called '{name}' too: remove the column, or the variable"
            )


def find_cards(targets: list[Path]) -> list[Path]:
    """Card files among ``targets``: files as given, folders searched."""
    found: list[Path] = []
    for target in targets:
        if target.is_dir():
            found.extend(sorted(target.rglob(f"*{CARD_SUFFIX}")))
        elif target.name.endswith(CARD_SUFFIX):
            found.append(target)
    return found


def check_cards(targets: list[Path]) -> list[CardCheck]:
    """Check every card file under ``targets``."""
    return [check_card(path) for path in find_cards(targets)]


def format_checks(checks: list[CardCheck]) -> str:
    """Report of every finding, one line each."""
    lines = []
    for check in checks:
        lines += [f"{check.path}: error: {message}" for message in check.errors]
        lines += [f"{check.path}: warning: {message}" for message in check.warnings]
    failed = sum(1 for check in checks if not check.success)
    lines.append(f"{len(checks)} card(s) checked, {failed} with errors")
    return "\n".join(lines)
