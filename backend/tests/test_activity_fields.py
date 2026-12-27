"""Activity field rules in app/schemas/fields.py (specs/009-activities US1-4, US1-5, spec Edge
Cases "trimming", "lengths", "date limits", "today"; data-model.md "Messages"; research.md §5).

Unit part (phase 1, T006): the rules that need one value, no database. API part (phase 2, T016) at
the end of this file, with the rules that need two fields and the choice of the record.
"Today" always comes from the `clock` fixture (2026-12-21, 18:00 in Japan), never from the PC.
"""

from datetime import date, datetime, timezone

import pytest
from sqlalchemy import func, select

from app.models import Activity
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


# ---------------------------------------------------------------------------
# API part (T016): POST /api/activities (47), and the ids of 46 and 48

RECORD = "Choose one Account or one Opportunity."
DUE_DATE_REQUIRED = "Enter a due date for the next action."
NEXT_ACTION_REQUIRED = "Enter the next action."
DUE_DATE_TOO_EARLY = "Due date cannot be before the date of the Activity."
NOT_FOUND = {"error": {"code": "not_found", "message": "The requested item was not found."}}

# No existing ids: around the limits of MySQL's INT and BIGINT, and far above them.
NO_ID = [0, -1, 2**31 - 1, 2**31, 2**63 - 1, 2**63, 2**64, 10**30, 10**400, -(2**63) - 1]


def _short(value):
    return repr(value) if len(repr(value)) < 40 else "a very long number"


@pytest.fixture
def headers(make_user, auth_header):
    return auth_header(make_user())


@pytest.fixture
def post(client, headers, make_account):
    """post(**changes): log on an Account with these changes; a value `...` leaves it out."""
    account_id = make_account().id

    def _post(**changes):
        body = {"account_id": account_id, "type": "Call", "activity_date": "2026-12-21",
                "text": "Called.", **changes}
        return client.post(
            "/api/activities", headers=headers,
            json={name: value for name, value in body.items() if value is not ...},
        )

    return _post


def _assert_fields(db, response, expected):
    assert response.status_code == 422, response.text
    assert response.json() == {
        "error": {"code": "validation_error", "message": "Some fields are not valid.",
                  "fields": expected}
    }
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    assert db.scalar(select(func.count()).select_from(Activity)) == 0


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("type", ..., TYPE),
        ("type", None, TYPE),
        ("type", "Meeting", TYPE),
        ("type", 5, TYPE),
        ("text", ..., TEXT_REQUIRED),
        ("text", "  \n ", TEXT_REQUIRED),
        ("text", ["x"], TEXT_REQUIRED),
        ("text", "a" * 4001, TEXT_TOO_LONG),
        ("activity_date", ..., DATE_REQUIRED),
        ("activity_date", "", DATE_REQUIRED),
        ("activity_date", "2026-02-30", DATE_INVALID),
        ("activity_date", 1766620800, DATE_INVALID),
        ("activity_date", "2026-12-22", DATE_FUTURE),
        ("next_action", "a" * 256, NEXT_ACTION_TOO_LONG),
        ("due_date", "28/12/2026", DATE_INVALID),
        ("due_date", True, DATE_INVALID),
    ],
    ids=lambda value: repr(value)[:25],
)
def test_api_wrong_value(db, post, field, value, message):
    """US1-4, US1-5."""
    _assert_fields(db, post(**{field: value}), {field: message})


@pytest.mark.parametrize("value", [5, True, ["x"], {"a": 1}], ids=repr)
def test_api_next_action_of_a_wrong_type(db, post, value):
    response = post(next_action=value, due_date="2026-12-28")
    assert response.status_code == 422, response.text
    assert set(response.json()["error"]["fields"]) == {"next_action"}


def test_api_all_wrong_values_at_once(db, post):
    _assert_fields(
        db, post(account_id=..., type="x", text="", activity_date="x", due_date="x"),
        {"record": RECORD, "type": TYPE, "text": TEXT_REQUIRED, "activity_date": DATE_INVALID,
         "due_date": DATE_INVALID},
    )


