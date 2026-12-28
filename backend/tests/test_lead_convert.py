"""Lead Convert: the Convert page's data (42), its Contact part (43) and the conversion (44)
(specs/004-leads: spec US2-1..US2-11, US2-17, US2-19, FR-011..FR-018, Edge Cases;
contracts/api.md endpoints 42-44, "44 convert", "Order of checks"; research.md §4, §6).
Phase 4 (T050).

Permissions (refuse, hide, spy) are in test_lead_permissions.py, changes at the same moment
and the 1213 / 1205 answers in test_lead_concurrency.py. Every time comes from the `clock`
fixture.
"""

from datetime import date, datetime, timezone
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.models import Account, Contact, Lead, Opportunity
from app.services import account_service, contact_service, lead_convert, opportunity_service

VALIDATION = "validation_error"
ACCOUNT_FROM_LIST = "Choose an Account from the list."
CONTACT_FROM_LIST = "Choose a Contact from the list."
NOT_FOUND = {"error": {"code": "not_found", "message": "The requested item was not found."}}
ALREADY_CONVERTED = {
    "error": {"code": "lead_already_converted", "message": "This Lead has already been converted."}
}
REOPEN_FIRST = {
    "error": {
        "code": "lead_reopen_before_convert",
        "message": "Reopen this Lead before converting it.",
    }
}
INTERNAL_ERROR = {
    "error": {"code": "internal_error", "message": "Something went wrong, please try again."}
}
CONVERTED_AT = "2026-12-21T09:00:00Z"  # the clock fixture's time

OPPORTUNITY = {"name": "Kobe renewal", "expected_close_date": "2027-02-15", "amount": "1,200,000"}
NEW_NEW = {"account_choice": "new", "contact_choice": "new", "opportunity": OPPORTUNITY}


@pytest.fixture(autouse=True)
def _fixed_clock(clock):
    return clock


@pytest.fixture
def me(make_user):
    return make_user(full_name="Aiko Sato")


@pytest.fixture
def headers(me, auth_header):
    return auth_header(me)


@pytest.fixture
def lead_owner(make_user):
    return make_user(full_name="Ken Mori")


@pytest.fixture
def lead(make_lead, lead_owner):
    return make_lead(
        owner=lead_owner,
        first_name="Aiko",
        last_name="Tanaka",
        company="Kobe Steel Works",
        job_title="Buyer",
        email="aiko@example.com",
        phone="078-123-4567",
        source="Exhibition",
        description="Met at the Osaka fair.",
        stage="Qualified",
    )


@pytest.fixture
def quiet_client(client):
    """A client that answers a server error with the standard 500 instead of raising it in
    the test (the get_db override of `client` stays in place)."""
    from app.main import app

    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client


def _convert(client, headers, lead_id, body=None):
    return client.post(
        f"/api/leads/{lead_id}/convert", json=NEW_NEW if body is None else body, headers=headers
    )


def _counts(db):
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    return tuple(
        db.scalar(select(func.count()).select_from(model))
        for model in (Account, Contact, Opportunity)
    )


def _saved_lead(db, lead_id):
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    return db.get(Lead, lead_id)


def _assert_lead_unchanged(db, lead_id, stage="Qualified"):
    saved = _saved_lead(db, lead_id)
    assert saved.stage == stage
    assert saved.converted_at is None
    assert saved.converted_by_id is None
    assert (
        saved.converted_account_id,
        saved.converted_contact_id,
        saved.converted_opportunity_id,
    ) == (None, None, None)


def _fields(response):
    assert response.status_code == 422, response.text
    body = response.json()["error"]
    assert body["code"] == VALIDATION
    return body["fields"]


# ===========================================================================
# 42: the Convert page's data (US2-1..US2-3, FR-012)


