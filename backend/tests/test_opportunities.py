"""Opportunities (003): the model's Account foreign key (phase 1, T017); create, read, edit,
list, search, delete and owner (phase 2, T018; spec US1, US4-1, US4-7, US5-1 API part,
US6-1..US6-3, US6-8, FR-001..FR-006, FR-012, FR-014, FR-028; contracts/api.md endpoints
23, 24, 26, 27, 28; research.md §1, §8, §11).

Rows are read again after db.rollback() (MySQL REPEATABLE READ, research.md §9). Tests that
check is_overdue use the `clock` fixture (today = 2026-12-21 in Japan), never the PC's date.
"""

import re
from datetime import date, timedelta
from decimal import Decimal

import pymysql
import pytest
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError

from app import clock as app_clock
from app.errors import AppError
from app.models import ROLE_ADMINISTRATOR, Account, Base, Opportunity
from app.models.opportunity import ACCOUNT_FK_NAME
from app.services import opportunity_service

API_TIME = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
ACCOUNT_MESSAGE = "Choose an Account from the list."
OWNER_MESSAGE = "Choose an owner from the list."
NOT_FOUND = {"error": {"code": "not_found", "message": "The requested item was not found."}}

SUMMARY_KEYS = {
    "id", "name", "account", "stage", "probability", "is_closed", "amount",
    "expected_close_date", "closed_date", "is_overdue", "owner", "allowed",
}
OUT_KEYS = SUMMARY_KEYS | {
    "currency_code", "lost_reason", "lost_note", "description", "created_at", "updated_at",
    "forecast",
}


@pytest.fixture
def me(make_user):
    return make_user(full_name="Aiko Tanaka")


@pytest.fixture
def headers(me, auth_header):
    return auth_header(me)


def _saved(db, opportunity_id):
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    return db.get(Opportunity, opportunity_id)


def _count(db):
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    return db.scalar(select(func.count()).select_from(Opportunity))


def _field_error(response, field):
    assert response.status_code == 422, response.text
    body = response.json()["error"]
    assert body["code"] == "validation_error"
    return body["fields"][field]


def _ids(response):
    assert response.status_code == 200, response.text
    return [item["id"] for item in response.json()]


def _create(client, headers, account, **body):
    body = {
        "name": "Kobe Steel renewal",
        "account_id": account.id,
        "expected_close_date": "2027-01-20",
        **body,
    }
    return client.post("/api/opportunities", json=body, headers=headers)


# ---------------------------------------------------------------------------
# Model (phase 1, T017)


def test_account_foreign_key_is_named_and_restricts_delete():
    """research.md §10, FR-015: the Account delete recognises the database's refusal by
    this name, so the model (used by create_all in the tests) and migration 0003 must give
    the foreign key exactly this name, with ON DELETE RESTRICT."""
    table = Base.metadata.tables["opportunities"]
    (fk,) = table.c.account_id.foreign_keys
    assert fk.constraint.name == ACCOUNT_FK_NAME == "fk_opportunities_account_id_accounts"
    assert fk.ondelete == "RESTRICT"
    assert fk.column.table.name == "accounts"
    assert table.c.account_id.nullable is False


def test_make_opportunity_saves_values_exactly_as_given(db, make_opportunity, make_account):
    """The T010 fixture: defaults, and a Won one with a closed date made directly."""
    plain = make_opportunity()
    assert plain.stage == "New"
    assert plain.expected_close_date == date(2027, 1, 20)
    assert plain.currency_code == "JPY"
    assert plain.amount is None
    assert plain.closed_date is None

    account = make_account()
    won = make_opportunity(
        account=account, stage="Won", amount=1200000, closed_date=date(2026, 12, 1)
    )
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    saved = db.get(Opportunity, won.id)
    assert saved.account_id == account.id
    assert (saved.stage, saved.amount, saved.closed_date) == (
        "Won",
        Decimal("1200000.00"),
        date(2026, 12, 1),
    )


# ---------------------------------------------------------------------------
# Create (US1-1, US1-2, US6-1, US3-8 create part)


