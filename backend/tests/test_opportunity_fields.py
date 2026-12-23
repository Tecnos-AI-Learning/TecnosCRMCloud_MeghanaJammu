"""Opportunity field rules (003 US1-3..US1-7, FR-008, FR-009, FR-010, FR-011, FR-017; spec
Edge Cases "Amount input in detail" and lengths; data-model.md "Messages"; research.md §2,
§4, §6).

Unit part (phase 1, T015): calls on app/schemas/fields.py, no HTTP. API part (phase 2, T019):
every field error as a 422 next to its field, on POST and PATCH, nothing saved.
"""

from datetime import date

import pytest
from sqlalchemy import func, select

from app.models import LOST_REASONS, Opportunity
from app.schemas import fields

AMOUNT_FORMAT = "Amount must be a whole number of yen, 0 or more."
AMOUNT_MAX = "Amount must be at most 999,999,999,999 yen."
DATE_REQUIRED = "Expected close date is required."
DATE_INVALID = "Enter a valid date."
OPEN_STAGE = "Choose an open stage."
ANY_STAGE = "Choose a stage from the list."
NAME_REQUIRED = "Opportunity name is required."
ACCOUNT = "Choose an Account from the list."


def _refused(check, value, message):
    with pytest.raises(ValueError) as exc:
        check(value)
    assert str(exc.value) == message


# ---------------------------------------------------------------------------
# Amount (research.md §4)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (1200000, 1200000),  # JSON whole number, kept as is
        (0, 0),
        ("1200000", 1200000),
        ("１２０００００", 1200000),  # full-width digits
        ("1,200,000", 1200000),
        ("１，２００，０００", 1200000),  # full-width digits and comma
        ("007", 7),  # leading zeros allowed
        (" 500 ", 500),  # spaces at the start and end ignored
        ("0", 0),
        ("000", 0),
        ("999,999,999,999", 999_999_999_999),
        (999_999_999_999, 999_999_999_999),
        ("999999999999", 999_999_999_999),
        ("0001000000000", 1_000_000_000),  # 13 characters, but only 10 digits after the zeros
    ],
)
def test_amount_accepted(value, expected):
    result = fields.amount(value)
    assert result == expected
    assert type(result) is int


@pytest.mark.parametrize("value", [None, "", "   ", "　"])
def test_amount_empty_is_none(value):
    assert fields.amount(value) is None


@pytest.mark.parametrize(
    "value",
    [
        True,
        False,
        5.5,
        5.0,  # a JSON float, even a whole one
        [1200000],
        [],
        {"amount": 5},
        {},
        -5,
        "-5",
        "1,5",
        "12,00",
        "1,,000",
        ",100",
        "100,",
        "1.5",
        "¥100",
        "￥100",  # full-width yen sign (NFKC turns it into "¥")
        "100円",
        "1e6",
        "12 000",
        "abc",
        "٣",  # a digit of another script: not 0-9
    ],
    ids=repr,
)
def test_amount_refused_as_not_a_whole_number(value):
    _refused(fields.amount, value, AMOUNT_FORMAT)


@pytest.mark.parametrize(
    "value",
    [
        1_000_000_000_000,
        "1000000000000",
        "1,000,000,000,000",
        "9" * 5000,  # a very long number: decided on the text, no crash (research.md §4)
        "1" + "0" * 5000,
        10**100,
    ],
    ids=["json-1e12", "text-1e12", "grouped-1e12", "5000-nines", "5001-digits", "json-1e100"],
)
def test_amount_above_the_limit(value):
    _refused(fields.amount, value, AMOUNT_MAX)


# ---------------------------------------------------------------------------
# Expected close date (research.md §6)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("2026-12-25", date(2026, 12, 25)),
        ("2000-01-01", date(2000, 1, 1)),
        ("2100-12-31", date(2100, 12, 31)),
        ("2028-02-29", date(2028, 2, 29)),  # a leap day
    ],
)
def test_date_accepted(value, expected):
    assert fields.expected_close_date(value) == expected


