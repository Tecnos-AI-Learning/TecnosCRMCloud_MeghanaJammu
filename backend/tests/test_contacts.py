"""Contacts: create, read, edit, list, delete, the Account link and an Account's Contacts
(spec US2, US3, US5, FR-006 to FR-011, FR-022; contracts/api.md endpoints 15-19)."""

import re

import pytest
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError

from app.models import ROLE_ADMINISTRATOR, Account, Contact
from app.services import contact_service

API_TIME = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
VALIDATION = "validation_error"
ACCOUNT_MESSAGE = "Choose an Account from the list."
NOT_FOUND = {"error": {"code": "not_found", "message": "The requested item was not found."}}

TEXT_FIELDS = {
    "first_name": "Ken",
    "last_name": "Tanabe",
    "email": "ken@kobe-steel.example.com",
    "phone": "078-123-4568",
    "job_title": "Purchasing Manager",
}
OPTIONAL_TEXT_FIELDS = [name for name in TEXT_FIELDS if name != "last_name"]


@pytest.fixture
def me(make_user):
    return make_user(full_name="Aiko Tanaka")


@pytest.fixture
def headers(me, auth_header):
    return auth_header(me)


def _count(db):
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    return db.scalar(select(func.count()).select_from(Contact))


def _saved(db, contact_id):
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    return db.get(Contact, contact_id)


def _field_error(response, field):
    assert response.status_code == 422
    body = response.json()["error"]
    assert body["code"] == VALIDATION
    return body["fields"][field]


def _ids(response):
    assert response.status_code == 200
    return [item["id"] for item in response.json()]


# ---------------------------------------------------------------------------
# Create (US2-1, US2-2, US2-3)


def test_create_with_last_name_only(client, me, headers):
    response = client.post("/api/contacts", json={"last_name": "Tanaka"}, headers=headers)
    assert response.status_code == 201
    body = response.json()
    assert body["last_name"] == "Tanaka"
    assert body["account"] is None
    assert body["owner"] == {"id": me.id, "full_name": "Aiko Tanaka", "is_active": True}
    for name in OPTIONAL_TEXT_FIELDS:
        assert body[name] is None


def test_create_with_every_field_and_an_account(client, headers, make_account):
    account = make_account(name="Kobe Steel Works")
    response = client.post(
        "/api/contacts", json={**TEXT_FIELDS, "account_id": account.id}, headers=headers
    )
    assert response.status_code == 201
    body = response.json()
    for name, value in TEXT_FIELDS.items():
        assert body[name] == value
    assert body["account"] == {"id": account.id, "name": "Kobe Steel Works"}


@pytest.mark.parametrize("last_name", ["", "   ", None])
def test_create_with_empty_last_name_is_refused(client, db, headers, last_name):
    response = client.post(
        "/api/contacts", json={"last_name": last_name, "first_name": "Ken"}, headers=headers
    )
    assert _field_error(response, "last_name") == "Last name is required."
    assert _count(db) == 0


def test_create_without_last_name_is_refused(client, db, headers):
    response = client.post("/api/contacts", json={"first_name": "Ken"}, headers=headers)
    assert _field_error(response, "last_name") == "This field is required."
    assert _count(db) == 0


def test_create_trims_and_stores_empty_as_null(client, headers):
    response = client.post(
        "/api/contacts",
        json={"last_name": "  Tanaka  ", "first_name": "   ", "job_title": ""},
        headers=headers,
    )
    body = response.json()
    assert body["last_name"] == "Tanaka"
    assert body["first_name"] is None
    assert body["job_title"] is None