def test_42_gives_the_lead_matches_accounts_and_hidden_account(
    client, headers, lead, make_account, make_user
):
    owner = make_user(full_name="Yui Ito")
    exact = make_account(owner=owner, name="Kobe Steel Works", city="Kobe")
    wide = make_account(owner=owner, name="ｋｏｂｅ steel  WORKS")  # full-width, case, spaces
    other = make_account(owner=owner, name="Akashi Trading")
    longer = make_account(owner=owner, name="Kobe Steel Works Japan")  # not the same name

    response = client.get(f"/api/leads/{lead.id}/convert", headers=headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["lead"] == client.get(f"/api/leads/{lead.id}", headers=headers).json()
    # By name in the database's order (its collation puts the double space before "W").
    assert body["account_matches"] == [
        {"id": wide.id, "name": "ｋｏｂｅ steel  WORKS", "city": None,
         "owner": {"id": owner.id, "full_name": "Yui Ito"}},
        {"id": exact.id, "name": "Kobe Steel Works", "city": "Kobe",
         "owner": {"id": owner.id, "full_name": "Yui Ito"}},
    ]
    assert body["accounts"] == [
        {"id": other.id, "name": "Akashi Trading"},
        {"id": wide.id, "name": "ｋｏｂｅ steel  WORKS"},
        {"id": exact.id, "name": "Kobe Steel Works"},
        {"id": longer.id, "name": "Kobe Steel Works Japan"},
    ]
    assert body["hidden_account"] is False


def test_42_without_accounts_offers_nothing_to_choose(client, headers, lead):
    """No visible Account: no "Use existing" on the page (FR-012)."""
    body = client.get(f"/api/leads/{lead.id}/convert", headers=headers).json()
    assert (body["account_matches"], body["accounts"], body["hidden_account"]) == ([], [], False)


# ===========================================================================
# 43: the Contact part (US2-4, US2-5, FR-013)


def _part(client, headers, lead_id, account_id=None):
    path = f"/api/leads/{lead_id}/convert/contacts"
    if account_id is not None:
        path += f"?account_id={account_id}"
    response = client.get(path, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def test_43_lists_the_accounts_contacts_matches_first(
    client, headers, lead, make_account, make_contact
):
    account = make_account(name="Kobe Steel Works")
    by_email = make_contact(account=account, last_name="Yamada", email="AIKO@example.com")
    by_name = make_contact(account=account, first_name="aiko", last_name="TANAKA")
    other = make_contact(account=account, first_name="Ken", last_name="Abe")
    no_first = make_contact(account=account, last_name="Tanaka")  # empty first name: no match

    body = _part(client, headers, lead.id, account.id)
    assert body["contacts"] == [
        {"id": by_name.id, "first_name": "aiko", "last_name": "TANAKA",
         "email": None, "is_match": True},
        {"id": by_email.id, "first_name": None, "last_name": "Yamada",
         "email": "AIKO@example.com", "is_match": True},
        {"id": other.id, "first_name": "Ken", "last_name": "Abe",
         "email": None, "is_match": False},
        {"id": no_first.id, "first_name": None, "last_name": "Tanaka",
         "email": None, "is_match": False},
    ]
    assert body["email_elsewhere"] == []


def test_43_empty_first_name_matches_only_an_empty_one(
    client, headers, make_lead, make_account, make_contact
):
    lead = make_lead(first_name=None, last_name="Tanaka", email=None, phone="078-1")
    account = make_account()
    no_first = make_contact(account=account, last_name="Tanaka")
    with_first = make_contact(account=account, first_name="Aiko", last_name="Tanaka")

    body = _part(client, headers, lead.id, account.id)
    assert [(c["id"], c["is_match"]) for c in body["contacts"]] == [
        (no_first.id, True),
        (with_first.id, False),
    ]


def test_43_email_elsewhere_shows_other_contacts_with_the_leads_email(
    client, headers, lead, make_account, make_contact
):
    chosen = make_account(name="Chosen")
    elsewhere_account = make_account(name="Elsewhere")
    in_chosen = make_contact(account=chosen, last_name="Mori", email="aiko@example.com")
    in_other = make_contact(account=elsewhere_account, last_name="Ito", email="Aiko@Example.com")
    without_account = make_contact(last_name="Ota", email="aiko@example.com")
    make_contact(account=elsewhere_account, last_name="Tanaka", first_name="Aiko")  # name only

    body = _part(client, headers, lead.id, chosen.id)
    assert [c["id"] for c in body["contacts"]] == [in_chosen.id]
    assert body["email_elsewhere"] == [
        {"id": in_other.id, "first_name": None, "last_name": "Ito", "email": "Aiko@Example.com",
         "account": {"id": elsewhere_account.id, "name": "Elsewhere"}},
        {"id": without_account.id, "first_name": None, "last_name": "Ota",
         "email": "aiko@example.com", "account": None},
    ]

    # A new Account (no account_id): every visible Contact with the Lead's email.
    body = _part(client, headers, lead.id)
    assert body["contacts"] == []
    assert [c["id"] for c in body["email_elsewhere"]] == [
        in_other.id, in_chosen.id, without_account.id
    ]


def test_43_unknown_account_answers_as_without_account_id(
    client, headers, lead, make_account, make_contact
):
    account = make_account()
    make_contact(account=account, last_name="Mori", email="aiko@example.com")
    without = _part(client, headers, lead.id)
    assert _part(client, headers, lead.id, 999999) == without
    assert len(without["email_elsewhere"]) == 1


def test_43_lead_without_email_has_no_information_line(
    client, headers, make_lead, make_contact
):
    lead = make_lead(email=None, phone="078-1")
    make_contact(last_name="Mori", email=None)
    assert _part(client, headers, lead.id) == {"contacts": [], "email_elsewhere": []}


def test_43_asked_twice_gives_the_same_answer(client, headers, lead, make_account, make_contact):
    """So "Try again" is safe (US2-19)."""
    account = make_account()
    make_contact(account=account, first_name="Aiko", last_name="Tanaka")
    make_contact(account=account, last_name="Abe")
    make_contact(last_name="Ota", email="aiko@example.com")
    first = _part(client, headers, lead.id, account.id)
    assert _part(client, headers, lead.id, account.id) == first


@pytest.mark.parametrize("value", ["abc", "1.5", "true"])
def test_43_account_id_that_is_not_a_number_is_a_422_never_a_500(
    client, headers, lead, value
):
    response = client.get(
        f"/api/leads/{lead.id}/convert/contacts?account_id={value}", headers=headers
    )
    assert "account_id" in _fields(response)


# ===========================================================================
# 42, 43, 44: state, unknown Lead, failures


@pytest.mark.parametrize(
    ("stage", "expected"),
    [("Not a fit", REOPEN_FIRST), ("Converted", ALREADY_CONVERTED)],
)
@pytest.mark.parametrize("endpoint", ["42", "43", "44"])
def test_not_a_fit_and_converted_leads_are_refused(
    client, db, headers, make_lead, stage, expected, endpoint
):
    extra = {"not_a_fit_reason": "No need"} if stage == "Not a fit" else {}
    lead = make_lead(stage=stage, **extra)
    if endpoint == "42":
        response = client.get(f"/api/leads/{lead.id}/convert", headers=headers)
    elif endpoint == "43":
        response = client.get(f"/api/leads/{lead.id}/convert/contacts", headers=headers)
    else:
        response = _convert(client, headers, lead.id)
    assert response.status_code == 409, response.text
    assert response.json() == expected
    assert _counts(db) == (0, 0, 0)
    assert _saved_lead(db, lead.id).stage == stage


@pytest.mark.parametrize(
    "path", ["/api/leads/999999/convert", "/api/leads/999999/convert/contacts"]
)
def test_42_43_unknown_lead_is_not_found(client, headers, path):
    response = client.get(path, headers=headers)
    assert response.status_code == 404
    assert response.json() == NOT_FOUND


def test_44_unknown_lead_is_not_found_and_body_rules_come_first(client, db, headers):
    response = _convert(client, headers, 999999)
    assert response.status_code == 404
    assert response.json() == NOT_FOUND
    # The simple field rules of the body are checked before the Lead (Order of checks step 2).
    response = _convert(client, headers, 999999, {"contact_choice": "new"})
    assert _fields(response) == {"account_choice": "Choose an Account."}
    assert _counts(db) == (0, 0, 0)


@pytest.mark.parametrize("name", ["convert_data", "contact_part"])
def test_42_43_failures_answer_the_standard_500(
    quiet_client, db, headers, lead, monkeypatch, name
):
    """US2-19: a server failure of 42 or 43 is the normal 500 internal_error; nothing
    changes."""

    def fail(*args, **kwargs):
        raise RuntimeError("database down")

    monkeypatch.setattr(lead_convert, name, fail)
    path = f"/api/leads/{lead.id}/convert" + ("" if name == "convert_data" else "/contacts")
    response = quiet_client.get(path, headers=headers)
    assert response.status_code == 500
    assert response.json() == INTERNAL_ERROR
    _assert_lead_unchanged(db, lead.id)
    assert _counts(db) == (0, 0, 0)


# ===========================================================================
# 44: the conversion (US2-6..US2-11, FR-014..FR-018)


def test_44_new_account_contact_and_opportunity(
    client, db, me, headers, lead, lead_owner
):
    response = _convert(client, headers, lead.id)
    assert response.status_code == 200, response.text
    body = response.json()

    db.rollback()
    account = db.scalars(select(Account)).one()
    contact = db.scalars(select(Contact)).one()
    opportunity = db.scalars(select(Opportunity)).one()

    # The Account: named as the company, every other field empty (data-model.md).
    assert account.name == "Kobe Steel Works"
    for name in ("industry", "phone", "website", "street", "city", "prefecture_state",
                 "postal_code", "country", "description"):
        assert getattr(account, name) is None, name
    # The Contact: the Lead's person fields, in the new Account.
    assert (contact.first_name, contact.last_name, contact.job_title, contact.email,
            contact.phone, contact.account_id) == (
        "Aiko", "Tanaka", "Buyer", "aiko@example.com", "078-123-4567", account.id
    )
    # The Opportunity: stage New, the typed values, JPY, the Lead's description.
    assert (opportunity.name, opportunity.stage, opportunity.amount, opportunity.currency_code,
            opportunity.expected_close_date, opportunity.description, opportunity.account_id) == (
        "Kobe renewal", "New", Decimal("1200000"), "JPY", date(2027, 2, 15),
        "Met at the Osaka fair.", account.id
    )
    assert opportunity.closed_date is None
    # Every new record belongs to the Lead's owner, not the converting user (FR-017).
    assert {account.owner_id, contact.owner_id, opportunity.owner_id} == {lead_owner.id}

    # The Lead: Converted, who and when, the three links; the source and description stay.
    saved = db.get(Lead, lead.id)
    assert (saved.stage, saved.converted_by_id, saved.source, saved.description) == (
        "Converted", me.id, "Exhibition", "Met at the Osaka fair."
    )
    assert saved.converted_at == datetime(2026, 12, 21, 9, 0, tzinfo=timezone.utc)
    assert (saved.converted_account_id, saved.converted_contact_id,
            saved.converted_opportunity_id) == (account.id, contact.id, opportunity.id)
    assert (saved.first_name, saved.last_name, saved.company, saved.owner_id) == (
        "Aiko", "Tanaka", "Kobe Steel Works", lead_owner.id
    )

    # The answer is the converted Lead (contracts "Objects").
    assert body["stage"] == "Converted"
    assert body["is_open"] is False
    assert body["converted_at"] == CONVERTED_AT
    assert body["converted_by"] == {"id": me.id, "full_name": "Aiko Sato"}
    assert body["owner"] == {"id": lead_owner.id, "full_name": "Ken Mori", "is_active": True}
    assert body["converted_account"] == {
        "available": True, "id": account.id, "name": "Kobe Steel Works"
    }
    assert body["converted_contact"] == {
        "available": True, "id": contact.id, "name": "Aiko Tanaka"
    }
    assert body["converted_opportunity"] == {
        "available": True, "id": opportunity.id, "name": "Kobe renewal"
    }
    assert body == client.get(f"/api/leads/{lead.id}", headers=headers).json()


def _snapshot(record, names):
    return {name: getattr(record, name) for name in names}


ACCOUNT_COLUMNS = ("name", "city", "industry", "description", "owner_id", "updated_at")
CONTACT_COLUMNS = ("first_name", "last_name", "email", "phone", "job_title", "account_id",
                   "owner_id", "updated_at")


def test_44_existing_account_new_contact(client, db, headers, lead, make_account, make_user):
    """US2-7, US2-9: the existing Account is used and never changed."""
    account = make_account(owner=make_user(), name="Kobe Steel", city="Kobe")
    before = _snapshot(account, ACCOUNT_COLUMNS)

    response = _convert(client, headers, lead.id, {
        "account_choice": "existing", "account_id": account.id,
        "contact_choice": "new", "opportunity": OPPORTUNITY,
    })
    assert response.status_code == 200, response.text
    assert _counts(db) == (1, 1, 1)
    assert _snapshot(db.get(Account, account.id), ACCOUNT_COLUMNS) == before
    contact = db.scalars(select(Contact)).one()
    opportunity = db.scalars(select(Opportunity)).one()
    assert contact.account_id == opportunity.account_id == account.id
    assert response.json()["converted_account"] == {
        "available": True, "id": account.id, "name": "Kobe Steel"
    }


def test_44_existing_account_and_contact_without_opportunity(
    client, db, headers, lead, make_account, make_contact, make_user
):
    """US2-8, US2-9, Edge Cases "existing + existing + no Opportunity": nothing is created,
    the Lead links to the existing records, and they are not changed."""
    account = make_account(name="Kobe Steel")
    contact = make_contact(
        owner=make_user(), account=account, first_name="A.", last_name="Tanaka",
        email="old@example.com", job_title="Manager",
    )
    account_before = _snapshot(account, ACCOUNT_COLUMNS)
    contact_before = _snapshot(contact, CONTACT_COLUMNS)

    response = _convert(client, headers, lead.id, {
        "account_choice": "existing", "account_id": account.id,
        "contact_choice": "existing", "contact_id": contact.id, "opportunity": None,
    })
    assert response.status_code == 200, response.text
    assert _counts(db) == (1, 1, 0)
    assert _snapshot(db.get(Account, account.id), ACCOUNT_COLUMNS) == account_before
    assert _snapshot(db.get(Contact, contact.id), CONTACT_COLUMNS) == contact_before
    saved = db.get(Lead, lead.id)
    assert (saved.stage, saved.converted_account_id, saved.converted_contact_id,
            saved.converted_opportunity_id) == ("Converted", account.id, contact.id, None)
    body = response.json()
    assert body["converted_contact"] == {"available": True, "id": contact.id, "name": "A. Tanaka"}
    assert body["converted_opportunity"] is None


def test_44_opportunity_missing_means_none(client, db, headers, lead):
    """The box not ticked: `opportunity` null or not sent; no Opportunity (FR-014)."""
    response = _convert(client, headers, lead.id, {"account_choice": "new", "contact_choice": "new"})
    assert response.status_code == 200, response.text
    assert _counts(db) == (1, 1, 0)


def test_44_inactive_owner_gives_the_records_to_the_converting_user(
    client, db, me, headers, make_lead, make_user
):
    """US2-10, FR-017."""
    inactive = make_user(is_active=False)
    lead = make_lead(owner=inactive)
    assert _convert(client, headers, lead.id).status_code == 200
    db.rollback()
    owners = {
        record.owner_id
        for model in (Account, Contact, Opportunity)
        for record in db.scalars(select(model))
    }
    assert owners == {me.id}
    saved = db.get(Lead, lead.id)
    assert (saved.owner_id, saved.converted_by_id) == (inactive.id, me.id)


def test_44_own_lead_gives_the_records_to_me(client, db, me, headers, make_lead):
    lead = make_lead(owner=me)
    assert _convert(client, headers, lead.id).status_code == 200
    db.rollback()
    assert db.scalars(select(Account)).one().owner_id == me.id


def test_44_uses_the_lead_as_it_is_at_the_save(client, db, headers, lead):
    """Edge Cases: the Convert page was opened, then the Lead was edited; the records take
    the Lead's values at the save."""
    assert client.get(f"/api/leads/{lead.id}/convert", headers=headers).status_code == 200
    response = client.patch(
        f"/api/leads/{lead.id}",
        json={"opened_stage": "Qualified", "company": "Kobe Steel Holdings",
              "first_name": "Aya", "email": "aya@example.com"},
        headers=headers,
    )
    assert response.status_code == 200
    assert _convert(client, headers, lead.id).status_code == 200
    db.rollback()
    assert db.scalars(select(Account)).one().name == "Kobe Steel Holdings"
    contact = db.scalars(select(Contact)).one()
    assert (contact.first_name, contact.email) == ("Aya", "aya@example.com")


def test_44_lead_with_every_field_at_its_maximum_converts(client, db, headers, make_lead):
    """Correction G: the Lead's values are copied as they are, with no second field check."""
    email = "a" * 64 + "@" + "b" * 63 + "." + "c" * 63 + "." + "d" * 58 + ".jp"
    assert len(email) == 254
    values = {
        "first_name": "F" * 100,
        "last_name": "L" * 100,
        "company": "C" * 255,
        "job_title": "J" * 100,
        "email": email,
        "phone": "0" * 40,
        "description": "D" * 4000,
    }
    lead = make_lead(**values)
    body = {**NEW_NEW, "opportunity": {**OPPORTUNITY, "name": "O" * 255}}
    response = _convert(client, headers, lead.id, body)
    assert response.status_code == 200, response.text
    db.rollback()
    account = db.scalars(select(Account)).one()
    contact = db.scalars(select(Contact)).one()
    opportunity = db.scalars(select(Opportunity)).one()
    assert account.name == values["company"]
    assert (contact.first_name, contact.last_name, contact.job_title, contact.email,
            contact.phone) == (values["first_name"], values["last_name"], values["job_title"],
                               values["email"], values["phone"])
    assert (opportunity.name, opportunity.description) == ("O" * 255, values["description"])


# ---------------------------------------------------------------------------
# 44: the body (contracts "44 convert"; data-model.md "Messages"; analyze A10)


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        ({"contact_choice": "new"}, {"account_choice": "Choose an Account."}),
        ({"account_choice": "maybe", "contact_choice": "new"},
         {"account_choice": "Choose an Account."}),
        ({"account_choice": "new"}, {"contact_choice": "Choose a Contact."}),
        ({"account_choice": "new", "contact_choice": None},
         {"contact_choice": "Choose a Contact."}),
        ({}, {"account_choice": "Choose an Account.", "contact_choice": "Choose a Contact."}),
        # "existing" without an id: the error is on the id field, not on the whole body.
        ({"account_choice": "existing", "contact_choice": "new"},
         {"account_id": ACCOUNT_FROM_LIST}),
        ({"account_choice": "existing", "account_id": None, "contact_choice": "new"},
         {"account_id": ACCOUNT_FROM_LIST}),
        ({"account_choice": "existing", "account_id": 1, "contact_choice": "existing"},
         {"contact_id": CONTACT_FROM_LIST}),
        # An existing Contact with a new Account.
        ({"account_choice": "new", "contact_choice": "existing", "contact_id": 1},
         {"contact_id": CONTACT_FROM_LIST}),
        ({"account_choice": "new", "contact_choice": "existing"},
         {"contact_id": CONTACT_FROM_LIST}),
        # Both missing ids at once.
        ({"account_choice": "existing", "contact_choice": "existing"},
         {"account_id": ACCOUNT_FROM_LIST, "contact_id": CONTACT_FROM_LIST}),
    ],
)
def test_44_choice_rules(client, db, headers, lead, body, expected):
    response = _convert(client, headers, lead.id, {"opportunity": None, **body})
    assert _fields(response) == expected
    assert _counts(db) == (0, 0, 0)
    _assert_lead_unchanged(db, lead.id)