@pytest.mark.parametrize(
    ("fields_sent", "expected"),
    [
        ({"next_action": "Send"}, {"due_date": DUE_DATE_REQUIRED}),
        ({"next_action": "Send", "due_date": ""}, {"due_date": DUE_DATE_REQUIRED}),
        ({"due_date": "2026-12-28"}, {"next_action": NEXT_ACTION_REQUIRED}),
        ({"due_date": "2026-12-28", "next_action": "  "}, {"next_action": NEXT_ACTION_REQUIRED}),
        ({"next_action": "Send", "due_date": "2026-12-20"}, {"due_date": DUE_DATE_TOO_EARLY}),
        ({"due_date": "2026-12-20"},
         {"next_action": NEXT_ACTION_REQUIRED, "due_date": DUE_DATE_TOO_EARLY}),
    ],
)
def test_api_rules_with_two_fields(db, post, fields_sent, expected):
    """US1-6, US1-7."""
    _assert_fields(db, post(**fields_sent), expected)


@pytest.mark.parametrize(
    ("activity_date", "due_date"),
    [("2026-12-21", "2026-12-21"), ("2026-12-01", "2026-12-05"), ("2026-12-21", "2100-12-31")],
)
def test_api_due_date_from_the_date_of_the_activity_on(post, activity_date, due_date):
    """The same day is allowed, and a due date that is already in the past."""
    response = post(activity_date=activity_date, next_action="Send", due_date=due_date)
    assert response.status_code == 201, response.text
    assert response.json()["due_date"] == due_date


@pytest.mark.parametrize("empty", [None, "", "  "], ids=repr)
def test_api_empty_next_action_and_due_date(post, empty):
    response = post(next_action=empty, due_date=empty)
    assert response.status_code == 201, response.text
    assert (response.json()["next_action"], response.json()["due_date"]) == (None, None)


# The choice of the record (US4-2)


def test_api_neither_or_both_records(db, post, make_opportunity):
    _assert_fields(db, post(account_id=...), {"record": RECORD})
    _assert_fields(db, post(account_id=None, opportunity_id=None), {"record": RECORD})
    _assert_fields(db, post(opportunity_id=make_opportunity().id), {"record": RECORD})
    _assert_fields(db, post(opportunity_id="x"), {"record": RECORD})


def test_api_null_for_the_other_record_is_fine(post):
    assert post(opportunity_id=None).status_code == 201


@pytest.mark.parametrize("name", ["account_id", "opportunity_id"])
@pytest.mark.parametrize("value", ["1", "", "x", 1.0, 1.5, True, False, [1], {"id": 1}], ids=repr)
def test_api_record_id_of_a_wrong_type(db, post, name, value):
    changes = {"account_id": ..., name: value}
    _assert_fields(db, post(**changes), {"record": RECORD})


@pytest.mark.parametrize("name", ["account_id", "opportunity_id"])
@pytest.mark.parametrize("value", NO_ID, ids=_short)
def test_a_number_that_is_no_id_is_not_found(client, headers, post, make_activity, name, value):
    """However large: 404 and never a 500, for 46, 47 and 48."""
    make_activity()
    for response in (
        post(**{"account_id": ..., name: value}),
        client.get(f"/api/activities?{name}={value}", headers=headers),
        client.delete(f"/api/activities/{value}", headers=headers),
    ):
        assert (response.status_code, response.json()) == (404, NOT_FOUND)


def test_46_needs_exactly_one_parameter(db, client, headers, make_account, make_opportunity):
    both = f"?account_id={make_account().id}&opportunity_id={make_opportunity().id}"
    for query in ("", both):
        response = client.get(f"/api/activities{query}", headers=headers)
        _assert_fields(db, response, {"record": RECORD})


@pytest.mark.parametrize("name", ["account_id", "opportunity_id"])
@pytest.mark.parametrize("value", ["x", "", "1.5"], ids=repr)
def test_46_parameter_of_a_wrong_type(client, headers, name, value):
    response = client.get(f"/api/activities?{name}={value}", headers=headers)
    assert response.status_code == 422, response.text
    assert response.json()["error"]["code"] == "validation_error"
    assert set(response.json()["error"]["fields"]) == {name}


def test_48_id_of_a_wrong_type(client, headers):
    assert client.delete("/api/activities/x", headers=headers).status_code == 422