# ---------------------------------------------------------------------------
# Field errors use the field key (FR-022)


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("email", "not-an-email", "Enter a valid email address."),
        ("phone", "03-1234-5678 ext. 12", "Phone may contain only digits, spaces and + - ( )."),
        ("job_title", "a" * 101, "Job title must be at most 100 characters."),
    ],
)
def test_field_errors_on_create_and_edit(client, db, headers, make_contact, field, value, message):
    response = client.post(
        "/api/contacts", json={"last_name": "Tanaka", field: value}, headers=headers
    )
    assert _field_error(response, field) == message
    assert _count(db) == 0

    contact = make_contact(last_name="Existing")
    response = client.patch(f"/api/contacts/{contact.id}", json={field: value}, headers=headers)
    assert _field_error(response, field) == message
    assert getattr(_saved(db, contact.id), field) is None


def test_full_width_email_and_phone_are_returned_converted(client, headers):
    response = client.post(
        "/api/contacts",
        json={
            "last_name": "Tanaka",
            "email": "ｉｎｆｏ＠ｅｘａｍｐｌｅ．ｃｏｍ",
            "phone": "０３－１２３４－５６７８",
        },
        headers=headers,
    )
    body = response.json()
    assert body["email"] == "info@example.com"
    assert body["phone"] == "03-1234-5678"


# ---------------------------------------------------------------------------
# Chosen Account unknown or deleted (US2-6, spec Edge Cases)


def test_create_with_unknown_account_is_refused(client, db, headers):
    response = client.post(
        "/api/contacts", json={"last_name": "Tanaka", "account_id": 999999}, headers=headers
    )
    assert _field_error(response, "account_id") == ACCOUNT_MESSAGE
    assert _count(db) == 0


def test_create_with_deleted_account_is_refused(client, db, headers, make_account):
    account = make_account()
    db.delete(account)
    db.commit()
    response = client.post(
        "/api/contacts", json={"last_name": "Tanaka", "account_id": account.id}, headers=headers
    )
    assert _field_error(response, "account_id") == ACCOUNT_MESSAGE
    assert _count(db) == 0


def test_patch_with_unknown_account_is_refused(client, db, headers, make_account, make_contact):
    account = make_account()
    contact = make_contact(account=account, job_title="Buyer")
    response = client.patch(
        f"/api/contacts/{contact.id}",
        json={"account_id": 999999, "job_title": "Manager"},
        headers=headers,
    )
    assert _field_error(response, "account_id") == ACCOUNT_MESSAGE
    saved = _saved(db, contact.id)
    assert saved.account_id == account.id  # nothing changed
    assert saved.job_title == "Buyer"


def test_patch_with_old_account_after_it_was_deleted_is_refused(
    client, db, headers, make_account, make_contact
):
    """The edit form sends the unchanged, current Account (research.md §9). If that Account
    was deleted while the form was open, the save is refused next to the Account field and
    nothing else is saved (US2-6, spec Edge Cases)."""
    account = make_account()
    contact = make_contact(account=account, job_title="Buyer")
    old_account_id = account.id
    assert client.delete(f"/api/accounts/{old_account_id}", headers=headers).status_code == 204

    response = client.patch(
        f"/api/contacts/{contact.id}",
        json={"account_id": old_account_id, "job_title": "Manager"},
        headers=headers,
    )
    assert _field_error(response, "account_id") == ACCOUNT_MESSAGE
    saved = _saved(db, contact.id)
    assert saved.account_id is None  # cleared by the Account delete, not re-linked
    assert saved.job_title == "Buyer"


@pytest.mark.parametrize("method", ["POST", "PATCH"])
def test_account_deleted_between_check_and_save_is_refused(
    client, db, headers, make_account, make_contact, monkeypatch, TestSession, method
):
    """The Account passes _check_account and is deleted before the commit: the foreign key
    fails, and the answer is 422 account_id, nothing saved (research.md §9)."""
    account = make_account()
    contact = make_contact(job_title="Buyer")
    real_check = contact_service._check_account

    def check_then_delete(db_, user, account_id):
        real_check(db_, user, account_id)
        with TestSession() as other:  # another user's request, in its own session
            other.execute(delete(Account).where(Account.id == account_id))
            other.commit()

    monkeypatch.setattr(contact_service, "_check_account", check_then_delete)

    if method == "POST":
        response = client.post(
            "/api/contacts", json={"last_name": "Tanaka", "account_id": account.id},
            headers=headers,
        )
    else:
        response = client.patch(
            f"/api/contacts/{contact.id}",
            json={"account_id": account.id, "job_title": "Manager"},
            headers=headers,
        )
    assert _field_error(response, "account_id") == ACCOUNT_MESSAGE
    assert _count(db) == 1  # only the existing Contact
    saved = _saved(db, contact.id)
    assert saved.account_id is None
    assert saved.job_title == "Buyer"


