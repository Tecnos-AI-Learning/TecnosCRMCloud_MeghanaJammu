"""Deleting an Account (14) or an Opportunity (28) deletes its Activities (specs/009-activities
US1-17, US1-18, US1-21, US4-9; FR-012, SC-008; research.md §1). The database does it, in the same
statement (ON DELETE CASCADE)."""

import pytest
from sqlalchemy import inspect, select

from app.models import Account, Activity, Contact, Opportunity

# Written out here, not imported: the names of data-model.md.
FOREIGN_KEYS = {
    "fk_activities_account_id_accounts": ("account_id", "accounts"),
    "fk_activities_opportunity_id_opportunities": ("opportunity_id", "opportunities"),
}


@pytest.fixture
def headers(make_user, auth_header):
    return auth_header(make_user())


def _ids(db, model):
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    return set(db.scalars(select(model.id)))


def test_the_two_foreign_keys_cascade(db, test_engine):
    found = {fk["name"]: fk for fk in inspect(test_engine).get_foreign_keys("activities")}
    for name, (column, table) in FOREIGN_KEYS.items():
        assert found[name]["constrained_columns"] == [column]
        assert found[name]["referred_table"] == table
        assert found[name]["options"].get("ondelete") == "CASCADE"
        model_fk = next(fk for fk in Activity.__table__.foreign_keys if fk.name == name)
        assert model_fk.ondelete == "CASCADE"


def test_delete_an_opportunity_with_activities_of_several_users(
    client, db, headers, make_account, make_opportunity, make_activity
):
    """US1-17, US4-9: whoever logged them. The Account's own Activities and those of its other
    Opportunity are kept."""
    account = make_account()
    gone, other = make_opportunity(account=account), make_opportunity(account=account)
    for _ in range(3):
        make_activity(opportunity=gone)  # each time a new user
    kept = {make_activity(account=account).id, make_activity(opportunity=other).id}
    gone_id, other_id = gone.id, other.id

    assert client.delete(f"/api/opportunities/{gone_id}", headers=headers).status_code == 204
    assert _ids(db, Activity) == kept
    assert _ids(db, Opportunity) == {other_id}
    assert _ids(db, Account) == {account.id}


def test_delete_an_account_keeps_its_contacts(
    client, db, headers, make_account, make_contact, make_activity
):
    """US1-18."""
    account = make_account()
    account_id = account.id
    contacts = {make_contact(account=account).id for _ in range(2)}
    for _ in range(3):
        make_activity(account=account)
    kept = make_activity().id  # another Account's

    assert client.delete(f"/api/accounts/{account_id}", headers=headers).status_code == 204
    assert _ids(db, Activity) == {kept}
    assert account_id not in _ids(db, Account)
    assert _ids(db, Contact) == contacts
    assert set(db.scalars(select(Contact.account_id))) == {None}


def test_a_refused_account_delete_deletes_no_activity(
    client, db, headers, make_account, make_opportunity, make_activity
):
    """US1-21."""
    account = make_account()
    opportunity = make_opportunity(account=account)
    kept = {make_activity(account=account).id, make_activity(opportunity=opportunity).id}
    response = client.delete(f"/api/accounts/{account.id}", headers=headers)
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "account_has_opportunities"
    assert _ids(db, Activity) == kept
    assert len(_ids(db, Account)) == len(_ids(db, Opportunity)) == 1


@pytest.mark.parametrize("kind", ["account", "opportunity"])
def test_hidden_activities_go_too_and_no_question_is_asked_about_them(
    client, db, headers, make_account, make_opportunity, make_activity, refuse, hide, kind
):
    """US4-9: the right to delete the record is enough, also when the check refuses or hides
    every Activity. None is left without a record (SC-008)."""
    record = {"account": make_account, "opportunity": make_opportunity}[kind]()
    make_activity(**{kind: record})
    refuse("activity")
    hide("activity")
    path = {"account": "accounts", "opportunity": "opportunities"}[kind]
    assert client.delete(f"/api/{path}/{record.id}", headers=headers).status_code == 204
    assert _ids(db, Activity) == set()