def test_create_with_the_required_fields_only(client, me, headers, make_account):
    account = make_account(name="Kobe Steel Works")
    response = _create(client, headers, account)
    assert response.status_code == 201, response.text
    body = response.json()
    assert set(body) == OUT_KEYS
    assert body["name"] == "Kobe Steel renewal"
    assert body["account"] == {"id": account.id, "name": "Kobe Steel Works"}
    assert body["stage"] == "New"
    assert body["probability"] == 10
    assert body["is_closed"] is False
    assert body["amount"] is None
    assert body["currency_code"] == "JPY"
    assert body["expected_close_date"] == "2027-01-20"
    assert body["closed_date"] is None
    assert body["lost_reason"] is None and body["lost_note"] is None
    assert body["description"] is None
    assert body["owner"] == {"id": me.id, "full_name": "Aiko Tanaka", "is_active": True}


def test_create_with_every_field(client, headers, make_account):
    account = make_account()
    response = _create(
        client,
        headers,
        account,
        stage="Proposal",
        amount=1200000,
        currency_code="JPY",
        description="  Three-year renewal.  ",
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["stage"] == "Proposal"
    assert body["probability"] == 50
    assert body["amount"] == 1200000
    assert type(body["amount"]) is int  # a whole JSON number, not "1200000.00"
    assert body["description"] == "Three-year renewal."


def test_create_ignores_owner_and_closed_date_in_the_body(
    client, db, me, headers, make_account, make_user
):
    other = make_user()
    response = _create(
        client, headers, make_account(), owner_id=other.id, closed_date="2026-12-01"
    )
    assert response.status_code == 201
    body = response.json()
    assert body["owner"]["id"] == me.id
    assert body["closed_date"] is None
    saved = _saved(db, body["id"])
    assert (saved.owner_id, saved.closed_date) == (me.id, None)


def test_two_opportunities_may_have_the_same_name(client, headers, make_account):
    account = make_account()
    assert _create(client, headers, account).status_code == 201
    assert _create(client, headers, account).status_code == 201


# ---------------------------------------------------------------------------
# Overdue (US1-8, FR-012, spec Edge Cases): clock fixture, today = 2026-12-21 (JST)


def test_past_date_is_saved_and_overdue(client, headers, make_account, clock):
    response = _create(client, headers, make_account(), expected_close_date="2026-11-30")
    assert response.status_code == 201
    assert response.json()["expected_close_date"] == "2026-11-30"
    assert response.json()["is_overdue"] is True


def test_yesterday_is_overdue_and_today_is_not(client, headers, make_opportunity, clock):
    today = app_clock.today_jst()
    yesterday_one = make_opportunity(expected_close_date=today - timedelta(days=1))
    today_one = make_opportunity(expected_close_date=today)
    tomorrow_one = make_opportunity(expected_close_date=today + timedelta(days=1))

    listed = {o["id"]: o for o in client.get("/api/opportunities", headers=headers).json()}
    assert listed[yesterday_one.id]["is_overdue"] is True
    assert listed[today_one.id]["is_overdue"] is False
    assert listed[tomorrow_one.id]["is_overdue"] is False
    page = client.get(f"/api/opportunities/{yesterday_one.id}", headers=headers).json()
    assert page["is_overdue"] is True


def test_overdue_follows_the_date_in_japan(client, headers, make_opportunity, clock):
    """15:30 UTC on Dec 21 is already Dec 22 in Japan: Dec 21 is then overdue."""
    opportunity = make_opportunity(expected_close_date=date(2026, 12, 21))
    clock.now = clock.now.replace(hour=14, minute=59)  # 23:59 JST, Dec 21
    assert client.get(f"/api/opportunities/{opportunity.id}", headers=headers).json()[
        "is_overdue"
    ] is False
    clock.now = clock.now.replace(hour=15, minute=30)  # 00:30 JST, Dec 22
    assert client.get(f"/api/opportunities/{opportunity.id}", headers=headers).json()[
        "is_overdue"
    ] is True


def test_closed_ones_are_never_overdue(client, headers, make_opportunity, clock):
    past = app_clock.today_jst() - timedelta(days=10)
    won = make_opportunity(stage="Won", amount=5, expected_close_date=past, closed_date=past)
    lost = make_opportunity(
        stage="Lost", lost_reason="Price", expected_close_date=past, closed_date=past
    )
    listed = {o["id"]: o for o in client.get("/api/opportunities", headers=headers).json()}
    assert listed[won.id]["is_overdue"] is False
    assert listed[lost.id]["is_overdue"] is False


# ---------------------------------------------------------------------------
# One Opportunity (US1-11, FR-002)


def test_get_shows_every_field_owner_and_times(
    client, headers, make_account, make_opportunity, make_user
):
    owner = make_user(full_name="Ken Sato")
    account = make_account(name="Osaka Foods")
    opportunity = make_opportunity(
        owner=owner,
        account=account,
        name="Osaka Foods trial",
        stage="Lost",
        amount=Decimal("250000"),
        expected_close_date=date(2026, 12, 25),
        closed_date=date(2026, 12, 20),
        lost_reason="Other",
        lost_note="Moved to a local supplier.",
        description="Pilot for one store.",
    )
    response = client.get(f"/api/opportunities/{opportunity.id}", headers=headers)
    assert response.status_code == 200
    body = response.json()
    assert set(body) == OUT_KEYS
    assert body["account"] == {"id": account.id, "name": "Osaka Foods"}
    assert (body["stage"], body["probability"], body["is_closed"]) == ("Lost", 0, True)
    assert body["amount"] == 250000
    assert body["expected_close_date"] == "2026-12-25"
    assert body["closed_date"] == "2026-12-20"
    assert body["lost_reason"] == "Other"
    assert body["lost_note"] == "Moved to a local supplier."
    assert body["description"] == "Pilot for one store."
    assert body["owner"] == {"id": owner.id, "full_name": "Ken Sato", "is_active": True}
    assert API_TIME.match(body["created_at"])
    assert API_TIME.match(body["updated_at"])


def test_amount_zero_is_a_real_amount(client, headers, make_opportunity):
    opportunity = make_opportunity(amount=0)
    assert client.get(f"/api/opportunities/{opportunity.id}", headers=headers).json()[
        "amount"
    ] == 0


@pytest.mark.parametrize("method", ["GET", "PATCH", "DELETE"])
def test_unknown_id_is_not_found(client, headers, method):
    response = client.request(
        method, "/api/opportunities/999999", json={"opened_stage": "New"}, headers=headers
    )
    assert response.status_code == 404
    assert response.json() == NOT_FOUND


# ---------------------------------------------------------------------------
# List (US1-12, FR-005; spec Edge Cases sorting)


def test_list_open_first_then_closed_each_by_date_name_and_id(
    client, headers, make_opportunity
):
    d1, d2 = date(2027, 1, 10), date(2027, 2, 1)
    open_late = make_opportunity(name="Alpha", expected_close_date=d2, stage="Proposal")
    open_b = make_opportunity(name="beta", expected_close_date=d1)
    open_a_upper = make_opportunity(name="Alpha", expected_close_date=d1, stage="Discovery")
    open_a_again = make_opportunity(name="alpha", expected_close_date=d1)
    won_early = make_opportunity(
        name="Won one", stage="Won", amount=1, expected_close_date=date(2026, 1, 1),
        closed_date=date(2026, 12, 1),
    )
    lost_mid = make_opportunity(
        name="Lost one", stage="Lost", lost_reason="Price", expected_close_date=d1,
        closed_date=date(2026, 12, 1),
    )

    assert _ids(client.get("/api/opportunities", headers=headers)) == [
        open_a_upper.id,  # d1, "Alpha" and "alpha" equal ignoring case: creation order
        open_a_again.id,
        open_b.id,
        open_late.id,
        won_early.id,  # closed ones after every open one, even with an earlier date
        lost_mid.id,
    ]


def test_list_items_are_summaries(client, headers, make_opportunity, make_user):
    owner = make_user(full_name="Ken Sato")
    opportunity = make_opportunity(owner=owner, amount=1200000, stage="Negotiation")
    (item,) = client.get("/api/opportunities", headers=headers).json()
    assert set(item) == SUMMARY_KEYS
    assert item["id"] == opportunity.id
    assert (item["stage"], item["probability"], item["amount"]) == ("Negotiation", 75, 1200000)
    assert item["owner"] == {"id": owner.id, "full_name": "Ken Sato"}
    assert item["account"]["id"] == opportunity.account_id


def test_list_empty(client, headers):
    assert client.get("/api/opportunities", headers=headers).json() == []


# ---------------------------------------------------------------------------
# Search (US1-13, FR-006)


def test_search_by_part_of_the_name_keeps_the_list_order(client, headers, make_opportunity):
    kobe_steel = make_opportunity(name="Kobe Steel renewal", expected_close_date=date(2027, 3, 1))
    make_opportunity(name="Osaka Foods trial")
    kobe_bakery = make_opportunity(name="kobe bakery POS", expected_close_date=date(2027, 2, 1))

    def search(text):
        return _ids(client.get("/api/opportunities", params={"q": text}, headers=headers))

    expected = [kobe_bakery.id, kobe_steel.id]
    assert search("kobe") == expected
    assert search("  kobe  ") == expected
    assert search("KOBE") == expected
    assert len(search("")) == 3
    assert len(search("   ")) == 3
    assert search("nothing") == []


@pytest.mark.parametrize("text", ["%", "_", "/"])
def test_search_wildcards_are_literal(client, headers, make_opportunity, text):
    with_char = make_opportunity(name=f"Deal {text} one")
    make_opportunity(name="Deal plain")
    response = client.get("/api/opportunities", params={"q": text}, headers=headers)
    assert _ids(response) == [with_char.id]


# ---------------------------------------------------------------------------
# An Account's section: ?account_id= (US5-1 API part, FR-027, FR-012)


def test_account_filter_gives_only_that_accounts_opportunities(
    client, headers, make_account, make_opportunity, clock
):
    account = make_account(name="Kobe Steel Works")
    other = make_account()
    today = app_clock.today_jst()
    closed = make_opportunity(
        account=account, stage="Won", amount=1, expected_close_date=today - timedelta(days=50),
        closed_date=today,
    )
    later = make_opportunity(account=account, expected_close_date=today + timedelta(days=5))
    overdue = make_opportunity(account=account, expected_close_date=today - timedelta(days=1))
    make_opportunity(account=other)

    response = client.get(f"/api/opportunities?account_id={account.id}", headers=headers)
    assert _ids(response) == [overdue.id, later.id, closed.id]
    items = response.json()
    assert [item["is_overdue"] for item in items] == [True, False, False]
    assert all(
        item["account"] == {"id": account.id, "name": "Kobe Steel Works"} for item in items
    )


def test_account_filter_of_an_unknown_account_is_empty(client, headers, make_opportunity):
    make_opportunity()
    assert client.get("/api/opportunities?account_id=999999", headers=headers).json() == []


# ---------------------------------------------------------------------------
# Edit (US1-9, US1-15)


def test_patch_changes_the_fields_sent_and_keeps_the_owner(
    client, db, headers, make_account, make_opportunity, make_user
):
    owner = make_user()
    opportunity = make_opportunity(owner=owner, name="Old", amount=100)
    new_account = make_account(name="Osaka Foods")

    response = client.patch(
        f"/api/opportunities/{opportunity.id}",
        json={
            "opened_stage": "New",
            "name": "  New name  ",
            "account_id": new_account.id,
            "stage": "Negotiation",
            "amount": "1,200,000",
            "expected_close_date": "2027-03-31",
            "description": "Updated.",
        },
        headers=headers,
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["name"] == "New name"
    assert body["account"] == {"id": new_account.id, "name": "Osaka Foods"}
    assert (body["stage"], body["probability"]) == ("Negotiation", 75)
    assert body["amount"] == 1200000
    assert body["expected_close_date"] == "2027-03-31"
    assert body["description"] == "Updated."
    assert body["owner"]["id"] == owner.id
    saved = _saved(db, opportunity.id)
    assert (saved.owner_id, saved.account_id, saved.stage) == (
        owner.id,
        new_account.id,
        "Negotiation",
    )


def test_patch_with_only_opened_stage_changes_nothing(client, db, headers, make_opportunity):
    opportunity = make_opportunity(name="Same", amount=5, description="Kept")
    response = client.patch(
        f"/api/opportunities/{opportunity.id}", json={"opened_stage": "New"}, headers=headers
    )
    assert response.status_code == 200
    saved = _saved(db, opportunity.id)
    assert (saved.name, saved.amount, saved.description) == ("Same", Decimal("5.00"), "Kept")


@pytest.mark.parametrize("empty", [None, ""])
def test_amount_emptied_on_an_open_one_is_stored_empty(
    client, db, headers, make_opportunity, empty
):
    opportunity = make_opportunity(amount=500)
    response = client.patch(
        f"/api/opportunities/{opportunity.id}",
        json={"opened_stage": "New", "amount": empty},
        headers=headers,
    )
    assert response.status_code == 200
    assert response.json()["amount"] is None
    assert _saved(db, opportunity.id).amount is None  # empty, not 0


def test_description_emptied_is_stored_empty(client, db, headers, make_opportunity):
    opportunity = make_opportunity(description="Old")
    response = client.patch(
        f"/api/opportunities/{opportunity.id}",
        json={"opened_stage": "New", "description": "   "},
        headers=headers,
    )
    assert response.status_code == 200
    assert _saved(db, opportunity.id).description is None


def test_patch_never_changes_closed_date_or_currency(client, db, headers, make_opportunity):
    opportunity = make_opportunity()
    response = client.patch(
        f"/api/opportunities/{opportunity.id}",
        json={"opened_stage": "New", "closed_date": "2026-12-01", "currency_code": "JPY"},
        headers=headers,
    )
    assert response.status_code == 200
    saved = _saved(db, opportunity.id)
    assert (saved.closed_date, saved.currency_code) == (None, "JPY")


# ---------------------------------------------------------------------------
# Owner (US6-2, US6-3, US6-8, FR-028)


def test_owner_change_to_an_active_user(client, db, headers, make_opportunity, make_user):
    opportunity = make_opportunity()
    new_owner = make_user(full_name="Ken Sato")
    response = client.patch(
        f"/api/opportunities/{opportunity.id}",
        json={"opened_stage": "New", "owner_id": new_owner.id},
        headers=headers,
    )
    assert response.status_code == 200
    assert response.json()["owner"] == {
        "id": new_owner.id, "full_name": "Ken Sato", "is_active": True
    }
    assert _saved(db, opportunity.id).owner_id == new_owner.id


def test_owner_change_on_a_closed_one(client, db, headers, make_opportunity, make_user):
    won = make_opportunity(stage="Won", amount=1, closed_date=date(2026, 12, 1))
    new_owner = make_user()
    response = client.patch(
        f"/api/opportunities/{won.id}",
        json={"opened_stage": "Won", "owner_id": new_owner.id},
        headers=headers,
    )
    assert response.status_code == 200
    assert _saved(db, won.id).owner_id == new_owner.id


@pytest.mark.parametrize("kind", ["inactive", "unknown"])
def test_owner_change_to_an_inactive_or_unknown_user_is_refused(
    client, db, headers, make_opportunity, make_user, kind
):
    owner = make_user()
    opportunity = make_opportunity(owner=owner, name="Kept")
    owner_id = make_user(is_active=False).id if kind == "inactive" else 999999
    response = client.patch(
        f"/api/opportunities/{opportunity.id}",
        json={"opened_stage": "New", "owner_id": owner_id, "name": "Changed"},
        headers=headers,
    )
    assert _field_error(response, "owner_id") == OWNER_MESSAGE
    saved = _saved(db, opportunity.id)
    assert (saved.owner_id, saved.name) == (owner.id, "Kept")  # nothing saved


def test_owner_null_is_refused(client, headers, make_opportunity):
    opportunity = make_opportunity()
    response = client.patch(
        f"/api/opportunities/{opportunity.id}",
        json={"opened_stage": "New", "owner_id": None},
        headers=headers,
    )
    assert _field_error(response, "owner_id") == "This field cannot be empty."


def test_deactivated_owner_is_still_shown_and_the_opportunity_editable(
    client, db, headers, make_opportunity, make_user
):
    owner = make_user(full_name="Former Colleague")
    opportunity = make_opportunity(owner=owner)
    owner.is_active = False
    db.commit()

    body = client.get(f"/api/opportunities/{opportunity.id}", headers=headers).json()
    assert body["owner"] == {"id": owner.id, "full_name": "Former Colleague", "is_active": False}
    response = client.patch(
        f"/api/opportunities/{opportunity.id}",
        json={"opened_stage": "New", "description": "Still editable"},
        headers=headers,
    )
    assert response.status_code == 200
    assert response.json()["owner"]["id"] == owner.id  # the owner is kept


# ---------------------------------------------------------------------------
# Delete (US4-1, US4-7, FR-004)


def test_delete_removes_it_and_keeps_the_account(
    client, db, headers, make_account, make_opportunity
):
    account = make_account(name="Kobe Steel Works")
    opportunity = make_opportunity(account=account)
    kept = make_opportunity(account=account)

    response = client.delete(f"/api/opportunities/{opportunity.id}", headers=headers)
    assert response.status_code == 204
    assert response.content == b""
    assert _ids(client.get("/api/opportunities", headers=headers)) == [kept.id]
    section = client.get(f"/api/opportunities?account_id={account.id}", headers=headers)
    assert _ids(section) == [kept.id]
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    assert db.get(Account, account.id).name == "Kobe Steel Works"


@pytest.mark.parametrize("method", ["GET", "PATCH", "DELETE"])
def test_deleted_opportunity_is_not_found(client, db, headers, make_opportunity, method):
    """US4-7, US3-21 API: deleted by someone else, then opened, edited or deleted."""
    opportunity = make_opportunity()
    assert client.delete(f"/api/opportunities/{opportunity.id}", headers=headers).status_code == 204
    response = client.request(
        method,
        f"/api/opportunities/{opportunity.id}",
        json={"opened_stage": "New", "name": "Changed"},
        headers=headers,
    )
    assert response.status_code == 404
    assert response.json() == NOT_FOUND
    assert _count(db) == 0  # nothing created


# ---------------------------------------------------------------------------
# Account deleted between the check and the save (spec Edge Cases; research.md §11)


@pytest.mark.parametrize("method", ["POST", "PATCH"])
def test_account_deleted_between_check_and_save_is_refused(
    client, db, headers, make_account, make_opportunity, monkeypatch, TestSession, method
):
    """The Account passes _check_account and is deleted (by another user, in another
    session) before the commit: the foreign key refuses the save with MySQL error 1452,
    and the answer is 422 account_id, nothing saved."""
    first_account = make_account()
    existing = make_opportunity(account=first_account, description="Kept")
    chosen = make_account()
    real_check = opportunity_service._check_account

    def check_then_delete(db_, user, account_id):
        real_check(db_, user, account_id)
        with TestSession() as other:  # another user's request, in its own session
            other.execute(delete(Account).where(Account.id == account_id))
            other.commit()

    monkeypatch.setattr(opportunity_service, "_check_account", check_then_delete)

    if method == "POST":
        response = _create(client, headers, chosen)
    else:
        response = client.patch(
            f"/api/opportunities/{existing.id}",
            json={"opened_stage": "New", "account_id": chosen.id, "description": "Changed"},
            headers=headers,
        )
    assert _field_error(response, "account_id") == ACCOUNT_MESSAGE
    assert _count(db) == 1  # only the existing Opportunity
    saved = _saved(db, existing.id)
    assert (saved.account_id, saved.description) == (first_account.id, "Kept")


# Unit tests of the 1452 check (research.md §11)


def _integrity_error(code, constraint):
    message = (
        "Cannot add or update a child row: a foreign key constraint fails "
        f"(`tecnos`.`opportunities`, CONSTRAINT `{constraint}` FOREIGN KEY (`account_id`) "
        "REFERENCES `accounts` (`id`) ON DELETE RESTRICT)"
    )
    return IntegrityError("INSERT INTO opportunities ...", {}, pymysql.err.IntegrityError(code, message))


@pytest.mark.parametrize(
    ("code", "constraint", "ours"),
    [
        (1452, ACCOUNT_FK_NAME, True),
        (1452, "fk_leads_account_id_accounts", False),  # another constraint
        (1451, ACCOUNT_FK_NAME, False),  # the Account delete's error, not a save's
        (1062, ACCOUNT_FK_NAME, False),  # another error number
    ],
)
def test_account_missing_error_is_recognised_only_for_1452_and_our_name(
    code, constraint, ours
):
    assert opportunity_service.is_account_missing_error(_integrity_error(code, constraint)) is ours


class _FailingSession:
    def __init__(self, error):
        self.error = error
        self.rolled_back = False

    def commit(self):
        raise self.error

    def rollback(self):
        self.rolled_back = True


def test_our_error_becomes_422_only_when_account_id_was_sent():
    session = _FailingSession(_integrity_error(1452, ACCOUNT_FK_NAME))
    with pytest.raises(AppError) as exc:
        opportunity_service._commit(session, account_id_sent=True)
    assert exc.value.status == 422
    assert exc.value.fields == {"account_id": ACCOUNT_MESSAGE}
    assert session.rolled_back

    session = _FailingSession(_integrity_error(1452, ACCOUNT_FK_NAME))
    with pytest.raises(IntegrityError):
        opportunity_service._commit(session, account_id_sent=False)
    assert session.rolled_back


@pytest.mark.parametrize(
    ("code", "constraint"), [(1452, "fk_other_account_id_accounts"), (1451, ACCOUNT_FK_NAME)]
)
def test_other_integrity_errors_are_raised_unchanged(code, constraint):
    session = _FailingSession(_integrity_error(code, constraint))
    with pytest.raises(IntegrityError):
        opportunity_service._commit(session, account_id_sent=True)
    assert session.rolled_back


@pytest.mark.parametrize("failing_step", ["flush", "commit"])
@pytest.mark.parametrize(
    ("code", "constraint", "ours"),
    [(1452, ACCOUNT_FK_NAME, True), (1452, "fk_other_account_id_accounts", False)],
)
def test_create_answers_an_error_from_the_flush_as_one_from_the_commit(
    monkeypatch, failing_step, code, constraint, ours
):
    """004 research.md §4, correction B: after the create split the INSERT runs at the
    flush inside add_opportunity. An IntegrityError there is answered exactly as one from
    the commit: 422 account_id when it is ours (1452 naming ACCOUNT_FK_NAME), otherwise
    raised unchanged."""
    from types import SimpleNamespace

    from app.schemas.opportunity import OpportunityCreate

    error = _integrity_error(code, constraint)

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

    monkeypatch.setattr(
        opportunity_service, "_check_account", lambda db_, user, account_id: None
    )
    # 005: the answer is built before the commit, and the fake session cannot read data.
    monkeypatch.setattr(opportunity_service, "to_out", lambda db_, user, opportunity: None)
    session = FakeSession()
    user = SimpleNamespace(id=1, is_active=True, role=ROLE_ADMINISTRATOR)
    data = OpportunityCreate(
        name="Kobe Steel renewal", account_id=7, expected_close_date="2027-01-20"
    )

    if ours:
        with pytest.raises(AppError) as exc:
            opportunity_service.create_opportunity(session, user, data)
        assert exc.value.status == 422
        assert exc.value.fields == {"account_id": ACCOUNT_MESSAGE}
    else:
        with pytest.raises(IntegrityError) as exc:
            opportunity_service.create_opportunity(session, user, data)
        assert exc.value is error
    assert session.rolled_back
