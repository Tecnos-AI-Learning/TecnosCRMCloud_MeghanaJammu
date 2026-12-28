"""Owners of Accounts and Contacts (spec US6-1, US6-2, US6-7, US6-8, US6-9, SC-005, FR-014;
research.md §9)."""

import pytest

from app import permissions
from app.models import Account, Contact

OWNER_MESSAGE = "Choose an owner from the list."

REAL_CAN = permissions.can


@pytest.fixture
def me(make_user):
    return make_user(full_name="Aiko Tanaka")


@pytest.fixture
def headers(me, auth_header):
    return auth_header(me)


def _owner_id(db, account_id):
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    return db.get(Account, account_id).owner_id


# ---------------------------------------------------------------------------
# Owner on create (US6-1, SC-005)


def test_owner_id_in_create_body_is_ignored(client, db, me, headers, make_user):
    other = make_user()
    response = client.post(
        "/api/accounts", json={"name": "Kobe", "owner_id": other.id}, headers=headers
    )
    assert response.status_code == 201
    body = response.json()
    assert body["owner"]["id"] == me.id
    assert _owner_id(db, body["id"]) == me.id


# ---------------------------------------------------------------------------
# Changing the owner (US6-2)


def test_change_owner_to_another_active_user(client, db, me, headers, make_account, make_user):
    new_owner = make_user(full_name="Ken Sato")
    account = make_account(owner=me)
    response = client.patch(
        f"/api/accounts/{account.id}", json={"owner_id": new_owner.id}, headers=headers
    )
    assert response.status_code == 200
    assert response.json()["owner"] == {
        "id": new_owner.id, "full_name": "Ken Sato", "is_active": True
    }
    assert _owner_id(db, account.id) == new_owner.id


def test_patch_without_owner_id_keeps_the_owner(client, db, me, headers, make_account):
    account = make_account(owner=me)
    response = client.patch(f"/api/accounts/{account.id}", json={"city": "Kobe"}, headers=headers)
    assert response.status_code == 200
    assert response.json()["owner"]["id"] == me.id


# ---------------------------------------------------------------------------
# Owner deactivated later (US6-7, spec Edge Cases)


def test_deactivated_owner_is_still_shown_and_record_editable(
    client, db, headers, make_account, make_user
):
    owner = make_user(full_name="Ken Sato")
    account = make_account(owner=owner)
    owner.is_active = False
    db.commit()

    body = client.get(f"/api/accounts/{account.id}", headers=headers).json()
    assert body["owner"] == {"id": owner.id, "full_name": "Ken Sato", "is_active": False}

    response = client.patch(
        f"/api/accounts/{account.id}", json={"phone": "078-123-4567"}, headers=headers
    )
    assert response.status_code == 200
    assert response.json()["phone"] == "078-123-4567"
    assert response.json()["owner"]["id"] == owner.id
    assert _owner_id(db, account.id) == owner.id

    listed = client.get("/api/accounts", headers=headers).json()
    assert listed[0]["owner"] == {"id": owner.id, "full_name": "Ken Sato", "is_active": False}


# ---------------------------------------------------------------------------
# Refused owners (US6-8)


def test_inactive_owner_is_refused(client, db, me, headers, make_account, make_user):
    inactive = make_user(is_active=False)
    account = make_account(owner=me, city="Kobe")
    response = client.patch(
        f"/api/accounts/{account.id}",
        json={"owner_id": inactive.id, "city": "Osaka"},
        headers=headers,
    )
    assert response.status_code == 422
    assert response.json()["error"]["fields"] == {"owner_id": OWNER_MESSAGE}
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    saved = db.get(Account, account.id)
    assert saved.owner_id == me.id
    assert saved.city == "Kobe"  # nothing changed


def test_unknown_owner_is_refused(client, db, me, headers, make_account):
    account = make_account(owner=me)
    response = client.patch(
        f"/api/accounts/{account.id}", json={"owner_id": 999999}, headers=headers
    )
    assert response.status_code == 422
    assert response.json()["error"]["fields"] == {"owner_id": OWNER_MESSAGE}
    assert _owner_id(db, account.id) == me.id


def test_null_owner_is_refused(client, db, me, headers, make_account):
    account = make_account(owner=me)
    response = client.patch(
        f"/api/accounts/{account.id}", json={"owner_id": None}, headers=headers
    )
    assert response.status_code == 422
    assert response.json()["error"]["fields"] == {"owner_id": "This field cannot be empty."}
    assert _owner_id(db, account.id) == me.id


