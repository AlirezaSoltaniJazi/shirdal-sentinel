"""Static checks on card files, run before a commit. No browser, no AI."""

import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from sentinel.cards import CARD_SUFFIX, load_card
from sentinel.data_rows import placeholders
from sentinel.models import LANGUAGE_COLUMNS, Card, CardKind, StepType
from sentinel.platforms import is_available, not_built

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
    """True when a typed value is nothing but secrets of the card."""
    names = placeholders(value)
    return bool(names) and all(name in card.outside() for name in names)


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
        if step.is_stale() and step.needs_ai():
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
    first = card.steps[0] if card.steps else None
    if first is not None and first.type is not StepType.NAVIGATE:
        result.warnings.append(
            "the first step is not a navigate step, so the card starts on a blank page"
        )
    _check_steps(card, result)
    _check_data(card, result)
    for platform in card.platforms():
        if not is_available(platform):
            what = "card" if platform is card.platform else "step"
            result.warnings.append(not_built(platform, what, ran=False))
    return result


def _check_data(card: Card, result: CardCheck) -> None:
    """Placeholders and data rows must fit each other."""
    used = placeholders(" ".join(card.texts()))
    columns = list(card.data[0]) if card.data else []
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
        if name not in LANGUAGE_COLUMNS and name not in card.outside()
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
