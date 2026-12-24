"""Lead field rules in app/schemas/fields.py (specs/004-leads data-model.md leads.*,
"Messages"; research.md §2; T011). Unit part, no database; phase 2 adds the API part (T020)
at the end of this file.

Every check accepts any JSON value: a wrong type (a number, true / false, a list, an object)
raises ValueError with the field's message, never another error, so it can never be a 500.
"""

import pytest
from sqlalchemy import func, select

from app.models import Lead
from app.schemas import fields

WRONG_TYPES = [5, 5.5, True, False, ["x"], {"a": 1}]

COMPANY_REQUIRED = "Company is required."
COMPANY_TOO_LONG = "Company must be at most 255 characters."
SOURCE_MESSAGE = "Choose a source from the list."
OPEN_STAGE_MESSAGE = "Choose an open stage."
ANY_STAGE_MESSAGE = "Choose a stage from the list."
NOTE_TOO_LONG = "Note must be at most 1,000 characters."

SOURCES = ["Website", "Referral", "Exhibition", "Phone call", "Email", "Other"]
REASONS = ["No need", "No budget", "No reply", "Wrong contact", "Duplicate", "Other"]


def _message(check, value):
    with pytest.raises(ValueError) as info:
        check(value)
    return str(info.value)


# ---------------------------------------------------------------------------
# company (data-model.md leads.company)


def test_company_is_trimmed():
    assert fields.company("  Kobe Steel Works ") == "Kobe Steel Works"


def test_company_is_kept_as_typed():
    # Like an Account name: no NFKC, case kept.
    assert fields.company("ｋｏｂｅ Steel") == "ｋｏｂｅ Steel"


@pytest.mark.parametrize("value", [None, "", "   ", "\u3000"])
def test_company_is_required(value):
    assert _message(fields.company, value) == COMPANY_REQUIRED


def test_company_255_is_accepted_and_256_refused():
    assert fields.company("a" * 255) == "a" * 255
    assert fields.company("神" * 255) == "神" * 255  # a Japanese character counts as 1
    assert _message(fields.company, "a" * 256) == COMPANY_TOO_LONG


def test_company_length_is_counted_after_trimming():
    assert fields.company("  " + "a" * 255 + "  ") == "a" * 255


@pytest.mark.parametrize("value", WRONG_TYPES)
def test_company_of_a_wrong_type_is_required(value):
    assert _message(fields.company, value) == COMPANY_REQUIRED


# ---------------------------------------------------------------------------
# lead_source (data-model.md leads.source)


@pytest.mark.parametrize("value", SOURCES)
def test_every_source_is_accepted(value):
    assert fields.lead_source(value) == value


def test_source_is_trimmed():
    assert fields.lead_source("  Phone call ") == "Phone call"


@pytest.mark.parametrize("value", [None, "", "   "])
def test_empty_source_is_none(value):
    assert fields.lead_source(value) is None


@pytest.mark.parametrize("value", ["website", "Fax", "Phone  call", "Exhibition!"])
def test_other_text_is_refused(value):
    assert _message(fields.lead_source, value) == SOURCE_MESSAGE


@pytest.mark.parametrize("value", WRONG_TYPES)
def test_source_of_a_wrong_type_is_refused(value):
    assert _message(fields.lead_source, value) == SOURCE_MESSAGE


# ---------------------------------------------------------------------------
# Stage checks (data-model.md leads.stage)


@pytest.mark.parametrize("value", ["New", "Contacted", "Qualified"])
def test_open_stages_are_accepted(value):
    assert fields.lead_open_stage(value) == value


@pytest.mark.parametrize(
    "value",
    ["Converted", "Not a fit", "new", " New", "Discovery", "Won", "", None, *WRONG_TYPES],
)
def test_other_values_are_not_an_open_stage(value):
    assert _message(fields.lead_open_stage, value) == OPEN_STAGE_MESSAGE


@pytest.mark.parametrize("value", ["New", "Contacted", "Qualified", "Converted", "Not a fit"])
def test_every_lead_stage_is_accepted_as_any_stage(value):
    assert fields.lead_any_stage(value) == value


@pytest.mark.parametrize(
    "value", ["Won", "Lost", "Discovery", "not a fit", "", None, *WRONG_TYPES]
)
def test_other_values_are_not_a_lead_stage(value):
    assert _message(fields.lead_any_stage, value) == ANY_STAGE_MESSAGE