WRONG_TYPES = [5, 1.5, True, [1], {"id": 1}, "7", 0, -1, 2_147_483_648]


@pytest.mark.parametrize("value", WRONG_TYPES)
def test_44_wrong_ids_with_existing_are_refused_on_their_field(
    client, db, headers, lead, value
):
    """Wrong value types never give a 500 (5 is a fine type but not an Account, so it gets
    the same message from the service)."""
    response = _convert(client, headers, lead.id, {
        "account_choice": "existing", "account_id": value, "contact_choice": "new",
        "opportunity": None,
    })
    assert _fields(response) == {"account_id": ACCOUNT_FROM_LIST}
    response = _convert(client, headers, lead.id, {
        "account_choice": "existing", "account_id": 999999,
        "contact_choice": "existing", "contact_id": value, "opportunity": None,
    })
    fields = _fields(response)
    assert fields["contact_id"] == CONTACT_FROM_LIST
    assert _counts(db) == (0, 0, 0)


@pytest.mark.parametrize("value", [*WRONG_TYPES, None, 999999])
def test_44_an_id_sent_with_new_is_ignored(client, db, headers, lead, value):
    response = _convert(client, headers, lead.id, {
        "account_choice": "new", "account_id": value,
        "contact_choice": "new", "contact_id": value, "opportunity": None,
    })
    assert response.status_code == 200, response.text
    assert _counts(db) == (1, 1, 0)


