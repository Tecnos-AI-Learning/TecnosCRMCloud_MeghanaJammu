"""Accounts: create, read, edit, list, delete (spec US1, US5, FR-001 to FR-005, FR-022;
contracts/api.md endpoints 10-14)."""

import re

import pytest
from sqlalchemy import func, select

from app.models import Account

API_TIME = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
VALIDATION = "validation_error"
NOT_FOUND = {"error": {"code": "not_found", "message": "The requested item was not found."}}

ALL_FIELDS = {
    "name": "Kobe Steel Works",
    "industry": "Manufacturing",
    "phone": "078-123-4567",
    "website": "https://kobe-steel.example.com",
    "street": "1-2-3 Minatojima",
    "city": "Kobe",
    "prefecture_state": "Hyogo",
    "postal_code": "650-0045",
    "country": "Japan",
    "description": "Steel parts supplier.",
}
OPTIONAL_FIELDS = [name for name in ALL_FIELDS if name != "name"]


@pytest.fixture
def me(make_user):
    return make_user(full_name="Aiko Tanaka")


@pytest.fixture
def headers(me, auth_header):
    return auth_header(me)


def _count(db):
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    return db.scalar(select(func.count()).select_from(Account))


def _field_error(response, field):
    assert response.status_code == 422
    body = response.json()["error"]
    assert body["code"] == VALIDATION
    return body["fields"][field]


# ---------------------------------------------------------------------------
# Create (US1-1, US1-2, US1-3)


def test_create_with_name_only(client, me, headers):
    response = client.post("/api/accounts", json={"name": "Osaka Foods"}, headers=headers)
    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "Osaka Foods"
    assert body["owner"] == {"id": me.id, "full_name": "Aiko Tanaka"}
    for name in OPTIONAL_FIELDS:
        assert body[name] is None


def test_create_with_every_field(client, headers):
    response = client.post("/api/accounts", json=ALL_FIELDS, headers=headers)
    assert response.status_code == 201
    body = response.json()
    for name, value in ALL_FIELDS.items():
        assert body[name] == value

    again = client.get(f"/api/accounts/{body['id']}", headers=headers).json()
    for name, value in ALL_FIELDS.items():
        assert again[name] == value


@pytest.mark.parametrize("name", ["", "   ", None])
def test_create_with_empty_name_is_refused(client, db, headers, name):
    response = client.post("/api/accounts", json={"name": name, "city": "Kobe"}, headers=headers)
    assert _field_error(response, "name") == "Account name is required."
    assert _count(db) == 0


def test_create_without_name_is_refused(client, db, headers):
    response = client.post("/api/accounts", json={"city": "Kobe"}, headers=headers)
    assert _field_error(response, "name") == "This field is required."
    assert _count(db) == 0


def test_create_trims_and_stores_empty_as_null(client, headers):
    response = client.post(
        "/api/accounts",
        json={"name": "  Osaka Foods  ", "city": "   ", "country": ""},
        headers=headers,
    )
    body = response.json()
    assert body["name"] == "Osaka Foods"
    assert body["city"] is None
    assert body["country"] is None


# ---------------------------------------------------------------------------
# Field errors use the field key (FR-022)


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("website", "javascript:alert(1)", "Enter a web address starting with http:// or https://."),
        ("phone", "03-1234-5678 ext. 12", "Phone may contain only digits, spaces and + - ( )."),
        (
            "postal_code",
            "〒650-0045",
            "Postal code may contain only letters, digits, spaces and hyphens.",
        ),
        ("industry", "Mining", "Choose an industry from the list."),
        ("street", "a" * 256, "Street must be at most 255 characters."),
    ],
)
def test_field_errors_on_create_and_edit(client, db, headers, make_account, field, value, message):
    response = client.post(
        "/api/accounts", json={"name": "Kobe", field: value}, headers=headers
    )
    assert _field_error(response, field) == message
    assert _count(db) == 0

    account = make_account(name="Existing")
    response = client.patch(f"/api/accounts/{account.id}", json={field: value}, headers=headers)
    assert _field_error(response, field) == message
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    assert getattr(db.get(Account, account.id), field) is None


def test_full_width_values_are_returned_converted(client, headers):
    response = client.post(
        "/api/accounts",
        json={"name": "Kobe", "phone": "０７８－１２３－４５６７", "website": "example.com"},
        headers=headers,
    )
    body = response.json()
    assert body["phone"] == "078-123-4567"
    assert body["website"] == "https://example.com"


# ---------------------------------------------------------------------------
# List (US1-4)


def test_list_sorted_by_name_ignoring_case(client, headers, make_account, make_user):
    other = make_user(full_name="Ken Sato")
    gamma = make_account(name="Gamma")
    alpha = make_account(name="alpha", owner=other)
    beta = make_account(name="Beta")
    alpha_again = make_account(name="Alpha")

    response = client.get("/api/accounts", headers=headers)
    assert response.status_code == 200
    assert [item["id"] for item in response.json()] == [
        alpha.id, alpha_again.id, beta.id, gamma.id
    ]


def test_list_items_have_the_list_columns(client, headers, make_account, make_user):
    owner = make_user(full_name="Ken Sato")
    make_account(
        owner=owner, name="Kobe Steel Works", industry="Manufacturing", phone="078-1", city="Kobe"
    )
    item = client.get("/api/accounts", headers=headers).json()[0]
    assert item["name"] == "Kobe Steel Works"
    assert item["industry"] == "Manufacturing"
    assert item["phone"] == "078-1"
    assert item["city"] == "Kobe"
    assert item["owner"] == {"id": owner.id, "full_name": "Ken Sato"}


def test_list_empty(client, headers):
    response = client.get("/api/accounts", headers=headers)
    assert response.status_code == 200
    assert response.json() == []