def test_other_integrity_error_is_raised_unchanged():
    """Without an account_id in the request, an IntegrityError is not turned into 422."""

    class FailingSession:
        rolled_back = False

        def commit(self):
            raise IntegrityError("INSERT ...", {}, Exception("duplicate"))

        def rollback(self):
            self.rolled_back = True

    session = FailingSession()
    with pytest.raises(IntegrityError):
        contact_service._commit(session, account_id_sent=False)
    assert session.rolled_back


@pytest.mark.parametrize("failing_step", ["flush", "commit"])
@pytest.mark.parametrize("account_sent", [True, False])
def test_create_answers_an_error_from_the_flush_as_one_from_the_commit(
    monkeypatch, failing_step, account_sent
):
    """004 research.md §4, correction B: after the create split the INSERT runs at the
    flush inside add_contact. An IntegrityError there is answered exactly as one from the
    commit: 422 account_id when an Account was sent, otherwise raised unchanged."""
    from types import SimpleNamespace

    from app.errors import AppError
    from app.schemas.contact import ContactCreate

    error = IntegrityError("INSERT INTO contacts ...", {}, Exception("fk fails"))

    class FakeSession:
        rolled_back = False

        def add(self, row):
            pass

        def flush(self):
            if failing_step == "flush":
                raise error

        def commit(self):
            if failing_step == "commit":
                raise error

        def rollback(self):
            self.rolled_back = True

    monkeypatch.setattr(contact_service, "_check_account", lambda db_, user, account_id: None)
    # 005: the answer is built before the commit, and the fake session cannot read data.
    monkeypatch.setattr(contact_service, "to_out", lambda db_, user, contact: None)
    session = FakeSession()
    user = SimpleNamespace(id=1, is_active=True, role=ROLE_ADMINISTRATOR)
    # 004 phase 5 (T061, research.md §14): save_anyway, because the fake session cannot run
    # the duplicate check's query; this test is about the flush / commit error only.
    data = ContactCreate(
        last_name="Tanaka", account_id=7 if account_sent else None, save_anyway=True
    )

    if account_sent:
        with pytest.raises(AppError) as exc:
            contact_service.create_contact(session, user, data)
        assert exc.value.status == 422
        assert exc.value.fields == {"account_id": ACCOUNT_MESSAGE}
    else:
        with pytest.raises(IntegrityError) as exc:
            contact_service.create_contact(session, user, data)
        assert exc.value is error
    assert session.rolled_back


# ---------------------------------------------------------------------------
# List (US2-4)


def test_list_sorted_by_last_name_then_first_name(client, headers, make_contact):
    tanaka_ken = make_contact(last_name="Tanaka", first_name="Ken")
    sato = make_contact(last_name="sato", first_name="Yui")
    tanaka_no_first = make_contact(last_name="Tanaka")
    tanaka_aiko = make_contact(last_name="tanaka", first_name="aiko")
    tanaka_ken_again = make_contact(last_name="Tanaka", first_name="Ken")

    assert _ids(client.get("/api/contacts", headers=headers)) == [
        sato.id,
        tanaka_no_first.id,  # no first name: sorted by last name only (NULL first)
        tanaka_aiko.id,
        tanaka_ken.id,
        tanaka_ken_again.id,  # equal names in creation order
    ]