@pytest.mark.parametrize("value", [5, True, [], {}, None])
def test_44_choices_of_a_wrong_type_are_a_422(client, headers, lead, value):
    response = _convert(client, headers, lead.id, {
        "account_choice": value, "contact_choice": value,
    })
    assert _fields(response) == {
        "account_choice": "Choose an Account.", "contact_choice": "Choose a Contact."
    }


@pytest.mark.parametrize(
    ("opportunity", "expected"),
    [
        ({"expected_close_date": "2027-02-15"},
         {"opportunity.name": "Opportunity name is required."}),
        ({"name": "  ", "expected_close_date": "2027-02-15"},
         {"opportunity.name": "Opportunity name is required."}),
        ({"name": "N" * 256, "expected_close_date": "2027-02-15"},
         {"opportunity.name": "Opportunity name must be at most 255 characters."}),
        ({"name": "Kobe"}, {"opportunity.expected_close_date": "Expected close date is required."}),
        ({"name": "Kobe", "expected_close_date": "2027-02-30"},
         {"opportunity.expected_close_date": "Enter a valid date."}),
        ({"name": "Kobe", "expected_close_date": "2027-02-15", "amount": "1.5"},
         {"opportunity.amount": "Amount must be a whole number of yen, 0 or more."}),
        ({"name": "Kobe", "expected_close_date": "2027-02-15", "amount": 1_000_000_000_000},
         {"opportunity.amount": "Amount must be at most 999,999,999,999 yen."}),
        ({"name": 5, "expected_close_date": 20270215, "amount": True},
         {"opportunity.name": "Opportunity name is required.",
          "opportunity.expected_close_date": "Enter a valid date.",
          "opportunity.amount": "Amount must be a whole number of yen, 0 or more."}),
    ],
)
def test_44_opportunity_field_rules(client, db, headers, lead, opportunity, expected):
    """003's Opportunity rules and messages, under opportunity.<field> (research.md §4)."""
    response = _convert(client, headers, lead.id, {**NEW_NEW, "opportunity": opportunity})
    assert _fields(response) == expected
    assert _counts(db) == (0, 0, 0)
    _assert_lead_unchanged(db, lead.id)


