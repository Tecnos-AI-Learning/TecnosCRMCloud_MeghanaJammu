"""Activity field rules in app/schemas/fields.py (specs/009-activities US1-4, US1-5, spec Edge
Cases "trimming", "lengths", "date limits", "today"; data-model.md "Messages"; research.md §5).

Unit part (phase 1, T006): the rules that need one value, no database. Phase 2 adds the API part
(T016) at the end of this file, with the rules that need two fields.
"Today" always comes from the `clock` fixture (2026-12-21, 18:00 in Japan), never from the PC.
"""

from datetime import date, datetime, timezone

import pytest

from app.models.activity import ACTIVITY_TYPES
from app.schemas import fields

TYPE = "Choose a type from the list."
TEXT_REQUIRED = "Text is required."
TEXT_TOO_LONG = "Text must be at most 4,000 characters."
DATE_REQUIRED = "Date is required."
DATE_INVALID = "Enter a valid date."
DATE_FUTURE = "Date cannot be in the future."
NEXT_ACTION_TOO_LONG = "Next action must be at most 255 characters."

EMPTY = [None, "", "   ", "\u3000"]
WRONG_TYPES = [5, 5.5, True, False, ["x"], {"a": 1}, [], {}]

# Not a real date from 2000 to 2100 in the form YYYY-MM-DD: refused by both dates.
INVALID_DATES = [
    "2026-02-30",  # does not exist
    "2025-02-29",  # not a leap year
    "0026-12-20",
    "1999-12-31",
    "2101-01-01",
    "20/12/2026",
    "2026/12/20",
    "2026-12-20T00:00:00",
    "2026-1-5",
    "２０２６-１２-２０",  # full-width digits
    "yesterday",
    20261220,
    1766620800,  # a number of seconds, which Pydantic's own date parsing would accept
]


@pytest.fixture(autouse=True)
def _fixed_clock(clock):
    return clock


def _refused(check, value, message):
    with pytest.raises(ValueError) as info:
        check(value)
    assert str(info.value) == message


# ---------------------------------------------------------------------------
# type (data-model.md activities.type; US1-4)


def test_the_types_are_the_four_of_the_spec_in_order():
    assert ACTIVITY_TYPES == ("Call", "Visit", "Email", "Note")


@pytest.mark.parametrize("value", ["Call", "Visit", "Email", "Note"])
def test_every_type_is_accepted(value):
    assert fields.activity_type(value) == value


@pytest.mark.parametrize(
    "value", ["call", " Call", "Meeting", "Call, Visit", *EMPTY, *WRONG_TYPES], ids=repr
)
def test_other_types_are_refused(value):
    _refused(fields.activity_type, value, TYPE)


# ---------------------------------------------------------------------------
# text (data-model.md activities.text; US1-4)


def test_text_is_trimmed_and_keeps_its_line_breaks():
    assert fields.activity_text("  Called.\nThey will call back. \n") == (
        "Called.\nThey will call back."
    )


@pytest.mark.parametrize("value", [*EMPTY, "\n \n", *WRONG_TYPES], ids=repr)
def test_text_is_required(value):
    _refused(fields.activity_text, value, TEXT_REQUIRED)


def test_text_4000_is_accepted_and_4001_refused():
    assert fields.activity_text("a" * 4000) == "a" * 4000
    assert fields.activity_text("神" * 4000) == "神" * 4000  # a Japanese character counts as 1
    _refused(fields.activity_text, "a" * 4001, TEXT_TOO_LONG)


def test_text_length_is_counted_after_trimming():
    assert fields.activity_text("  " + "a" * 4000 + "  ") == "a" * 4000


# ---------------------------------------------------------------------------
# next_action (data-model.md activities.next_action), declared str | None as lost_note


def test_next_action_is_trimmed():
    assert fields.next_action("  Send the offer ") == "Send the offer"


@pytest.mark.parametrize("value", EMPTY, ids=repr)
def test_empty_next_action_is_none(value):
    assert fields.next_action(value) is None


def test_next_action_255_is_accepted_and_256_refused():
    assert fields.next_action("a" * 255) == "a" * 255
    assert fields.next_action(" " + "神" * 255 + " ") == "神" * 255
    _refused(fields.next_action, "a" * 256, NEXT_ACTION_TOO_LONG)


# ---------------------------------------------------------------------------
# activity_date (data-model.md activities.activity_date; US1-5, FR-004)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("2000-01-01", date(2000, 1, 1)),
        ("2024-02-29", date(2024, 2, 29)),  # a leap day
        ("2026-12-20", date(2026, 12, 20)),
        ("2026-12-21", date(2026, 12, 21)),  # today
        (" 2026-12-20 ", date(2026, 12, 20)),
    ],
)
def test_date_accepted(value, expected):
    assert fields.activity_date(value) == expected


@pytest.mark.parametrize("value", EMPTY, ids=repr)
def test_date_is_required(value):
    _refused(fields.activity_date, value, DATE_REQUIRED)


@pytest.mark.parametrize("value", [*INVALID_DATES, *WRONG_TYPES], ids=repr)
def test_date_invalid(value):
    _refused(fields.activity_date, value, DATE_INVALID)


@pytest.mark.parametrize("value", ["2026-12-22", "2027-01-01", "2100-12-31"])
def test_date_in_the_future_is_refused(value):
    _refused(fields.activity_date, value, DATE_FUTURE)


def test_today_changes_at_midnight_in_japan(clock):
    clock.now = datetime(2026, 12, 24, 14, 59, 59, tzinfo=timezone.utc)  # 23:59:59 JST, Dec 24
    assert fields.activity_date("2026-12-24") == date(2026, 12, 24)
    _refused(fields.activity_date, "2026-12-25", DATE_FUTURE)

    clock.advance(seconds=1)  # 00:00 JST, Dec 25 (still Dec 24 in UTC)
    assert fields.activity_date("2026-12-25") == date(2026, 12, 25)
    assert fields.activity_date("2026-12-24") == date(2026, 12, 24)  # yesterday: still accepted
    _refused(fields.activity_date, "2026-12-26", DATE_FUTURE)


# ---------------------------------------------------------------------------
# due_date (data-model.md activities.due_date; FR-006)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("2000-01-01", date(2000, 1, 1)),
        ("2026-12-20", date(2026, 12, 20)),  # before today: allowed
        ("2026-12-22", date(2026, 12, 22)),  # in the future: allowed
        ("2100-12-31", date(2100, 12, 31)),
        (" 2026-12-28 ", date(2026, 12, 28)),
    ],
)
def test_due_date_accepted(value, expected):
    assert fields.due_date(value) == expected


@pytest.mark.parametrize("value", EMPTY, ids=repr)
def test_empty_due_date_is_none(value):
    # Whether it is needed (with a next action) is a rule with two fields: phase 2.
    assert fields.due_date(value) is None


@pytest.mark.parametrize("value", [*INVALID_DATES, *WRONG_TYPES], ids=repr)
def test_due_date_invalid(value):
    _refused(fields.due_date, value, DATE_INVALID)