def test_the_opportunity_stage_checks_are_unchanged():
    # The Lead lists are imported under other names: Opportunity stages still work as before.
    assert fields.open_stage("Discovery") == "Discovery"
    assert fields.any_stage("Won") == "Won"
    assert _message(fields.open_stage, "Contacted") == OPEN_STAGE_MESSAGE
    assert _message(fields.any_stage, "Not a fit") == ANY_STAGE_MESSAGE


# ---------------------------------------------------------------------------
# Not a fit reason and note (data-model.md leads.not_a_fit_reason, leads.not_a_fit_note)


@pytest.mark.parametrize("value", REASONS)
def test_every_reason_is_a_reason(value):
    assert fields.is_not_a_fit_reason(value) is True


@pytest.mark.parametrize(
    "value", ["Price", "no need", " No need", "", None, "Not a good fit", *WRONG_TYPES]
)
def test_other_values_are_not_a_reason(value):
    assert fields.is_not_a_fit_reason(value) is False


def test_note_1000_is_accepted_and_1001_refused():
    assert fields.lost_note("n" * 1000) == "n" * 1000
    assert _message(fields.lost_note, "n" * 1001) == NOTE_TOO_LONG


@pytest.mark.parametrize("value", [None, "", "   "])
def test_empty_note_is_none(value):
    assert fields.lost_note(value) is None


# ===========================================================================
# API part (phase 2, T020): create (36) and edit (38) through the API
# US1-3, US1-4, US1-5, US1-6, spec Edge Cases (trimming, lengths), wrong value types -> 422,
# unknown group -> 422. Every time comes from the `clock` fixture.

LAST_NAME_REQUIRED = "Last name is required."
EMAIL_OR_PHONE = "Enter an email or a phone number."
EMAIL_INVALID = "Enter a valid email address."
PHONE_INVALID = "Phone may contain only digits, spaces and + - ( )."


@pytest.fixture(autouse=True)
def _fixed_clock(request):
    # Only the API tests use the database; the unit tests above need no clock.
    if "client" in request.fixturenames:
        request.getfixturevalue("clock")


@pytest.fixture
def headers(make_user, auth_header):
    return auth_header(make_user())


def _body(**changes):
    body = {"last_name": "Tanaka", "company": "Kobe Steel Works", "email": "aiko@example.com"}
    body.update(changes)
    return {name: value for name, value in body.items() if value is not ...}


def _fields_of(response):
    assert response.status_code == 422, response.text
    error = response.json()["error"]
    assert error["code"] == "validation_error"
    return error["fields"]


def _count(db):
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    return db.scalar(select(func.count()).select_from(Lead))


def _saved(db, lead_id):
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    return db.get(Lead, lead_id)


def _patch(client, headers, lead, **body):
    body.setdefault("opened_stage", lead.stage)
    return client.patch(f"/api/leads/{lead.id}", json=body, headers=headers)


# ---------------------------------------------------------------------------
# US1-3: last name and company required


@pytest.mark.parametrize("value", [..., None, "", "   "], ids=["missing", "null", "empty", "spaces"])
def test_create_without_last_name(client, db, headers, value):
    response = client.post("/api/leads", json=_body(last_name=value), headers=headers)
    assert _fields_of(response) == {"last_name": LAST_NAME_REQUIRED}
    assert _count(db) == 0


@pytest.mark.parametrize("value", [..., None, "", "   "], ids=["missing", "null", "empty", "spaces"])
def test_create_without_company(client, db, headers, value):
    response = client.post("/api/leads", json=_body(company=value), headers=headers)
    assert _fields_of(response) == {"company": COMPANY_REQUIRED}
    assert _count(db) == 0


def test_create_without_both_shows_both(client, headers):
    response = client.post(
        "/api/leads", json={"email": "aiko@example.com"}, headers=headers
    )
    assert _fields_of(response) == {"last_name": LAST_NAME_REQUIRED, "company": COMPANY_REQUIRED}


@pytest.mark.parametrize("value", [None, "", "   "], ids=["null", "empty", "spaces"])
def test_edit_to_empty_last_name_or_company(client, db, headers, make_lead, value):
    lead = make_lead(last_name="Tanaka", company="Kobe")
    assert _fields_of(_patch(client, headers, lead, last_name=value)) == {
        "last_name": LAST_NAME_REQUIRED
    }
    assert _fields_of(_patch(client, headers, lead, company=value)) == {
        "company": COMPANY_REQUIRED
    }
    saved = _saved(db, lead.id)
    assert (saved.last_name, saved.company) == ("Tanaka", "Kobe")


