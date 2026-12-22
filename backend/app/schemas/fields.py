"""Shared field rules for Accounts and Contacts (spec FR-022, data-model.md, research.md §7, §8).

Each public function takes the value that was sent (a string or None) and returns the value
to save (a string or None), or raises ValueError with the message shown next to the field.
The Account and Contact request models call them from Pydantic field_validators.

Order for every field (research.md §7):
  1. NFKC (full-width -> half-width), only for email, website, phone and postal code;
  1b. phone and postal code only: other dash characters -> "-";
  2. trim;
  3. empty -> None (required fields: the "... is required." message);
  4. format check;
  5. length check on the final value, with the field's label.
Names, address and description are kept exactly as typed (no NFKC).
"""

import re
import unicodedata
from urllib.parse import urlsplit

from email_validator import EmailNotValidError, validate_email

from app.errors import INVALID_EMAIL_MESSAGE
from app.models.account import INDUSTRIES

# Maximum lengths in characters (data-model.md accounts.*, contacts.*).
NAME_MAX = 255  # Account name
STREET_MAX = 255
WEBSITE_MAX = 255
FIRST_NAME_MAX = 100
LAST_NAME_MAX = 100
JOB_TITLE_MAX = 100
CITY_MAX = 100
PREFECTURE_STATE_MAX = 100
COUNTRY_MAX = 100
EMAIL_MAX = 254
PHONE_MAX = 40
POSTAL_CODE_MAX = 20
DESCRIPTION_MAX = 4000

# Messages (data-model.md "Messages").
ACCOUNT_NAME_REQUIRED_MESSAGE = "Account name is required."
LAST_NAME_REQUIRED_MESSAGE = "Last name is required."
INDUSTRY_MESSAGE = "Choose an industry from the list."
WEBSITE_MESSAGE = "Enter a web address starting with http:// or https://."
PHONE_MESSAGE = "Phone may contain only digits, spaces and + - ( )."
POSTAL_CODE_MESSAGE = "Postal code may contain only letters, digits, spaces and hyphens."
EMAIL_MESSAGE = INVALID_EMAIL_MESSAGE  # "Enter a valid email address."

# Dash characters that NFKC leaves alone: katakana long-vowel mark, minus sign, and
# U+2010 to U+2015 (hyphen, non-breaking hyphen, figure dash, en dash, em dash, bar).
_DASHES = str.maketrans({c: "-" for c in "\u30fc\u2212\u2010\u2011\u2012\u2013\u2014\u2015"})

_PHONE_RE = re.compile(r"[0-9 +\-()]+")
_POSTAL_CODE_RE = re.compile(r"[A-Za-z0-9 \-]+")
# A scheme is looked for only at the very start of the value (research.md §8).
_SCHEME_WITH_SLASHES_RE = re.compile(r"^([A-Za-z][A-Za-z0-9+.\-]*)://")
_SCHEME_ONLY_RE = re.compile(r"^[A-Za-z][A-Za-z0-9+.\-]*:(?!\d)")
_WHITESPACE_RE = re.compile(r"\s")


def length_message(label: str, max_len: int) -> str:
    """ "<Label> must be at most N characters." """
    return f"{label} must be at most {max_len:,} characters."


# ---------------------------------------------------------------------------
# Building blocks


def _nfkc(value: str) -> str:
    return unicodedata.normalize("NFKC", value)


def _trim_or_none(value: str | None) -> str | None:
    """Steps 2 and 3: trim; empty -> None."""
    if value is None:
        return None
    value = value.strip()
    return value or None


def _check_length(value: str, label: str, max_len: int) -> str:
    """Step 5. len() counts Unicode characters, so a Japanese character counts as 1."""
    if len(value) > max_len:
        raise ValueError(length_message(label, max_len))
    return value


def _required(value: str | None, message: str, label: str, max_len: int) -> str:
    value = _trim_or_none(value)
    if value is None:
        raise ValueError(message)
    return _check_length(value, label, max_len)


def _optional(value: str | None, label: str, max_len: int) -> str | None:
    value = _trim_or_none(value)
    if value is None:
        return None
    return _check_length(value, label, max_len)