# ---------------------------------------------------------------------------
# Edit (US1-5)


def test_patch_changes_only_the_fields_sent(client, headers, make_account, make_user):
    owner = make_user(full_name="Ken Sato")
    account = make_account(owner=owner, name="Kobe", city="Kobe", phone="078-1")

    response = client.patch(
        f"/api/accounts/{account.id}", json={"city": "Osaka"}, headers=headers
    )
    assert response.status_code == 200
    body = response.json()
    assert body["city"] == "Osaka"
    assert body["name"] == "Kobe"
    assert body["phone"] == "078-1"
    assert body["owner"]["id"] == owner.id  # owner unchanged


@pytest.mark.parametrize("empty", [None, ""])
def test_patch_clears_optional_fields(client, headers, make_account, empty):
    account = make_account(**{name: "x" for name in ["name", "city", "street", "country"]})
    response = client.patch(
        f"/api/accounts/{account.id}",
        json={"city": empty, "street": empty, "country": empty},
        headers=headers,
    )
    body = response.json()
    assert (body["city"], body["street"], body["country"]) == (None, None, None)
    assert body["name"] == "x"


@pytest.mark.parametrize("name", ["", "   ", None])
def test_patch_with_empty_name_is_refused(client, db, headers, make_account, name):
    account = make_account(name="Kobe")
    response = client.patch(f"/api/accounts/{account.id}", json={"name": name}, headers=headers)
    assert _field_error(response, "name") == "Account name is required."
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    assert db.get(Account, account.id).name == "Kobe"


def test_patch_with_empty_body_changes_nothing(client, headers, make_account):
    account = make_account(name="Kobe", city="Kobe")
    response = client.patch(f"/api/accounts/{account.id}", json={}, headers=headers)
    assert response.status_code == 200
    assert response.json()["city"] == "Kobe"


# ---------------------------------------------------------------------------
# Page (US1-6)


def test_get_returns_every_field_owner_and_times(client, headers, make_account, make_user):
    owner = make_user(full_name="Ken Sato")
    account = make_account(owner=owner, **ALL_FIELDS)

    response = client.get(f"/api/accounts/{account.id}", headers=headers)
    assert response.status_code == 200
    body = response.json()
    assert body["id"] == account.id
    for name, value in ALL_FIELDS.items():
        assert body[name] == value
    assert body["owner"] == {"id": owner.id, "full_name": "Ken Sato"}
    assert API_TIME.match(body["created_at"])
    assert API_TIME.match(body["updated_at"])


def test_times_are_utc(client, headers, clock):
    response = client.post("/api/accounts", json={"name": "Kobe"}, headers=headers)
    body = response.json()
    assert body["created_at"] == "2026-12-21T09:00:00Z"
    assert body["updated_at"] == "2026-12-21T09:00:00Z"

    clock.advance(minutes=5)
    body = client.patch(
        f"/api/accounts/{body['id']}", json={"city": "Kobe"}, headers=headers
    ).json()
    assert body["created_at"] == "2026-12-21T09:00:00Z"
    assert body["updated_at"] == "2026-12-21T09:05:00Z"


# ---------------------------------------------------------------------------
# Unknown id


@pytest.mark.parametrize("method", ["GET", "PATCH", "DELETE"])
def test_unknown_id_is_not_found(client, headers, method):
    response = client.request(method, "/api/accounts/999999", json={"city": "Kobe"}, headers=headers)
    assert response.status_code == 404
    assert response.json() == NOT_FOUND


# ---------------------------------------------------------------------------
# Delete (US5-3, US5-4, US5-5, FR-004; phase 4, T044)


def test_delete_account_without_contacts(client, db, headers, make_account):
    """US5-3: 204 with an empty body; gone from the list and the Account choices."""
    kept = make_account(name="Osaka Foods")
    account = make_account(name="Kobe Steel Works")

    response = client.delete(f"/api/accounts/{account.id}", headers=headers)
    assert response.status_code == 204
    assert response.content == b""

    listed = client.get("/api/accounts", headers=headers).json()
    assert [item["id"] for item in listed] == [kept.id]
    choices = client.get("/api/choices/accounts", headers=headers).json()
    assert [item["id"] for item in choices] == [kept.id]
    assert _count(db) == 1


def test_delete_account_keeps_its_contacts_without_an_account(
    client, headers, make_account, make_contact, make_user
):
    """US5-4: both Contacts (one owned by another user) still exist, with account null.
    Checked through the API: the database cleared account_id, not the ORM (research.md §5)."""
    account = make_account(name="Kobe Steel Works")
    mine = make_contact(account=account, last_name="Tanaka")
    theirs = make_contact(owner=make_user(), account=account, last_name="Tanabe")

    response = client.delete(f"/api/accounts/{account.id}", headers=headers)
    assert response.status_code == 204

    for contact in (mine, theirs):
        response = client.get(f"/api/contacts/{contact.id}", headers=headers)
        assert response.status_code == 200
        assert response.json()["account"] is None
    listed = client.get("/api/contacts", headers=headers).json()
    assert {item["id"] for item in listed} == {mine.id, theirs.id}
    assert client.get(f"/api/contacts?account_id={account.id}", headers=headers).json() == []


@pytest.mark.parametrize("method", ["GET", "PATCH", "DELETE"])
def test_deleted_account_is_not_found(client, db, headers, make_account, method):
    """US5-5: deleted by someone else in the meantime -> 404, and nothing is created."""
    account = make_account(name="Kobe")
    assert client.delete(f"/api/accounts/{account.id}", headers=headers).status_code == 204

    response = client.request(
        method, f"/api/accounts/{account.id}", json={"name": "Again"}, headers=headers
    )
    assert response.status_code == 404
    assert response.json() == NOT_FOUND
    assert _count(db) == 0