# ---------------------------------------------------------------------------
# US1-4: an email or a phone number, next to both fields


@pytest.mark.parametrize(
    "contact",
    [
        {"email": ...},
        {"email": None, "phone": None},
        {"email": "  ", "phone": ""},
    ],
    ids=["missing", "null", "spaces"],
)
def test_create_without_email_and_phone(client, db, headers, contact):
    response = client.post("/api/leads", json=_body(**contact), headers=headers)
    assert _fields_of(response) == {"email": EMAIL_OR_PHONE, "phone": EMAIL_OR_PHONE}
    assert _count(db) == 0


def test_create_with_phone_only(client, headers):
    response = client.post(
        "/api/leads", json=_body(email=..., phone="078-123-4567"), headers=headers
    )
    assert response.status_code == 201, response.text
    assert (response.json()["email"], response.json()["phone"]) == (None, "078-123-4567")


def test_edit_uses_the_values_after_the_edit(client, db, headers, make_lead):
    lead = make_lead(email="aiko@example.com", phone=None)
    # Clearing the only one -> refused next to both fields.
    assert _fields_of(_patch(client, headers, lead, email="")) == {
        "email": EMAIL_OR_PHONE,
        "phone": EMAIL_OR_PHONE,
    }
    assert _saved(db, lead.id).email == "aiko@example.com"
    # Clearing the email while sending a phone -> saved.
    response = _patch(client, headers, lead, email=None, phone="078-1")
    assert response.status_code == 200, response.text
    assert (response.json()["email"], response.json()["phone"]) == (None, "078-1")
    # Clearing the phone too -> refused, nothing changed.
    assert _fields_of(_patch(client, headers, lead, phone="  ")) == {
        "email": EMAIL_OR_PHONE,
        "phone": EMAIL_OR_PHONE,
    }
    assert _saved(db, lead.id).phone == "078-1"


def test_edit_of_other_fields_keeps_a_saved_email(client, headers, make_lead):
    lead = make_lead(email="aiko@example.com", phone=None)
    response = _patch(client, headers, lead, job_title="Buyer")
    assert response.status_code == 200, response.text


def test_email_or_phone_is_reported_with_the_other_service_errors(
    client, headers, make_lead, make_user
):
    lead = make_lead(email="aiko@example.com", phone=None)
    inactive = make_user(is_active=False)
    assert _fields_of(_patch(client, headers, lead, email=None, owner_id=inactive.id)) == {
        "email": EMAIL_OR_PHONE,
        "phone": EMAIL_OR_PHONE,
        "owner_id": "Choose an active user as owner.",
    }


# ---------------------------------------------------------------------------
# US1-5: the 002 rules, full-width input, dashes


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("email", "not-an-email", EMAIL_INVALID),
        ("phone", "078-abc", PHONE_INVALID),
        ("first_name", "a" * 101, "First name must be at most 100 characters."),
        ("last_name", "a" * 101, "Last name must be at most 100 characters."),
        ("job_title", "a" * 101, "Job title must be at most 100 characters."),
        ("company", "a" * 256, COMPANY_TOO_LONG),
        ("email", "a" * 245 + "@example.com", "Email must be at most 254 characters."),
        ("phone", "1" * 41, "Phone must be at most 40 characters."),
        ("description", "d" * 4001, "Description must be at most 4,000 characters."),
        ("source", "Fax", SOURCE_MESSAGE),
    ],
)
def test_field_rules_on_create_and_edit(client, db, headers, make_lead, field, value, message):
    response = client.post("/api/leads", json=_body(**{field: value}), headers=headers)
    assert _fields_of(response) == {field: message}
    lead = make_lead()
    assert _fields_of(_patch(client, headers, lead, **{field: value})) == {field: message}
    assert _count(db) == 1  # only the Lead made by the test


def test_full_width_email_and_phone_are_converted(client, headers):
    response = client.post(
        "/api/leads",
        json=_body(email="ａｉｋｏ＠ｅｘａｍｐｌｅ．ｃｏｍ", phone="０７８ー１２３ー４５６７"),
        headers=headers,
    )
    assert response.status_code == 201, response.text
    assert response.json()["email"] == "aiko@example.com"
    assert response.json()["phone"] == "078-123-4567"


def test_dash_characters_in_phone_become_hyphens(client, headers):
    response = client.post(
        "/api/leads", json=_body(phone="078\u2212123\u2013456\u30fc7"), headers=headers
    )
    assert response.status_code == 201, response.text
    assert response.json()["phone"] == "078-123-456-7"


