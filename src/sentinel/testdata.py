"""Made-up test data for a country: a person, an address, a phone number.

The names and addresses come from the Faker library, which knows what they
look like in each country. Nothing here belongs to a real person on purpose,
and e-mail addresses use a domain that is reserved for examples unless another
one is asked for.
"""

import random
import re
import unicodedata
import uuid
from dataclasses import dataclass
from datetime import date
from typing import Any

from faker import Faker
from faker.config import AVAILABLE_LOCALES

from sentinel.i18n import later


@dataclass(frozen=True)
class Country:
    """What a country's test data needs besides Faker: its name and its formats."""

    label: str
    calling_code: str
    # Day, month and year in the order and with the separator the country writes.
    date_format: str = "%Y-%m-%d"


# Faker locale -> country. Date formats are the short CLDR date of the locale,
# written with a four-digit year; a locale whose format is not known here gets
# the international form, which cannot be misread.
# Only countries for which Faker has addresses and phone numbers of their own
# are listed: for the others it falls back to American ones, which would be
# wrong data. That leaves out Arabic, Turkish, Bulgarian, Irish and Belgian
# French for now.
COUNTRIES: dict[str, Country] = {
    "en_GB": Country("English (United Kingdom)", "44", "%d/%m/%Y"),
    "en_US": Country("English (United States)", "1", "%m/%d/%Y"),
    "en_AU": Country("English (Australia)", "61", "%d/%m/%Y"),
    "en_CA": Country("English (Canada)", "1"),
    "de_DE": Country("German (Germany)", "49", "%d.%m.%Y"),
    "de_AT": Country("German (Austria)", "43", "%d.%m.%Y"),
    "de_CH": Country("German (Switzerland)", "41", "%d.%m.%Y"),
    "fr_FR": Country("French (France)", "33", "%d/%m/%Y"),
    "fr_CH": Country("French (Switzerland)", "41", "%d.%m.%Y"),
    "it_IT": Country("Italian (Italy)", "39", "%d/%m/%Y"),
    "es_ES": Country("Spanish (Spain)", "34", "%d/%m/%Y"),
    "es_MX": Country("Spanish (Mexico)", "52"),
    "pt_PT": Country("Portuguese (Portugal)", "351", "%d/%m/%Y"),
    "pt_BR": Country("Portuguese (Brazil)", "55"),
    "nl_NL": Country("Dutch (Netherlands)", "31", "%d-%m-%Y"),
    "nl_BE": Country("Dutch (Belgium)", "32", "%d/%m/%Y"),
    "sv_SE": Country("Swedish", "46", "%Y-%m-%d"),
    "da_DK": Country("Danish", "45", "%d.%m.%Y"),
    "no_NO": Country("Norwegian", "47", "%d.%m.%Y"),
    "fi_FI": Country("Finnish", "358", "%d.%m.%Y"),
    "pl_PL": Country("Polish", "48", "%d.%m.%Y"),
    "cs_CZ": Country("Czech", "420", "%d.%m.%Y"),
    "sk_SK": Country("Slovak", "421"),
    "hu_HU": Country("Hungarian", "36"),
    "ro_RO": Country("Romanian", "40"),
    "hr_HR": Country("Croatian", "385"),
    "sl_SI": Country("Slovenian", "386"),
    "el_GR": Country("Greek", "30", "%d/%m/%Y"),
    "ru_RU": Country("Russian", "7"),
    "uk_UA": Country("Ukrainian", "380"),
    "he_IL": Country("Hebrew", "972"),
    "hi_IN": Country("Hindi", "91"),
    "zh_CN": Country("Chinese (Simplified)", "86"),
    "ja_JP": Country("Japanese", "81"),
    "ko_KR": Country("Korean", "82"),
}
COUNTRIES = {key: value for key, value in COUNTRIES.items() if key in AVAILABLE_LOCALES}
DEFAULT_COUNTRY = "en_GB"
DEFAULT_DOMAIN = "example.com"
MAX_DIGITS = 30
# What is generated, in the order it is shown: key and label.
FIELDS: dict[str, str] = {
    "first_name": later("First name"),
    "last_name": later("Last name"),
    "phone": later("Phone number"),
    "address": later("Address"),
    "city": later("City"),
    "postcode": later("Postal code"),
    "region": later("Region / County"),
    "email": later("Email"),
    "birth_date": later("Date of birth"),
    "uuid": "UUID",
    "number": later("Random number"),
}
_REGION_NAMES = (
    "county",
    "state",
    "administrative_unit",
    "province",
    "region",
    "canton",
)