@pytest.mark.parametrize("value", [None, "", "   "], ids=repr)
def test_date_empty_is_required(value):
    _refused(fields.expected_close_date, value, DATE_REQUIRED)


@pytest.mark.parametrize(
    "value",
    [
        "2026-02-30",  # does not exist
        "2027-02-29",  # not a leap year
        "0026-12-25",  # the typing mistake of the spec
        "1999-12-31",
        "2101-01-01",
        "25/12/2026",
        "2026/12/25",
        "2026-12-25T00:00:00",
        "2026-1-5",
        "２０２６-１２-２５",  # full-width digits: not YYYY-MM-DD
        "tomorrow",
        20261225,
        1766620800,  # a number of seconds, which Pydantic's own date parsing would accept
        True,
        False,
        ["2026-12-25"],
        {"date": "2026-12-25"},
        2026.5,
    ],
    ids=repr,
)
def test_date_invalid(value):
    _refused(fields.expected_close_date, value, DATE_INVALID)


# ---------------------------------------------------------------------------
# Stages


@pytest.mark.parametrize("value", ["New", "Discovery", "Proposal", "Negotiation"])
def test_open_stage_accepted(value):
    assert fields.open_stage(value) == value


@pytest.mark.parametrize(
    "value",
    ["Won", "Lost", "Closed", "new", " New", "", None, 5, True, ["New"], {"stage": "New"}],
    ids=repr,
)
def test_open_stage_refused(value):
    _refused(fields.open_stage, value, OPEN_STAGE)


@pytest.mark.parametrize(
    "value", ["New", "Discovery", "Proposal", "Negotiation", "Won", "Lost"]
)
def test_any_stage_accepted(value):
    assert fields.any_stage(value) == value


@pytest.mark.parametrize(
    "value", ["Closed", "won", "", None, 5, True, ["Won"], {"stage": "Won"}], ids=repr
)
def test_any_stage_refused(value):
    _refused(fields.any_stage, value, ANY_STAGE)


# ---------------------------------------------------------------------------
# Name and lengths


def test_name_is_trimmed():
    assert fields.opportunity_name("  Kobe Steel renewal  ") == "Kobe Steel renewal"


@pytest.mark.parametrize("value", ["", "   ", None], ids=repr)
def test_name_empty_is_required(value):
    _refused(fields.opportunity_name, value, NAME_REQUIRED)


def test_name_at_the_limit_is_accepted():
    assert fields.opportunity_name("a" * 255) == "a" * 255


def test_name_one_over_the_limit_is_refused():
    _refused(
        fields.opportunity_name, "a" * 256, "Opportunity name must be at most 255 characters."
    )


def test_note_at_the_limit_is_accepted():
    assert fields.lost_note("a" * 1000) == "a" * 1000


def test_note_one_over_the_limit_is_refused():
    _refused(fields.lost_note, "a" * 1001, "Note must be at most 1,000 characters.")


@pytest.mark.parametrize("value", [None, "", "   "], ids=repr)
def test_note_empty_is_none(value):
    assert fields.lost_note(value) is None


def test_note_is_trimmed():
    assert fields.lost_note("  too expensive  ") == "too expensive"


def test_description_at_the_limit_is_accepted():
    assert fields.description("a" * 4000) == "a" * 4000


def test_description_one_over_the_limit_is_refused():
    _refused(fields.description, "a" * 4001, "Description must be at most 4,000 characters.")


# ---------------------------------------------------------------------------
# Account id: a JSON whole number only


@pytest.mark.parametrize("value", [1, 5, 2_147_483_647])
def test_account_id_accepted(value):
    assert fields.account_id(value) == value


@pytest.mark.parametrize(
    "value",
    [True, False, "5", 5.0, None, 0, -1, 2_147_483_648, 10**30, [5], {"id": 5}],
    ids=repr,
)
def test_account_id_refused(value):
    _refused(fields.account_id, value, ACCOUNT)


# ---------------------------------------------------------------------------
# Lost reason and currency helpers (they answer yes / no; the services give the message)


@pytest.mark.parametrize("value", LOST_REASONS)
def test_every_lost_reason_is_accepted(value):
    assert fields.is_lost_reason(value) is True