# ---------------------------------------------------------------------------
# No edit right (US6-9)


def test_owner_change_refused_without_edit_right(
    client, db, me, headers, make_account, make_user, monkeypatch
):
    new_owner = make_user()
    account = make_account(owner=me)

    def can(user, action, object_type, record=None):
        if action == "edit" and object_type == "account":
            return False
        return REAL_CAN(user, action, object_type, record)

    monkeypatch.setattr(permissions, "can", can)

    response = client.patch(
        f"/api/accounts/{account.id}", json={"owner_id": new_owner.id}, headers=headers
    )
    assert response.status_code == 403
    assert response.json() == {
        "error": {"code": "forbidden", "message": "You do not have permission to do this."}
    }
    assert _owner_id(db, account.id) == me.id


# ===========================================================================
# Contacts (phase 3, T031)


def _contact_owner_id(db, contact_id):
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    return db.get(Contact, contact_id).owner_id


def test_owner_id_in_contact_create_body_is_ignored(client, db, me, headers, make_user):
    other = make_user()
    response = client.post(
        "/api/contacts", json={"last_name": "Tanaka", "owner_id": other.id}, headers=headers
    )
    assert response.status_code == 201
    body = response.json()
    assert body["owner"]["id"] == me.id
    assert _contact_owner_id(db, body["id"]) == me.id


def test_change_contact_owner(client, db, me, headers, make_contact, make_user):
    new_owner = make_user(full_name="Ken Sato")
    contact = make_contact(owner=me)
    response = client.patch(
        f"/api/contacts/{contact.id}", json={"owner_id": new_owner.id}, headers=headers
    )
    assert response.status_code == 200
    assert response.json()["owner"] == {
        "id": new_owner.id, "full_name": "Ken Sato", "is_active": True
    }
    assert _contact_owner_id(db, contact.id) == new_owner.id


def test_inactive_contact_owner_is_refused(client, db, me, headers, make_contact, make_user):
    inactive = make_user(is_active=False)
    contact = make_contact(owner=me, job_title="Buyer")
    response = client.patch(
        f"/api/contacts/{contact.id}",
        json={"owner_id": inactive.id, "job_title": "Manager"},
        headers=headers,
    )
    assert response.status_code == 422
    assert response.json()["error"]["fields"] == {"owner_id": OWNER_MESSAGE}
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    saved = db.get(Contact, contact.id)
    assert saved.owner_id == me.id
    assert saved.job_title == "Buyer"  # nothing changed


def test_null_contact_owner_is_refused(client, db, me, headers, make_contact):
    contact = make_contact(owner=me)
    response = client.patch(
        f"/api/contacts/{contact.id}", json={"owner_id": None}, headers=headers
    )
    assert response.status_code == 422
    assert response.json()["error"]["fields"] == {"owner_id": "This field cannot be empty."}
    assert _contact_owner_id(db, contact.id) == me.id


def test_deactivated_contact_owner_is_still_shown_and_contact_editable(
    client, db, headers, make_contact, make_user
):
    owner = make_user(full_name="Ken Sato")
    contact = make_contact(owner=owner)
    owner.is_active = False
    db.commit()

    body = client.get(f"/api/contacts/{contact.id}", headers=headers).json()
    assert body["owner"] == {"id": owner.id, "full_name": "Ken Sato", "is_active": False}

    response = client.patch(
        f"/api/contacts/{contact.id}", json={"phone": "078-123-4567"}, headers=headers
    )
    assert response.status_code == 200
    assert response.json()["phone"] == "078-123-4567"
    assert response.json()["owner"]["id"] == owner.id
    assert _contact_owner_id(db, contact.id) == owner.id

    listed = client.get("/api/contacts", headers=headers).json()
    assert listed[0]["owner"] == {"id": owner.id, "full_name": "Ken Sato", "is_active": False}


def test_changing_account_owner_keeps_its_contacts_owners(
    client, db, me, headers, make_account, make_contact, make_user
):
    """FR-014: an Account's owner and its Contacts' owners are independent."""
    contact_owner = make_user()
    new_account_owner = make_user()
    account = make_account(owner=me)
    first = make_contact(owner=contact_owner, account=account)
    second = make_contact(owner=me, account=account)

    response = client.patch(
        f"/api/accounts/{account.id}", json={"owner_id": new_account_owner.id}, headers=headers
    )
    assert response.status_code == 200
    assert _contact_owner_id(db, first.id) == contact_owner.id
    assert _contact_owner_id(db, second.id) == me.id