def test_44_opportunity_amount_is_optional(client, db, headers, lead):
    body = {**NEW_NEW, "opportunity": {"name": "Kobe", "expected_close_date": "2027-02-15"}}
    assert _convert(client, headers, lead.id, body).status_code == 200
    db.rollback()
    assert db.scalars(select(Opportunity)).one().amount is None


@pytest.mark.parametrize("value", ["yes", 5, True, ["Kobe"]])
def test_44_opportunity_of_a_wrong_type_is_a_422(client, db, headers, lead, value):
    response = _convert(client, headers, lead.id, {**NEW_NEW, "opportunity": value})
    assert list(_fields(response)) == ["opportunity"]
    assert _counts(db) == (0, 0, 0)


@pytest.mark.parametrize("body", [[1, 2], "convert", 5])
def test_44_body_that_is_not_an_object_is_a_422(client, headers, lead, body):
    response = client.post(f"/api/leads/{lead.id}/convert", json=body, headers=headers)
    assert response.status_code == 422


# ---------------------------------------------------------------------------
# 44: the chosen Account and Contact at the save (US2-11, Edge Cases)


def test_44_deleted_account_is_refused(client, db, headers, lead, make_account):
    account = make_account()
    assert client.delete(f"/api/accounts/{account.id}", headers=headers).status_code == 204
    response = _convert(client, headers, lead.id, {
        "account_choice": "existing", "account_id": account.id,
        "contact_choice": "new", "opportunity": OPPORTUNITY,
    })
    assert _fields(response) == {"account_id": ACCOUNT_FROM_LIST}
    assert _counts(db) == (0, 0, 0)
    _assert_lead_unchanged(db, lead.id)