@pytest.mark.parametrize("value", ["Unknown", "price", "", None], ids=repr)
def test_unknown_lost_reason(value):
    assert fields.is_lost_reason(value) is False


def test_currency_jpy_only():
    assert fields.check_currency("JPY") is True
    for value in ["USD", "jpy", " JPY", "", None]:
        assert fields.check_currency(value) is False


# ---------------------------------------------------------------------------
# Wrong value types never crash: a number, true, a list and an object (Part 2 B; research.md
# §2). Each check raises ValueError with its field's message, never another exception; the
# two helpers answer False.

WRONG_TYPES = [5, True, ["a"], {"a": 1}]
WRONG_TYPE_IDS = ["number", "true", "list", "object"]

CHECKS_AND_MESSAGES = [
    (fields.opportunity_name, NAME_REQUIRED),
    (fields.amount, AMOUNT_FORMAT),
    (fields.expected_close_date, DATE_INVALID),
    (fields.open_stage, OPEN_STAGE),
    (fields.any_stage, ANY_STAGE),
    (fields.account_id, ACCOUNT),
]


@pytest.mark.parametrize("value", WRONG_TYPES, ids=WRONG_TYPE_IDS)
@pytest.mark.parametrize(
    ("check", "message"), CHECKS_AND_MESSAGES, ids=[c.__name__ for c, _ in CHECKS_AND_MESSAGES]
)
def test_wrong_type_gives_the_field_message(check, message, value):
    if check is fields.amount and type(value) is int:
        # 5 is a valid amount; a whole number of the wrong kind for an amount is a float
        assert check(value) == 5
        value = 5.5
    if check is fields.account_id and type(value) is int:
        assert check(value) == 5  # 5 is a valid Account id; use a number of the wrong kind
        value = 5.0
    _refused(check, value, message)


def test_name_sent_as_a_number_or_an_empty_list():
    _refused(fields.opportunity_name, 5, NAME_REQUIRED)
    _refused(fields.opportunity_name, [], NAME_REQUIRED)
    _refused(fields.opportunity_name, {}, NAME_REQUIRED)


@pytest.mark.parametrize("value", [*WRONG_TYPES, [], {}], ids=[*WRONG_TYPE_IDS, "[]", "{}"])
@pytest.mark.parametrize("helper", [fields.is_lost_reason, fields.check_currency])
def test_helpers_answer_false_for_wrong_types(helper, value):
    assert helper(value) is False


# ===========================================================================
# API part (phase 2, T019): on POST and PATCH every field error comes back as 422
# validation_error with the field key and the exact message, and nothing is saved.

CURRENCY = "JPY is the only currency available."
REQUIRED = "This field is required."
DESCRIPTION_MAX = "Description must be at most 4,000 characters."


@pytest.fixture
def headers(make_user, auth_header):
    return auth_header(make_user())


def _only_field_error(response, field, message):
    assert response.status_code == 422, response.text
    body = response.json()["error"]
    assert body["code"] == "validation_error"
    assert body["fields"][field] == message