def test_list_items_have_the_list_columns(client, headers, make_account, make_contact, make_user):
    owner = make_user(full_name="Ken Sato")
    account = make_account(name="Kobe Steel Works")
    make_contact(owner=owner, account=account, **TEXT_FIELDS)

    item = client.get("/api/contacts", headers=headers).json()[0]
    for name, value in TEXT_FIELDS.items():
        assert item[name] == value
    assert item["account"] == {"id": account.id, "name": "Kobe Steel Works"}
    assert item["owner"] == {"id": owner.id, "full_name": "Ken Sato", "is_active": True}


def test_list_empty(client, headers):
    response = client.get("/api/contacts", headers=headers)
    assert response.status_code == 200
    assert response.json() == []


# ---------------------------------------------------------------------------
# Edit and the Account link (US2-5, FR-008)


def test_patch_changes_only_the_fields_sent(client, headers, make_account, make_contact, make_user):
    owner = make_user()
    account = make_account()
    contact = make_contact(owner=owner, account=account, last_name="Tanaka", phone="078-1")

    response = client.patch(
        f"/api/contacts/{contact.id}", json={"job_title": "Manager"}, headers=headers
    )
    assert response.status_code == 200
    body = response.json()
    assert body["job_title"] == "Manager"
    assert body["last_name"] == "Tanaka"
    assert body["phone"] == "078-1"
    assert body["account"]["id"] == account.id  # PATCH without account_id keeps the Account
    assert body["owner"]["id"] == owner.id


def test_patch_moves_the_contact_to_another_account(
    client, headers, make_account, make_contact
):
    first = make_account(name="First")
    second = make_account(name="Second")
    contact = make_contact(account=first)

    response = client.patch(
        f"/api/contacts/{contact.id}", json={"account_id": second.id}, headers=headers
    )
    assert response.status_code == 200
    assert response.json()["account"] == {"id": second.id, "name": "Second"}
    assert _ids(client.get(f"/api/contacts?account_id={first.id}", headers=headers)) == []
    assert _ids(client.get(f"/api/contacts?account_id={second.id}", headers=headers)) == [
        contact.id
    ]


def test_patch_removes_the_account(client, db, headers, make_account, make_contact):
    account = make_account()
    contact = make_contact(account=account)

    response = client.patch(
        f"/api/contacts/{contact.id}", json={"account_id": None}, headers=headers
    )
    assert response.status_code == 200
    assert response.json()["account"] is None
    assert _ids(client.get(f"/api/contacts?account_id={account.id}", headers=headers)) == []
    assert _saved(db, contact.id).account_id is None


@pytest.mark.parametrize("last_name", ["", "   ", None])
def test_patch_with_empty_last_name_is_refused(client, db, headers, make_contact, last_name):
    contact = make_contact(last_name="Tanaka")
    response = client.patch(
        f"/api/contacts/{contact.id}", json={"last_name": last_name}, headers=headers
    )
    assert _field_error(response, "last_name") == "Last name is required."
    assert _saved(db, contact.id).last_name == "Tanaka"


@pytest.mark.parametrize("empty", [None, ""])
def test_patch_clears_optional_fields(client, headers, make_contact, empty):
    contact = make_contact(last_name="Tanaka", first_name="Ken", email="ken@example.com")
    response = client.patch(
        f"/api/contacts/{contact.id}", json={"first_name": empty, "email": empty}, headers=headers
    )
    body = response.json()
    assert (body["first_name"], body["email"]) == (None, None)
    assert body["last_name"] == "Tanaka"


# ---------------------------------------------------------------------------
# Page (FR-007)


def test_get_returns_every_field_account_owner_and_times(
    client, headers, make_account, make_contact, make_user
):
    owner = make_user(full_name="Ken Sato")
    account = make_account(name="Kobe Steel Works")
    contact = make_contact(owner=owner, account=account, **TEXT_FIELDS)

    response = client.get(f"/api/contacts/{contact.id}", headers=headers)
    assert response.status_code == 200
    body = response.json()
    assert body["id"] == contact.id
    for name, value in TEXT_FIELDS.items():
        assert body[name] == value
    assert body["account"] == {"id": account.id, "name": "Kobe Steel Works"}
    assert body["owner"] == {"id": owner.id, "full_name": "Ken Sato", "is_active": True}
    assert API_TIME.match(body["created_at"])
    assert API_TIME.match(body["updated_at"])