# ---------------------------------------------------------------------------
# Required text


def account_name(value: str | None) -> str:
    return _required(value, ACCOUNT_NAME_REQUIRED_MESSAGE, "Account name", NAME_MAX)


def last_name(value: str | None) -> str:
    return _required(value, LAST_NAME_REQUIRED_MESSAGE, "Last name", LAST_NAME_MAX)


# ---------------------------------------------------------------------------
# Optional plain text (kept as typed, only trimmed)


def first_name(value: str | None) -> str | None:
    return _optional(value, "First name", FIRST_NAME_MAX)


def job_title(value: str | None) -> str | None:
    return _optional(value, "Job title", JOB_TITLE_MAX)


def street(value: str | None) -> str | None:
    return _optional(value, "Street", STREET_MAX)


def city(value: str | None) -> str | None:
    return _optional(value, "City", CITY_MAX)


def prefecture_state(value: str | None) -> str | None:
    return _optional(value, "Prefecture/State", PREFECTURE_STATE_MAX)


def country(value: str | None) -> str | None:
    return _optional(value, "Country", COUNTRY_MAX)


def description(value: str | None) -> str | None:
    return _optional(value, "Description", DESCRIPTION_MAX)


# ---------------------------------------------------------------------------
# Fields with a format


def industry(value: str | None) -> str | None:
    """One of INDUSTRIES (research.md §4), or empty."""
    value = _trim_or_none(value)
    if value is None:
        return None
    if value not in INDUSTRIES:
        raise ValueError(INDUSTRY_MESSAGE)
    return value


def email(value: str | None) -> str | None:
    """NFKC, trim, then a valid email address. Stored as typed (not lower-cased).

    The length is checked before the format here: email_validator refuses an address over
    254 characters itself, which would otherwise hide the length message.
    """
    if value is None:
        return None
    value = _trim_or_none(_nfkc(value))
    if value is None:
        return None
    _check_length(value, "Email", EMAIL_MAX)
    try:
        validate_email(value, check_deliverability=False)
    except EmailNotValidError:
        raise ValueError(EMAIL_MESSAGE) from None
    return value


def website(value: str | None) -> str | None:
    """http/https only; "https://" added when there is no scheme (research.md §8)."""
    if value is None:
        return None
    value = _trim_or_none(_nfkc(value))
    if value is None:
        return None

    with_slashes = _SCHEME_WITH_SLASHES_RE.match(value)
    if with_slashes:
        if with_slashes.group(1).lower() not in ("http", "https"):
            raise ValueError(WEBSITE_MESSAGE)
    elif _SCHEME_ONLY_RE.match(value):
        # javascript:, data:, mailto:, vbscript: ... (but "example.com:8080" is a port).
        raise ValueError(WEBSITE_MESSAGE)
    else:
        value = "https://" + value

    if _WHITESPACE_RE.search(value):
        raise ValueError(WEBSITE_MESSAGE)
    try:
        host = urlsplit(value).netloc
    except ValueError:  # e.g. a broken IPv6 address in brackets
        raise ValueError(WEBSITE_MESSAGE) from None
    if not host:
        raise ValueError(WEBSITE_MESSAGE)
    return _check_length(value, "Website", WEBSITE_MAX)


def _phone_like(value: str | None) -> str | None:
    """Steps 1, 1b, 2, 3 for phone and postal code."""
    if value is None:
        return None
    return _trim_or_none(_nfkc(value).translate(_DASHES))


def phone(value: str | None) -> str | None:
    value = _phone_like(value)
    if value is None:
        return None
    if not _PHONE_RE.fullmatch(value):
        raise ValueError(PHONE_MESSAGE)
    return _check_length(value, "Phone", PHONE_MAX)


def postal_code(value: str | None) -> str | None:
    value = _phone_like(value)
    if value is None:
        return None
    if not _POSTAL_CODE_RE.fullmatch(value):
        raise ValueError(POSTAL_CODE_MESSAGE)
    return _check_length(value, "Postal code", POSTAL_CODE_MAX)