def _ascii(text: str) -> str:
    """A name as it can stand in an e-mail address: plain letters and digits."""
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Za-z0-9]+", "", plain)


def national_number(raw: str, calling_code: str) -> str:
    """The digits of a phone number without the country's code and leading zeros."""
    digits = re.sub(r"\D", "", raw.split("x")[0])  # an extension is left out
    # "+30", "(+30)" and "0030" all say that the country's code comes first.
    prefix = re.match(r"^\W*(\+|00)", raw)
    if prefix and prefix[1] == "00":
        digits = digits.removeprefix("00")
    # Written without a plus, a number longer than any national one that
    # starts with the country's code carries that code too: "351 91 234 5678".
    coded = prefix is not None or len(digits) > 10
    if coded and digits.startswith(calling_code):
        digits = digits[len(calling_code) :]
    return digits.lstrip("0")


def random_number(digits: int, source: random.Random) -> str:
    """A number of exactly that many digits; the first is never 0."""
    digits = min(max(int(digits), 1), MAX_DIGITS)
    first = str(source.randint(1, 9))
    return first + "".join(str(source.randint(0, 9)) for _ in range(digits - 1))


def _region(fake: Any) -> str:
    """The county, state or province of an address, where the country has one."""
    for name in _REGION_NAMES:
        make = getattr(fake, name, None)
        if make is not None:
            try:
                return str(make())
            except AttributeError, TypeError, ValueError:
                continue
    return ""


def _phone(fake: Any, calling_code: str) -> str:
    """A mobile number where the country has a pattern for one, else any number."""
    make = getattr(fake, "cellphone_number", None) or fake.phone_number
    for _ in range(5):
        national = national_number(str(make()), calling_code)
        if 6 <= len(national) <= 12:
            return national
    return national


def generate(
    country: str = DEFAULT_COUNTRY,
    digits: int = 5,
    domain: str = DEFAULT_DOMAIN,
    seed: int | None = None,
) -> dict[str, str]:
    """One set of made-up data for a country, by the keys of ``FIELDS``.

    ``phone_local`` is the phone number without the country's code. With a
    ``seed`` the same data comes out every time.
    """
    chosen = country if country in COUNTRIES else DEFAULT_COUNTRY
    info = COUNTRIES[chosen]
    fake = Faker(chosen)
    source = random.Random(seed)
    if seed is not None:
        fake.seed_instance(seed)
    first, last = str(fake.first_name()), str(fake.last_name())
    local = "_".join(part for part in (_ascii(first), _ascii(last)) if part)
    born: date = fake.date_of_birth(minimum_age=18, maximum_age=85)
    national = _phone(fake, info.calling_code)
    where = domain.strip() or DEFAULT_DOMAIN
    made = (
        uuid.UUID(int=source.getrandbits(128), version=4)
        if seed is not None
        else uuid.uuid4()
    )
    return {
        "first_name": first,
        "last_name": last,
        "phone": f"+{info.calling_code} {national}",
        "phone_local": national,
        "address": str(fake.street_address()).replace("\n", ", "),
        "city": str(fake.city()),
        "postcode": str(fake.postcode()),
        "region": _region(fake),
        "email": f"{local or 'user' + random_number(6, source)}@{where}",
        "birth_date": born.strftime(info.date_format),
        "uuid": str(made),
        "number": random_number(digits, source),
    }