def test_44_deleted_contact_is_refused(client, db, headers, lead, make_account, make_contact):
    account = make_account()
    contact = make_contact(account=account)
    assert client.delete(f"/api/contacts/{contact.id}", headers=headers).status_code == 204
    response = _convert(client, headers, lead.id, {
        "account_choice": "existing", "account_id": account.id,
        "contact_choice": "existing", "contact_id": contact.id, "opportunity": OPPORTUNITY,
    })
    assert _fields(response) == {"contact_id": CONTACT_FROM_LIST}
    assert _counts(db) == (1, 0, 0)
    _assert_lead_unchanged(db, lead.id)


def test_44_contact_moved_to_another_account_is_refused(
    client, db, headers, lead, make_account, make_contact
):
    chosen = make_account()
    other = make_account()
    contact = make_contact(account=chosen)
    response = client.patch(
        f"/api/contacts/{contact.id}", json={"account_id": other.id}, headers=headers
    )
    assert response.status_code == 200
    response = _convert(client, headers, lead.id, {
        "account_choice": "existing", "account_id": chosen.id,
        "contact_choice": "existing", "contact_id": contact.id, "opportunity": None,
    })
    assert _fields(response) == {"contact_id": CONTACT_FROM_LIST}
    assert _counts(db) == (2, 1, 0)
    _assert_lead_unchanged(db, lead.id)