@pytest.mark.parametrize("method", ["GET", "PATCH", "DELETE"])
def test_unknown_id_is_not_found(client, headers, method):
    response = client.request(
        method, "/api/contacts/999999", json={"job_title": "x"}, headers=headers
    )
    assert response.status_code == 404
    assert response.json() == NOT_FOUND


# ---------------------------------------------------------------------------
# An Account's Contacts (US3, FR-011)


def test_account_id_filter_returns_only_that_accounts_contacts(
    client, headers, make_account, make_contact
):
    kobe = make_account(name="Kobe")
    osaka = make_account(name="Osaka")
    tanaka = make_contact(account=kobe, last_name="Tanaka")
    abe = make_contact(account=kobe, last_name="Abe")
    make_contact(account=osaka, last_name="Sato")
    make_contact(last_name="Ito")  # no Account

    assert _ids(client.get(f"/api/contacts?account_id={kobe.id}", headers=headers)) == [
        abe.id,
        tanaka.id,
    ]


def test_account_without_contacts_gives_empty_list(client, headers, make_account, make_contact):
    account = make_account()
    make_contact()
    assert _ids(client.get(f"/api/contacts?account_id={account.id}", headers=headers)) == []


def test_unknown_account_id_gives_empty_list(client, headers, make_contact):
    make_contact()
    assert _ids(client.get("/api/contacts?account_id=999999", headers=headers)) == []


def test_new_contact_from_an_account_is_in_its_list(client, headers, make_account):
    """What the "New Contact" button on an Account's page does (US3-3, API part)."""
    account = make_account(name="Kobe Steel Works")
    response = client.post(
        "/api/contacts", json={"last_name": "Tanaka", "account_id": account.id}, headers=headers
    )
    assert response.status_code == 201
    created = response.json()
    assert created["account"] == {"id": account.id, "name": "Kobe Steel Works"}
    assert _ids(client.get(f"/api/contacts?account_id={account.id}", headers=headers)) == [
        created["id"]
    ]


# ---------------------------------------------------------------------------
# Delete (US5-1, US5-5, FR-009; phase 4, T045)


def test_delete_contact(client, db, headers, make_account, make_contact):
    """US5-1: 204 with an empty body; gone from the list and from its Account's Contacts;
    the Account itself is unchanged."""
    account = make_account(name="Kobe Steel Works", city="Kobe")
    kept = make_contact(account=account, last_name="Abe")
    contact = make_contact(account=account, last_name="Tanaka")
    before = client.get(f"/api/accounts/{account.id}", headers=headers).json()

    response = client.delete(f"/api/contacts/{contact.id}", headers=headers)
    assert response.status_code == 204
    assert response.content == b""

    assert _ids(client.get("/api/contacts", headers=headers)) == [kept.id]
    assert _ids(client.get(f"/api/contacts?account_id={account.id}", headers=headers)) == [
        kept.id
    ]
    assert client.get(f"/api/accounts/{account.id}", headers=headers).json() == before
    assert _count(db) == 1


@pytest.mark.parametrize("method", ["GET", "PATCH", "DELETE"])
def test_deleted_contact_is_not_found(client, db, headers, make_contact, method):
    """US5-5: deleted by someone else in the meantime -> 404, and nothing is created."""
    contact = make_contact(last_name="Tanaka")
    assert client.delete(f"/api/contacts/{contact.id}", headers=headers).status_code == 204

    response = client.request(
        method, f"/api/contacts/{contact.id}", json={"last_name": "Again"}, headers=headers
    )
    assert response.status_code == 404
    assert response.json() == NOT_FOUND
    assert _count(db) == 0
