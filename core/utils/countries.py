"""
Countries as ISO 3166-1 alpha-2 codes.

Addresses reach the store as codes ("US"), three-letter codes ("USA") or names
("United States", "UK", "Deutschland"). Rules that compare countries, such as a
voucher limited to some, need one form, and need to know when a value is no
country at all: compared as text, "USA" is not "US", so a rule barring the US
would let it through.
"""

import re
import unicodedata
from functools import lru_cache

# Names that are no country's name in any language the store shows, keyed as
# _name_key() writes them
COMMON_NAMES = {
    "america": "US",
    "britain": "GB",
    "burma": "MM",
    "cape verde": "CV",
    "east timor": "TL",
    "eire": "IE",
    "england": "GB",
    "great britain": "GB",
    "holland": "NL",
    "ivory coast": "CI",
    "korea": "KR",
    "northern ireland": "GB",
    "palestine": "PS",
    "republic of ireland": "IE",
    "scotland": "GB",
    "u k": "GB",
    "u s": "US",
    "u s a": "US",
    "uae": "AE",
    "uk": "GB",
    "united states": "US",
    "usa": "US",
    "vatican": "VA",
    "vatican city": "VA",
    "wales": "GB",
}

# Codes outside the ISO list that are in use as countries. Kosovo has no ISO code
# of its own; "XK" is the one everyone uses, tax presets and address lookups too.
EXTRA_COUNTRIES = {"XK": "Kosovo"}
EXTRA_ALPHA3 = {"XKX": "XK"}

# The codes ISO leaves for users to assign: AA, QM-QZ, XA-XZ, ZZ
_USER_ASSIGNED = re.compile(r"^(AA|Q[M-Z]|X[A-Z]|ZZ)$")


def _name_key(text) -> str:
    """
    A country name to compare: no accents, case or punctuation, no leading
    "The", and "St"/"St." written "Saint".
    """
    text = unicodedata.normalize("NFKD", str(text or ""))
    text = "".join(char for char in text if not unicodedata.combining(char)).lower()
    text = text.replace("&", " and ")
    words = re.sub(r"[^\w]+", " ", text).split()
    if words and words[0] == "the":
        words = words[1:]
    return " ".join("saint" if word == "st" else word for word in words)


@lru_cache(maxsize=1)
def _names() -> dict[str, str]:
    """
    Every country's name, in every language the store supports, to its code.

    Built once: django-countries translates its names, so "Deutschland" and
    "Brasil" are known when German and Portuguese are store languages.
    """
    from django.conf import settings
    from django.utils import translation
    from django_countries import countries

    names = {}
    languages = ["en"] + [code for code, _name in getattr(settings, "LANGUAGES", [])]
    for language in languages:
        with translation.override(language):
            for code, name in countries:
                names.setdefault(_name_key(name), code)
    for code, name in EXTRA_COUNTRIES.items():
        names.setdefault(_name_key(name), code)
    for key, code in COMMON_NAMES.items():
        names.setdefault(key, code)
    return names


def _used_by_store(code: str) -> bool:
    """Whether the store's own tax or shipping settings use this user-assigned code."""
    from cart.models import TaxPresetRate, TaxRate
    from shipping.models import ShippingCountry, ShippingZone

    return (
        TaxRate.objects.filter(country=code).exists()
        or TaxPresetRate.objects.filter(country=code).exists()
        or ShippingCountry.objects.filter(country_code=code).exists()
        or ShippingZone.objects.filter(countries__contains=[code]).exists()
    )


def country_code(value) -> str:
    """
    The ISO alpha-2 code of a country given as a code or a name, or "" if it is none.

    Accepts two- and three-letter codes ("US", "usa"), names in any language the
    store supports ("Deutschland", "México"), "The Bahamas", "St Lucia", common
    names ("UK", "Republic of Ireland"), Kosovo ("XK"), and other user-assigned
    codes the store's own tax or shipping settings use.
    """
    from django_countries import countries

    text = " ".join(str(value or "").split())
    if not text:
        return ""
    upper = text.upper()
    if upper in EXTRA_COUNTRIES:
        return upper
    if upper in EXTRA_ALPHA3:
        return EXTRA_ALPHA3[upper]
    if len(text) in (2, 3):
        code = countries.alpha2(upper)
        if code:
            return code
        if _USER_ASSIGNED.match(upper) and _used_by_store(upper):
            return upper
    key = _name_key(text)
    return _names().get(key) or countries.by_name(text) or ""
