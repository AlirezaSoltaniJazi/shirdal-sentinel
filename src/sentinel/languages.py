"""The languages offered when a card is set up for localization checks.

Any language code a browser knows can be typed by hand; this list only saves
the typing. The code is the one browsers use (``de-DE``). An app under test
often has its own name for the same language, written in one of a few styles.
"""

# Code as browsers know it -> name in English. Regional variants are listed
# where they change how dates and numbers are written.
LANGUAGES: dict[str, str] = {
    "en-GB": "English (United Kingdom)",
    "en-US": "English (United States)",
    "en-IE": "English (Ireland)",
    "en-AU": "English (Australia)",
    "en-CA": "English (Canada)",
    "de-DE": "German (Germany)",
    "de-AT": "German (Austria)",
    "de-CH": "German (Switzerland)",
    "fr-FR": "French (France)",
    "fr-BE": "French (Belgium)",
    "fr-CH": "French (Switzerland)",
    "fr-CA": "French (Canada)",
    "it-IT": "Italian (Italy)",
    "it-CH": "Italian (Switzerland)",
    "es-ES": "Spanish (Spain)",
    "es-MX": "Spanish (Mexico)",
    "pt-PT": "Portuguese (Portugal)",
    "pt-BR": "Portuguese (Brazil)",
    "nl-NL": "Dutch (Netherlands)",
    "nl-BE": "Dutch (Belgium)",
    "sv-SE": "Swedish",
    "da-DK": "Danish",
    "nb-NO": "Norwegian Bokmål",
    "no-NO": "Norwegian",
    "fi-FI": "Finnish",
    "pl-PL": "Polish",
    "cs-CZ": "Czech",
    "sk-SK": "Slovak",
    "hu-HU": "Hungarian",
    "ro-RO": "Romanian",
    "bg-BG": "Bulgarian",
    "hr-HR": "Croatian",
    "sl-SI": "Slovenian",
    "sr-RS": "Serbian",
    "el-GR": "Greek",
    "tr-TR": "Turkish",
    "ru-RU": "Russian",
    "uk-UA": "Ukrainian",
    "et-EE": "Estonian",
    "lv-LV": "Latvian",
    "lt-LT": "Lithuanian",
    "ar": "Arabic",
    "ar-SA": "Arabic (Saudi Arabia)",
    "ar-AE": "Arabic (United Arab Emirates)",
    "ar-EG": "Arabic (Egypt)",
    "he-IL": "Hebrew",
    "fa-IR": "Persian",
    "hi-IN": "Hindi",
    "zh-CN": "Chinese (Simplified)",
    "zh-TW": "Chinese (Traditional)",
    "ja-JP": "Japanese",
    "ko-KR": "Korean",
    "th-TH": "Thai",
    "vi-VN": "Vietnamese",
    "id-ID": "Indonesian",
    "ms-MY": "Malay",
}
# The ways an app may write the value that stands for a language.
KEY_STYLES: dict[str, str] = {
    "underscore": "de_DE",
    "language": "de",
    "code": "de-DE",
}
DEFAULT_KEY_STYLE = "underscore"


def tidy_code(code: str) -> str:
    """A code as browsers write it: ``de_de`` becomes ``de-DE``."""
    parts = code.strip().replace("_", "-").split("-")
    tidy = [parts[0].lower()]
    for part in parts[1:]:
        # A region has two letters and is written in capitals, a script four.
        tidy.append(part.upper() if len(part) == 2 else part.title())
    return "-".join(part for part in tidy if part)


def styled_key(code: str, style: str) -> str:
    """The app's name for a language in one of the ``KEY_STYLES``."""
    code = tidy_code(code)
    if style == "language":
        return code.split("-", maxsplit=1)[0]
    return code.replace("-", "_") if style == "underscore" else code


def language_choices() -> dict[str, str]:
    """Every listed language with its code, as in ``German (Germany) · de-DE``."""
    return {code: f"{name} · {code}" for code, name in LANGUAGES.items()}


def guess_style(pairs: list[tuple[str, str]]) -> str:
    """The style the given (code, key) pairs are written in; the default if unclear."""
    for style in KEY_STYLES:
        named = [(code, key) for code, key in pairs if key.strip()]
        if named and all(styled_key(code, style) == key.strip() for code, key in named):
            return style
    return DEFAULT_KEY_STYLE


def language_name(code: str) -> str:
    """A language in words; one that is not on the list is named by its code."""
    return LANGUAGES.get(tidy_code(code), "Other language")