# Errors for both POST and PATCH: (field, value sent, field with the error, message).
FIELD_ERRORS = [
    ("name", "", "name", NAME_REQUIRED),
    ("name", "   ", "name", NAME_REQUIRED),
    ("name", None, "name", NAME_REQUIRED),
    ("name", "a" * 256, "name", "Opportunity name must be at most 255 characters."),
    ("account_id", None, "account_id", ACCOUNT),
    ("account_id", "5", "account_id", ACCOUNT),
    ("account_id", True, "account_id", ACCOUNT),
    ("account_id", 999999, "account_id", ACCOUNT),  # unknown (checked by the service)
    ("stage", "Won", "stage", OPEN_STAGE),
    ("stage", "Lost", "stage", OPEN_STAGE),
    ("stage", "Closed", "stage", OPEN_STAGE),
    ("stage", None, "stage", OPEN_STAGE),
    ("expected_close_date", "", "expected_close_date", DATE_REQUIRED),
    ("expected_close_date", "2026-02-30", "expected_close_date", DATE_INVALID),
    ("expected_close_date", "0026-12-25", "expected_close_date", DATE_INVALID),
    ("expected_close_date", "2101-01-01", "expected_close_date", DATE_INVALID),
    ("amount", "1,5", "amount", AMOUNT_FORMAT),
    ("amount", "¥100", "amount", AMOUNT_FORMAT),
    ("amount", -5, "amount", AMOUNT_FORMAT),
    ("amount", 1.5, "amount", AMOUNT_FORMAT),
    ("amount", "1000000000000", "amount", AMOUNT_MAX),
    ("currency_code", "USD", "amount", CURRENCY),  # the currency error is shown at amount
    ("currency_code", None, "amount", CURRENCY),
    ("description", "a" * 4001, "description", DESCRIPTION_MAX),
]
each_field_error = pytest.mark.parametrize(
    ("field", "value", "error_field", "message"),
    FIELD_ERRORS,
    ids=[f"{field}={value!r:.20}" for field, value, _, _ in FIELD_ERRORS],
)

# Missing on create only (a PATCH changes only the fields sent).
MISSING_ON_CREATE = [
    ("name", NAME_REQUIRED),
    ("account_id", ACCOUNT),
    ("expected_close_date", DATE_REQUIRED),
]


@each_field_error
def test_create_field_error(
    client, db, headers, make_account, field, value, error_field, message
):
    body = {
        "name": "Kobe Steel renewal",
        "account_id": make_account().id,
        "expected_close_date": "2027-01-20",
        field: value,
    }
    response = client.post("/api/opportunities", json=body, headers=headers)
    _only_field_error(response, error_field, message)
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    assert db.scalar(select(func.count()).select_from(Opportunity)) == 0


@pytest.mark.parametrize(("field", "message"), MISSING_ON_CREATE)
def test_create_missing_required_field(client, db, headers, make_account, field, message):
    body = {
        "name": "Kobe Steel renewal",
        "account_id": make_account().id,
        "expected_close_date": "2027-01-20",
    }
    del body[field]
    response = client.post("/api/opportunities", json=body, headers=headers)
    _only_field_error(response, field, message)
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    assert db.scalar(select(func.count()).select_from(Opportunity)) == 0


def test_create_reports_every_field_error_together(client, headers):
    response = client.post(
        "/api/opportunities",
        json={"name": "", "amount": "abc", "expected_close_date": "tomorrow"},
        headers=headers,
    )
    assert response.status_code == 422
    assert response.json()["error"]["fields"] == {
        "name": NAME_REQUIRED,
        "account_id": ACCOUNT,
        "amount": AMOUNT_FORMAT,
        "expected_close_date": DATE_INVALID,
    }


@each_field_error
def test_edit_field_error(
    client, db, headers, make_opportunity, field, value, error_field, message
):
    opportunity = make_opportunity(name="Kept", amount=100, description="Kept")
    before = (opportunity.name, opportunity.account_id, opportunity.stage, opportunity.amount)
    response = client.patch(
        f"/api/opportunities/{opportunity.id}",
        json={"opened_stage": "New", "name": "Changed", field: value},
        headers=headers,
    )
    _only_field_error(response, error_field, message)
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    saved = db.get(Opportunity, opportunity.id)
    assert (saved.name, saved.account_id, saved.stage, saved.amount) == before
    assert saved.description == "Kept"


def test_edit_without_opened_stage(client, headers, make_opportunity):
    opportunity = make_opportunity()
    response = client.patch(
        f"/api/opportunities/{opportunity.id}", json={"name": "Changed"}, headers=headers
    )
    _only_field_error(response, "opened_stage", REQUIRED)


@pytest.mark.parametrize("value", ["Closed", None, "won", 5])
def test_edit_with_an_unknown_opened_stage(client, headers, make_opportunity, value):
    opportunity = make_opportunity()
    response = client.patch(
        f"/api/opportunities/{opportunity.id}", json={"opened_stage": value}, headers=headers
    )
    _only_field_error(response, "opened_stage", ANY_STAGE)
