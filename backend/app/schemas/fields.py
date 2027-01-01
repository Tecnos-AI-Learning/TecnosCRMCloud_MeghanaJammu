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

003 adds the Opportunity rules at the end of this file (specs/003-opportunities/research.md
§2, §4, §6; data-model.md "Messages"). Those fields are declared with type Any in the
request models and checked "before" Pydantic, so each check below accepts ANY JSON value
(text, a number, true / false, a list, an object, null) and either returns the value to
save or raises ValueError with the spec's message; it never raises anything else, so a
wrong value type can never become a 500.

004 adds the Lead rules at the very end (specs/004-leads/data-model.md leads.*, "Messages";
research.md §2), in the same way: each Any check accepts any JSON value. The Lead lists are
imported under LEAD_* names, so they never replace the Opportunity's OPEN_STAGES and
STAGE_NAMES used above.

009 adds the Activity rules after them (specs/009-activities/data-model.md "Messages",
research.md §5): the rules that need only the one value. The rules with two fields (next
action and due date together, due date not before the date) are in the service.

2026-12-28 (009 research.md §5): step 2 also refuses half of a character pair (saveable_text),
so no text field can give a 500 for it. 001 uses saveable_text too (001 research.md §18 (h)).
"""

import re
import unicodedata
from datetime import date
from typing import Any
from urllib.parse import urlsplit

from email_validator import EmailNotValidError, validate_email

from app import clock
from app.errors import INVALID_EMAIL_MESSAGE
from app.models.account import INDUSTRIES
from app.models.activity import ACTIVITY_TYPES
from app.models.lead import NOT_A_FIT_REASONS
from app.models.lead import OPEN_STAGES as LEAD_OPEN_STAGES
from app.models.lead import SOURCES as LEAD_SOURCES
from app.models.lead import STAGE_NAMES as LEAD_STAGE_NAMES
from app.models.opportunity import (
    DEFAULT_CURRENCY,
    FORECASTS,
    LOST_REASONS,
    OPEN_STAGES,
    STAGE_NAMES,
)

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
UNSAVEABLE_TEXT_MESSAGE = "This text contains a character that cannot be saved."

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


# The largest id MySQL's INT column can hold.
_ID_MAX = 2_147_483_647


# ---------------------------------------------------------------------------
# Ids (005 FR-038)


def is_id(value: Any) -> bool:
    """Can this value be the id of a record or a user? Only a whole number from 1 to MySQL's INT
    maximum; true / false (a kind of int in Python) is none. The one check for the whole app: any
    other number is answered as an unknown id, and never gets to the database (005 research.md §5)."""
    return isinstance(value, int) and not isinstance(value, bool) and 1 <= value <= _ID_MAX


# ---------------------------------------------------------------------------
# Building blocks


def _nfkc(value: str) -> str:
    return unicodedata.normalize("NFKC", value)


def saveable_text(value: str) -> str:
    """The text unchanged, or ValueError when it has no UTF-8 form: it contains half of a
    character pair, such as "\\ud83d" in JSON. Neither MySQL nor bcrypt can take such a text
    (009 research.md §5). A whole emoji is fine."""
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        raise ValueError(UNSAVEABLE_TEXT_MESSAGE) from None
    return value


def _trim_or_none(value: str | None) -> str | None:
    """Steps 2 and 3: trim; empty -> None. Every text field comes through here, so it also
    refuses a text that cannot be saved."""
    if value is None:
        return None
    value = saveable_text(value.strip())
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


# ===========================================================================
# 003 Opportunities (data-model.md opportunities.*, "Messages"; research.md §2, §4, §6)

OPPORTUNITY_NAME_MAX = 255
LOST_NOTE_MAX = 1000
AMOUNT_MAX = 999_999_999_999
AMOUNT_MAX_DIGITS = 12  # len(str(AMOUNT_MAX))
DATE_YEAR_MIN = 2000
DATE_YEAR_MAX = 2100

OPPORTUNITY_NAME_REQUIRED_MESSAGE = "Opportunity name is required."
ACCOUNT_CHOICE_MESSAGE = "Choose an Account from the list."
OPEN_STAGE_MESSAGE = "Choose an open stage."
ANY_STAGE_MESSAGE = "Choose a stage from the list."
FORECAST_MESSAGE = "Choose a Forecast from the list."  # 007 FR-003
AMOUNT_FORMAT_MESSAGE = "Amount must be a whole number of yen, 0 or more."
AMOUNT_MAX_MESSAGE = "Amount must be at most 999,999,999,999 yen."
DATE_REQUIRED_MESSAGE = "Expected close date is required."
DATE_INVALID_MESSAGE = "Enter a valid date."
# Used by the services (phases 2 and 3), next to is_lost_reason() and check_currency().
LOST_REASON_MESSAGE = "Choose a lost reason."
LOST_NOTE_REQUIRED_MESSAGE = "Write a note to explain the reason."
CURRENCY_MESSAGE = "JPY is the only currency available."
# The board's ?view= (phase 4, FR-025), checked in services/board_service.py.
BOARD_VIEW_MESSAGE = "Choose All or My Opportunities."

# Amount text: digits only, or correct groups of three with commas (research.md §4 step 3).
# [0-9] (not \d) so only ASCII digits count; NFKC has already turned full-width ones into them.
_AMOUNT_DIGITS_RE = re.compile(r"[0-9]+")
_AMOUNT_GROUPED_RE = re.compile(r"[0-9]{1,3}(,[0-9]{3})+")
_DATE_RE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")


def opportunity_name(value: Any) -> str:
    """Trimmed; required; at most 255. Anything that is not text (null, a number, true /
    false, a list, an object) -> "Opportunity name is required." (research.md §2 table)."""
    if not isinstance(value, str):
        raise ValueError(OPPORTUNITY_NAME_REQUIRED_MESSAGE)
    return _required(
        value, OPPORTUNITY_NAME_REQUIRED_MESSAGE, "Opportunity name", OPPORTUNITY_NAME_MAX
    )


def amount(value: Any) -> int | None:
    """Whole yen 0 to 999,999,999,999, or None for empty (research.md §4 steps 1-5).

    1. true / false refused (bool is a kind of int in Python, so checked first); a JSON
       float (5.5, also 5.0), a list or an object refused; a JSON whole number used as is.
    2. Text: NFKC (full-width digits and comma -> half-width), trim; empty -> None.
    3. Digits only, or correct groups of three with commas ("1,200,000").
    4. Commas and leading zeros removed; more than 12 digits -> "at most" message, decided
       on the text BEFORE int(), so a very long number never reaches Python's limit on
       converting long text (which would raise a different error).
    5. 0 to 999,999,999,999.
    """
    if value is None:
        return None
    if isinstance(value, bool):
        raise ValueError(AMOUNT_FORMAT_MESSAGE)
    if isinstance(value, int):
        number = value
    elif isinstance(value, str):
        text = _nfkc(value).strip()
        if not text:
            return None
        if not (_AMOUNT_DIGITS_RE.fullmatch(text) or _AMOUNT_GROUPED_RE.fullmatch(text)):
            raise ValueError(AMOUNT_FORMAT_MESSAGE)
        digits = text.replace(",", "").lstrip("0") or "0"
        if len(digits) > AMOUNT_MAX_DIGITS:
            raise ValueError(AMOUNT_MAX_MESSAGE)
        number = int(digits)
    else:  # a float, a list, an object
        raise ValueError(AMOUNT_FORMAT_MESSAGE)
    if number < 0:
        raise ValueError(AMOUNT_FORMAT_MESSAGE)
    if number > AMOUNT_MAX:
        raise ValueError(AMOUNT_MAX_MESSAGE)
    return number


def _date_or_none(value: Any) -> date | None:
    """The date part shared by the expected close date (003) and both dates of an Activity
    (009): YYYY-MM-DD text, a date that exists, year 2000-2100. null, "" and only spaces ->
    None, so each field decides if it is required; anything else -> "Enter a valid date.".
    """
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError(DATE_INVALID_MESSAGE)
    text = value.strip()
    if not text:
        return None
    if not _DATE_RE.fullmatch(text):
        raise ValueError(DATE_INVALID_MESSAGE)
    try:
        result = date.fromisoformat(text)
    except ValueError:  # a date that does not exist, such as Feb 30
        raise ValueError(DATE_INVALID_MESSAGE) from None
    if not DATE_YEAR_MIN <= result.year <= DATE_YEAR_MAX:
        raise ValueError(DATE_INVALID_MESSAGE)
    return result


def expected_close_date(value: Any) -> date:
    """YYYY-MM-DD text only (research.md §6), a date that exists, year 2000-2100.

    null / "" -> "Expected close date is required."; anything else that is not such a
    date (other text, a number, true / false, a list, an object) -> "Enter a valid date."
    Pydantic's own date parsing is not used: it also accepts other forms, such as a number
    of seconds.
    """
    result = _date_or_none(value)
    if result is None:
        raise ValueError(DATE_REQUIRED_MESSAGE)
    return result


def open_stage(value: Any) -> str:
    """One of the open stages (create, edit, move, reopen). Won, Lost, an unknown stage,
    null or any value that is not text -> "Choose an open stage." (FR-008)."""
    if isinstance(value, str) and value in OPEN_STAGES:
        return value
    raise ValueError(OPEN_STAGE_MESSAGE)


def any_stage(value: Any) -> str:
    """One of the six stages (the edit's opened_stage). Anything else, also a value that is
    not text -> "Choose a stage from the list." (API only, research.md §8)."""
    if isinstance(value, str) and value in STAGE_NAMES:
        return value
    raise ValueError(ANY_STAGE_MESSAGE)


def forecast(value: Any) -> str:
    """One of FORECASTS (007 FR-003). Anything else, also "", null or a value that is not text ->
    "Choose a Forecast from the list.", for an open and for a closed Opportunity."""
    if isinstance(value, str) and value in FORECASTS:
        return value
    raise ValueError(FORECAST_MESSAGE)


def account_id(value: Any) -> int:
    """A JSON whole number only: true / false (a kind of int in Python), "5", 5.0, null, a
    list or an object -> "Choose an Account from the list." Whether the Account exists and
    may be seen is checked in the service (research.md §1, §2). A number outside MySQL's
    INT range cannot be an Account id, so it gets the same message here."""
    if not is_id(value):
        raise ValueError(ACCOUNT_CHOICE_MESSAGE)
    return value


def lost_note(value: str | None) -> str | None:
    """Trimmed; empty -> None; at most 1,000. Declared str | None in the request models
    (not Any), with a normal validator as 002's text fields, so Pydantic checks the type
    first. Whether a note is needed ("Other") is checked in the service."""
    return _optional(value, "Note", LOST_NOTE_MAX)


def is_lost_reason(value: Any) -> bool:
    """True only for text that is one of LOST_REASONS; False for anything else, also for a
    number, true / false, a list, an object or null (used by the services, research.md §2)."""
    return isinstance(value, str) and value in LOST_REASONS


def check_currency(value: Any) -> bool:
    """True only for "JPY" (FR-010, research.md §5). The service calls it only when
    currency_code was sent (a missing currency_code means JPY); null and every other value,
    of any type, give False."""
    return isinstance(value, str) and value == DEFAULT_CURRENCY


# ===========================================================================
# 004 Leads (data-model.md leads.*, "Messages"; research.md §2)
#
# The Lead's names, job title, email, phone and description use the 002 rules above
# (first_name, last_name, job_title, email, phone, description); the Not a fit note uses
# lost_note (data-model.md leads.not_a_fit_note: at most 1,000, "Note").

COMPANY_MAX = 255  # the same as an Account name (data-model.md leads.company)

COMPANY_REQUIRED_MESSAGE = "Company is required."
LEAD_SOURCE_MESSAGE = "Choose a source from the list."
# Used by the services (phases 2 and 3), as 003's messages above.
EMAIL_OR_PHONE_MESSAGE = "Enter an email or a phone number."
NOT_A_FIT_REASON_MESSAGE = "Choose a reason."
# "Write a note to explain the reason." (the same text as the lost note's).
NOT_A_FIT_NOTE_REQUIRED_MESSAGE = LOST_NOTE_REQUIRED_MESSAGE
LEAD_GROUP_MESSAGE = "Choose a group from the list."


def company(value: Any) -> str:
    """data-model.md leads.company: trimmed; required; at most 255. Anything that is not
    text (null, a number, true / false, a list, an object) -> "Company is required."."""
    if not isinstance(value, str):
        raise ValueError(COMPANY_REQUIRED_MESSAGE)
    return _required(value, COMPANY_REQUIRED_MESSAGE, "Company", COMPANY_MAX)


def lead_source(value: Any) -> str | None:
    """data-model.md leads.source: one of the sources (trimmed), or None for null, empty
    text or only spaces. Anything else (other text, a number, true / false, a list, an
    object) -> "Choose a source from the list." (FR-002)."""
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError(LEAD_SOURCE_MESSAGE)
    text = value.strip()
    if not text:
        return None
    if text not in LEAD_SOURCES:
        raise ValueError(LEAD_SOURCE_MESSAGE)
    return text


def lead_open_stage(value: Any) -> str:
    """data-model.md leads.stage, for edit and reopen: New, Contacted or Qualified.
    Converted, Not a fit, an unknown stage, null or a value that is not text -> "Choose an
    open stage." (FR-005, FR-009)."""
    if isinstance(value, str) and value in LEAD_OPEN_STAGES:
        return value
    raise ValueError(OPEN_STAGE_MESSAGE)


def lead_any_stage(value: Any) -> str:
    """data-model.md leads.stage, for the edit's opened_stage: one of the five stages.
    Anything else, also a value that is not text -> "Choose a stage from the list." (API
    only, research.md §3)."""
    if isinstance(value, str) and value in LEAD_STAGE_NAMES:
        return value
    raise ValueError(ANY_STAGE_MESSAGE)


def is_not_a_fit_reason(value: Any) -> bool:
    """data-model.md leads.not_a_fit_reason: True only for text that is one of the Not a fit
    reasons; False for anything else, also for a number, true / false, a list, an object or
    null (used by the services after the state rules, research.md §2)."""
    return isinstance(value, str) and value in NOT_A_FIT_REASONS


# ===========================================================================
# 009 Activities (data-model.md activities.*, "Messages"; research.md §5)

ACTIVITY_TEXT_MAX = 4000
NEXT_ACTION_MAX = 255

ACTIVITY_TYPE_MESSAGE = "Choose a type from the list."
ACTIVITY_TEXT_REQUIRED_MESSAGE = "Text is required."
ACTIVITY_DATE_REQUIRED_MESSAGE = "Date is required."
ACTIVITY_DATE_FUTURE_MESSAGE = "Date cannot be in the future."
# The Activities page's ?after= (013 FR-021), checked in services/activity_places.py.
ACTIVITY_PLACE_MESSAGE = "This place in the list is not valid. Please open this page again."


def activity_type(value: Any) -> str:
    """data-model.md activities.type: Call, Visit, Email or Note. Anything else, also null or
    a value that is not text -> "Choose a type from the list." (FR-003)."""
    if isinstance(value, str) and value in ACTIVITY_TYPES:
        return value
    raise ValueError(ACTIVITY_TYPE_MESSAGE)


def activity_text(value: Any) -> str:
    """data-model.md activities.text: trimmed; required; at most 4,000. Anything that is not
    text (null, a number, true / false, a list, an object) -> "Text is required."."""
    if not isinstance(value, str):
        raise ValueError(ACTIVITY_TEXT_REQUIRED_MESSAGE)
    return _required(value, ACTIVITY_TEXT_REQUIRED_MESSAGE, "Text", ACTIVITY_TEXT_MAX)


def activity_date(value: Any) -> date:
    """data-model.md activities.activity_date: a real date from the year 2000 to today in
    Japan (FR-004). null / "" -> "Date is required."."""
    result = _date_or_none(value)
    if result is None:
        raise ValueError(ACTIVITY_DATE_REQUIRED_MESSAGE)
    if result > clock.today_jst():
        raise ValueError(ACTIVITY_DATE_FUTURE_MESSAGE)
    return result


def next_action(value: str | None) -> str | None:
    """data-model.md activities.next_action: trimmed; empty -> None; at most 255. Declared
    str | None in the request models (not Any), as lost_note."""
    return _optional(value, "Next action", NEXT_ACTION_MAX)


def due_date(value: Any) -> date | None:
    """data-model.md activities.due_date: a real date up to the year 2100, or None for null /
    "" (FR-006). It may be before today. Whether it is needed, and that it is not before the
    Activity's date, is checked in the service (two fields)."""
    return _date_or_none(value)