# ---------------------------------------------------------------------------
# US1-6: sources; spec Edge Cases: trimming and lengths


@pytest.mark.parametrize("value", SOURCES)
def test_every_source_is_saved(client, headers, value):
    response = client.post("/api/leads", json=_body(source=value), headers=headers)
    assert response.status_code == 201, response.text
    assert response.json()["source"] == value


def test_empty_source_clears_it_on_edit(client, headers, make_lead):
    lead = make_lead(source="Website")
    response = _patch(client, headers, lead, source="")
    assert response.status_code == 200, response.text
    assert response.json()["source"] is None


def test_text_fields_are_trimmed_and_empty_becomes_null(client, headers):
    response = client.post(
        "/api/leads",
        json={
            "first_name": "  ",
            "last_name": "  Tanaka ",
            "company": " Kobe Steel Works  ",
            "job_title": " Buyer ",
            "email": " aiko@example.com ",
            "phone": "   ",
            "source": " Referral ",
            "description": "  ",
        },
        headers=headers,
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert (body["first_name"], body["last_name"], body["company"]) == (
        None,
        "Tanaka",
        "Kobe Steel Works",
    )
    assert (body["job_title"], body["email"], body["phone"]) == (
        "Buyer",
        "aiko@example.com",
        None,
    )
    assert (body["source"], body["description"]) == ("Referral", None)


def test_every_field_at_its_maximum_is_saved(client, db, headers):
    values = {
        "first_name": "f" * 100,
        "last_name": "l" * 100,
        "company": "c" * 255,
        "job_title": "j" * 100,
        "email": "a" * 64 + "@" + ("b" * 60 + ".") * 3 + "c" * 5,
        "phone": "1" * 40,
        "description": "d" * 4000,
    }
    assert len(values["email"]) <= 254
    response = client.post("/api/leads", json=values, headers=headers)
    assert response.status_code == 201, response.text
    saved = _saved(db, response.json()["id"])
    for name, value in values.items():
        assert getattr(saved, name) == value


# ---------------------------------------------------------------------------
# Wrong value types: 422, never 500


@pytest.mark.parametrize("value", [5, 5.5, True, ["x"], {"a": 1}], ids=str)
@pytest.mark.parametrize(
    "field",
    ["first_name", "last_name", "company", "job_title", "email", "phone", "source", "description"],
)
def test_wrong_value_types_on_create_are_422(client, db, headers, field, value):
    response = client.post("/api/leads", json=_body(**{field: value}), headers=headers)
    assert response.status_code == 422, response.text
    assert field in response.json()["error"]["fields"]
    assert _count(db) == 0


@pytest.mark.parametrize("value", [5, 5.5, True, ["x"], {"a": 1}], ids=str)
@pytest.mark.parametrize(
    "field",
    [
        "first_name",
        "last_name",
        "company",
        "job_title",
        "email",
        "phone",
        "source",
        "description",
        "stage",
        "opened_stage",
        "owner_id",
        "not_a_fit_note",
    ],
)
def test_wrong_value_types_on_edit_are_422(client, headers, make_lead, field, value):
    lead = make_lead(stage="New")
    response = _patch(client, headers, lead, **{field: value})
    assert response.status_code == 422, response.text
    assert field in response.json()["error"]["fields"]


@pytest.mark.parametrize("value", [5, True, ["x"], {"a": 1}, "Maybe"], ids=str)
def test_wrong_reason_type_on_a_not_a_fit_lead_is_422(client, headers, make_lead, value):
    lead = make_lead(stage="Not a fit", not_a_fit_reason="No need")
    response = _patch(client, headers, lead, not_a_fit_reason=value)
    assert _fields_of(response) == {"not_a_fit_reason": "Choose a reason."}


def test_a_body_that_is_not_an_object_is_422(client, headers, make_lead):
    assert client.post("/api/leads", json=["x"], headers=headers).status_code == 422
    lead = make_lead()
    assert client.patch(f"/api/leads/{lead.id}", json="x", headers=headers).status_code == 422


# ---------------------------------------------------------------------------
# Unknown group -> 422 (API only, research.md §2)


@pytest.mark.parametrize("group", ["", "Open", "closed", "board"])
def test_unknown_group_is_422(client, headers, group):
    response = client.get(f"/api/leads?group={group}", headers=headers)
    assert _fields_of(response) == {"group": "Choose a group from the list."}