def test_44_account_and_contact_errors_are_reported_together(
    client, db, headers, lead, make_account, make_contact
):
    other = make_account()
    contact = make_contact(account=other)
    response = _convert(client, headers, lead.id, {
        "account_choice": "existing", "account_id": 999999,
        "contact_choice": "existing", "contact_id": contact.id, "opportunity": None,
    })
    assert _fields(response) == {"account_id": ACCOUNT_FROM_LIST, "contact_id": CONTACT_FROM_LIST}
    assert _counts(db) == (1, 1, 0)


# ---------------------------------------------------------------------------
# 44: all or nothing (FR-018, SC-004; research.md §14)


def _failing_after(real):
    """A replacement that runs the real step (so its row is written with flush) and then
    fails: the earlier writes AND this one must be rolled back."""

    def step(*args, **kwargs):
        real(*args, **kwargs)
        raise RuntimeError("this part failed")

    return step


PARTS = [
    (account_service, "add_account"),
    (contact_service, "add_contact"),
    (opportunity_service, "add_opportunity"),
    (lead_convert, "_mark_converted"),
]


@pytest.mark.parametrize(("module", "name"), PARTS, ids=[name for _, name in PARTS])
def test_44_a_failure_in_any_part_saves_nothing(
    quiet_client, db, headers, lead, monkeypatch, module, name
):
    monkeypatch.setattr(module, name, _failing_after(getattr(module, name)))
    response = _convert(quiet_client, headers, lead.id)
    assert response.status_code == 500
    assert response.json() == INTERNAL_ERROR
    assert _counts(db) == (0, 0, 0)
    _assert_lead_unchanged(db, lead.id)


def test_44_a_failing_commit_saves_nothing(quiet_client, db, headers, lead, monkeypatch):
    real = lead_convert._mark_converted

    def mark_then_break_the_commit(db_, *args):
        real(db_, *args)

        def commit():
            raise RuntimeError("commit failed")

        db_.commit = commit  # only this request's session

    monkeypatch.setattr(lead_convert, "_mark_converted", mark_then_break_the_commit)
    response = _convert(quiet_client, headers, lead.id)
    assert response.status_code == 500
    assert response.json() == INTERNAL_ERROR
    assert _counts(db) == (0, 0, 0)
    _assert_lead_unchanged(db, lead.id)


def test_44_a_second_convert_is_refused(client, db, headers, lead):
    """US2-12 one after the other (at the same moment: test_lead_concurrency.py)."""
    assert _convert(client, headers, lead.id).status_code == 200
    response = _convert(client, headers, lead.id)
    assert response.status_code == 409
    assert response.json() == ALREADY_CONVERTED
    assert _counts(db) == (1, 1, 1)
