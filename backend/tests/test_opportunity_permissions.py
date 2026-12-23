"""Every Opportunity endpoint asks the central permission check (003 US6-4..US6-7, US1-5,
FR-014, FR-029, FR-030, SC-006; contracts/api.md "Permission check"; research.md §1).

Phase 2 (T023): endpoints 23, 24, 26, 27, 28. Phase 3 (T044): 30, 31, 32 (Won, Lost, reopen).
Phase 4 (T058): 29 (move) joins the 30-32 tests, and the board (25) is at the end of this file.
The fixtures spy, refuse and hide (conftest.py) replace permissions.can / require /
visible_records to record the calls, refuse an action or hide records. This works because the
app calls them through the module (`permissions.require(...)`).
"""

from datetime import date

import pytest
from sqlalchemy import func, select

from app import clock as app_clock
from app.models import Opportunity

FORBIDDEN = {"error": {"code": "forbidden", "message": "You do not have permission to do this."}}
NOT_FOUND = {"error": {"code": "not_found", "message": "The requested item was not found."}}
ACCOUNT_MESSAGE = "Choose an Account from the list."

VISIBLE_OPPORTUNITY = ("visible_records", None, "opportunity")
VISIBLE_ACCOUNT = ("visible_records", None, "account")
VISIBLE_USER = ("visible_records", None, "user")


@pytest.fixture
def me(make_user):
    return make_user()


@pytest.fixture
def headers(me, auth_header):
    return auth_header(me)


def _assert_calls_include(calls, expected):
    for call in expected:
        assert call in calls, f"missing permission call {call}; recorded: {calls}"


def _count(db):
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    return db.scalar(select(func.count()).select_from(Opportunity))


def _saved(db, opportunity_id):
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    return db.get(Opportunity, opportunity_id)


def _new_body(account):
    return {"name": "Kobe", "account_id": account.id, "expected_close_date": "2027-01-20"}


# ---------------------------------------------------------------------------
# The calls of contracts/api.md "Permission check" (US6-4, FR-029, SC-006)


@pytest.mark.parametrize("query", ["", "?q=kobe", "?account_id=ACCOUNT"])
def test_23_list_calls(client, headers, make_opportunity, spy, query):
    opportunity = make_opportunity(name="Kobe")
    query = query.replace("ACCOUNT", str(opportunity.account_id))
    spy.clear()
    assert client.get(f"/api/opportunities{query}", headers=headers).status_code == 200
    _assert_calls_include(spy, [("require", "read", "opportunity"), VISIBLE_OPPORTUNITY])


def test_24_create_calls(client, headers, make_account, spy):
    account = make_account()
    spy.clear()
    response = client.post("/api/opportunities", json=_new_body(account), headers=headers)
    assert response.status_code == 201
    required = ("require", "create", "opportunity")
    _assert_calls_include(spy, [required, VISIBLE_ACCOUNT])
    assert spy.index(required) < spy.index(VISIBLE_ACCOUNT)


@pytest.mark.parametrize(
    ("method", "action", "body"),
    [
        ("GET", "read", None),
        ("PATCH", "edit", {"opened_stage": "New", "description": "Changed"}),
        ("DELETE", "delete", None),
    ],
)
def test_26_27_28_one_record_calls_in_order(
    client, headers, make_opportunity, spy, method, action, body
):
    opportunity = make_opportunity()
    spy.clear()
    response = client.request(
        method, f"/api/opportunities/{opportunity.id}", json=body, headers=headers
    )
    assert response.status_code < 300, response.text
    required = ("require", action, "opportunity")
    _assert_calls_include(spy, [VISIBLE_OPPORTUNITY, required])
    assert spy.index(VISIBLE_OPPORTUNITY) < spy.index(required)  # 404 is decided before 403


def test_27_owner_change_checks_the_user_through_visible_records(
    client, headers, make_opportunity, make_user, spy
):
    opportunity = make_opportunity()
    new_owner = make_user()
    spy.clear()
    response = client.patch(
        f"/api/opportunities/{opportunity.id}",
        json={"opened_stage": "New", "owner_id": new_owner.id},
        headers=headers,
    )
    assert response.status_code == 200
    required = ("require", "edit", "opportunity")
    _assert_calls_include(spy, [required, VISIBLE_USER])
    assert spy.index(required) < spy.index(VISIBLE_USER)


def test_27_account_change_checks_the_account_through_visible_records(
    client, headers, make_opportunity, make_account, spy
):
    opportunity = make_opportunity()
    account = make_account()
    spy.clear()
    response = client.patch(
        f"/api/opportunities/{opportunity.id}",
        json={"opened_stage": "New", "account_id": account.id},
        headers=headers,
    )
    assert response.status_code == 200
    required = ("require", "edit", "opportunity")
    _assert_calls_include(spy, [required, VISIBLE_ACCOUNT])
    assert spy.index(required) < spy.index(VISIBLE_ACCOUNT)


def test_23_list_checks_accounts_with_one_query(
    client, headers, make_account, make_opportunity, spy
):
    """research.md §1: 5 Opportunities on 3 Accounts, ONE visible_records(..., "account")."""
    accounts = [make_account() for _ in range(3)]
    for n in range(5):
        make_opportunity(account=accounts[n % 3])
    spy.clear()
    listed = client.get("/api/opportunities", headers=headers).json()
    assert len(listed) == 5
    assert spy.count(VISIBLE_ACCOUNT) == 1
    assert {item["account"]["id"] for item in listed} == {a.id for a in accounts}


def test_23_account_filter_checks_the_account_with_one_query(
    client, headers, make_account, make_opportunity, spy
):
    account = make_account()
    for _ in range(3):
        make_opportunity(account=account)
    spy.clear()
    section = client.get(f"/api/opportunities?account_id={account.id}", headers=headers)
    assert len(section.json()) == 3
    assert spy.count(VISIBLE_ACCOUNT) == 1


# ---------------------------------------------------------------------------
# Refused (US6-5): 403 forbidden, nothing created, changed or deleted


def test_refused_list(client, headers, make_opportunity, refuse):
    opportunity = make_opportunity()
    refuse("opportunity")
    for query in ("", "?q=Test", f"?account_id={opportunity.account_id}"):
        response = client.get(f"/api/opportunities{query}", headers=headers)
        assert response.status_code == 403
        assert response.json() == FORBIDDEN


def test_refused_create(client, db, headers, make_account, refuse):
    account = make_account()
    refuse("opportunity")
    response = client.post("/api/opportunities", json=_new_body(account), headers=headers)
    assert response.status_code == 403
    assert response.json() == FORBIDDEN
    assert _count(db) == 0


def test_refused_read(client, headers, make_opportunity, refuse):
    opportunity = make_opportunity()
    refuse("opportunity")
    response = client.get(f"/api/opportunities/{opportunity.id}", headers=headers)
    assert response.status_code == 403
    assert response.json() == FORBIDDEN


def test_refused_edit(client, db, headers, make_opportunity, refuse):
    opportunity = make_opportunity(name="Kept")
    refuse("opportunity")
    response = client.patch(
        f"/api/opportunities/{opportunity.id}",
        json={"opened_stage": "New", "name": "Changed"},
        headers=headers,
    )
    assert response.status_code == 403
    assert response.json() == FORBIDDEN
    assert _saved(db, opportunity.id).name == "Kept"


def test_refused_delete(client, db, headers, make_opportunity, refuse):
    opportunity = make_opportunity()
    refuse("opportunity")
    response = client.delete(f"/api/opportunities/{opportunity.id}", headers=headers)
    assert response.status_code == 403
    assert response.json() == FORBIDDEN
    assert _count(db) == 1


def test_refused_edit_comes_before_the_field_checks(client, db, headers, make_opportunity, refuse):
    """403 before 422: an unknown Account is not reported when the edit itself is refused."""
    opportunity = make_opportunity()
    refuse("opportunity", "edit")
    response = client.patch(
        f"/api/opportunities/{opportunity.id}",
        json={"opened_stage": "New", "account_id": 999999},
        headers=headers,
    )
    assert response.status_code == 403
    assert response.json() == FORBIDDEN


def test_refusing_only_edit_still_allows_reading(client, headers, make_opportunity, refuse):
    opportunity = make_opportunity()
    refuse("opportunity", "edit")
    assert client.get("/api/opportunities", headers=headers).status_code == 200
    assert client.get(f"/api/opportunities/{opportunity.id}", headers=headers).status_code == 200
    response = client.patch(
        f"/api/opportunities/{opportunity.id}",
        json={"opened_stage": "New", "description": "Changed"},
        headers=headers,
    )
    assert response.status_code == 403


# ---------------------------------------------------------------------------
# Hidden Opportunities (US6-6, FR-030)


def test_hidden_opportunities_are_left_out_of_lists(
    client, headers, make_account, make_opportunity, hide
):
    account = make_account()
    shown = make_opportunity(account=account, name="Kobe shown")
    hidden = make_opportunity(account=account, name="Kobe hidden")
    hide("opportunity", ids=[hidden.id])

    for query in ("", "?q=kobe", f"?account_id={account.id}"):
        listed = client.get(f"/api/opportunities{query}", headers=headers).json()
        assert [item["id"] for item in listed] == [shown.id], query


@pytest.mark.parametrize("method", ["GET", "PATCH", "DELETE"])
def test_hidden_opportunity_is_not_found(client, db, headers, make_opportunity, hide, method):
    opportunity = make_opportunity(name="Kept")
    hide("opportunity")
    response = client.request(
        method,
        f"/api/opportunities/{opportunity.id}",
        json={"opened_stage": "New", "name": "Changed"},
        headers=headers,
    )
    assert response.status_code == 404
    assert response.json() == NOT_FOUND
    saved = _saved(db, opportunity.id)
    assert saved is not None and saved.name == "Kept"


# ---------------------------------------------------------------------------
# Hidden Accounts (US6-7, US1-5, FR-014; research.md §1)


def test_hidden_account_is_null_in_list_and_page(
    client, headers, make_account, make_opportunity, hide
):
    shown = make_account(name="Shown")
    hidden = make_account(name="Hidden")
    with_shown = make_opportunity(account=shown)
    with_hidden = make_opportunity(account=hidden)
    hide("account", ids=[hidden.id])

    response = client.get("/api/opportunities", headers=headers)
    listed = {item["id"]: item for item in response.json()}
    assert listed[with_shown.id]["account"] == {"id": shown.id, "name": "Shown"}
    assert listed[with_hidden.id]["account"] is None
    body = client.get(f"/api/opportunities/{with_hidden.id}", headers=headers).json()
    assert body["account"] is None


def test_patch_of_other_fields_keeps_a_hidden_account(
    client, db, headers, make_account, make_opportunity, hide
):
    hidden = make_account()
    opportunity = make_opportunity(account=hidden)
    hide("account", ids=[hidden.id])
    response = client.patch(
        f"/api/opportunities/{opportunity.id}",
        json={"opened_stage": "New", "name": "Renamed", "amount": 5},
        headers=headers,
    )
    assert response.status_code == 200
    assert response.json()["account"] is None  # not shown ...
    saved = _saved(db, opportunity.id)
    assert saved.account_id == hidden.id  # ... but still linked
    assert saved.name == "Renamed"


def test_account_filter_of_a_hidden_account_gives_empty_list(
    client, headers, make_account, make_opportunity, hide
):
    """A hidden Account looks like an unknown one: [] even for Opportunities the user may
    see (research.md §1, contracts/api.md "Query parameters")."""
    hidden = make_account()
    make_opportunity(account=hidden)
    hide("account", ids=[hidden.id])
    assert client.get(f"/api/opportunities?account_id={hidden.id}", headers=headers).json() == []
    assert client.get("/api/opportunities?account_id=999999", headers=headers).json() == []


def test_hidden_account_cannot_be_chosen(
    client, db, headers, make_account, make_opportunity, hide
):
    shown = make_account()
    hidden = make_account()
    opportunity = make_opportunity(account=shown)
    hide("account", ids=[hidden.id])

    response = client.post("/api/opportunities", json=_new_body(hidden), headers=headers)
    assert response.status_code == 422
    assert response.json()["error"]["fields"] == {"account_id": ACCOUNT_MESSAGE}
    assert _count(db) == 1  # only the existing one

    response = client.patch(
        f"/api/opportunities/{opportunity.id}",
        json={"opened_stage": "New", "account_id": hidden.id},
        headers=headers,
    )
    assert response.status_code == 422
    assert response.json()["error"]["fields"] == {"account_id": ACCOUNT_MESSAGE}
    assert _saved(db, opportunity.id).account_id == shown.id


# ===========================================================================
# Move, Won, Lost, reopen: endpoints 29 (phase 4, T058), 30, 31, 32 (phase 3, T044). They
# count as edits (FR-029): visible_records(opportunity) (404) first, then
# require(edit, opportunity, record) (403).

# action -> (fields of the Opportunity to make, request body)
STAGE_ACTIONS = {
    "move": ({}, {"stage": "Discovery"}),
    "won": ({"amount": 1000}, None),
    "lost": ({}, {"lost_reason": "Price"}),
    "reopen": (
        {"stage": "Won", "amount": 1000, "closed_date": date(2026, 12, 1)},
        {"stage": "New"},
    ),
}


@pytest.mark.parametrize("action", sorted(STAGE_ACTIONS))
def test_29_to_32_calls_in_order(client, headers, make_opportunity, spy, action):
    made_with, body = STAGE_ACTIONS[action]
    opportunity = make_opportunity(**made_with)
    spy.clear()
    response = client.post(
        f"/api/opportunities/{opportunity.id}/{action}", json=body, headers=headers
    )
    assert response.status_code == 200, response.text
    required = ("require", "edit", "opportunity")
    _assert_calls_include(spy, [VISIBLE_OPPORTUNITY, required])
    assert spy.index(VISIBLE_OPPORTUNITY) < spy.index(required)  # 404 is decided before 403


@pytest.mark.parametrize("refused", [None, "edit"], ids=["every-action", "edit-only"])
@pytest.mark.parametrize("action", sorted(STAGE_ACTIONS))
def test_29_to_32_refused(client, db, headers, make_opportunity, refuse, action, refused):
    made_with, body = STAGE_ACTIONS[action]
    opportunity = make_opportunity(**made_with)
    stage_before = opportunity.stage
    refuse("opportunity", refused)
    response = client.post(
        f"/api/opportunities/{opportunity.id}/{action}", json=body, headers=headers
    )
    assert response.status_code == 403
    assert response.json() == FORBIDDEN
    saved = _saved(db, opportunity.id)
    assert (saved.stage, saved.closed_date, saved.lost_reason) == (
        stage_before,
        made_with.get("closed_date"),
        None,
    )


@pytest.mark.parametrize("action", sorted(STAGE_ACTIONS))
def test_29_to_32_hidden_is_not_found(client, db, headers, make_opportunity, hide, action):
    made_with, body = STAGE_ACTIONS[action]
    opportunity = make_opportunity(**made_with)
    stage_before = opportunity.stage
    hide("opportunity")
    response = client.post(
        f"/api/opportunities/{opportunity.id}/{action}", json=body, headers=headers
    )
    assert response.status_code == 404
    assert response.json() == NOT_FOUND
    saved = _saved(db, opportunity.id)
    assert (saved.stage, saved.closed_date) == (stage_before, made_with.get("closed_date"))


# ===========================================================================
# The board: endpoint 25 (phase 4, T058; US6-4..US6-7, FR-029, FR-030, SC-006; research.md
# §1, §12). require(read, opportunity) and visible_records(opportunity) BEFORE the 30-day
# window, "mine" and the sorting; the Account names of every card in ONE visible_records.


def _board(client, headers, view):
    response = client.get(f"/api/opportunities/board?view={view}", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


@pytest.mark.parametrize("view", ["all", "mine"])
def test_25_board_calls(client, me, headers, make_account, make_opportunity, spy, view):
    """5 cards on 3 Accounts: ONE visible_records(..., "account", ...) for the whole board."""
    accounts = [make_account() for _ in range(3)]
    for n in range(5):
        make_opportunity(owner=me, account=accounts[n % 3], stage=("New", "Proposal")[n % 2])
    spy.clear()
    board = _board(client, headers, view)
    assert sum(column["count"] for column in board["columns"]) == 5
    _assert_calls_include(spy, [("require", "read", "opportunity"), VISIBLE_OPPORTUNITY])
    assert spy.index(("require", "read", "opportunity")) < spy.index(VISIBLE_OPPORTUNITY)
    assert spy.count(VISIBLE_OPPORTUNITY) == 1
    assert spy.count(VISIBLE_ACCOUNT) == 1


@pytest.mark.parametrize("view", ["all", "mine"])
def test_25_refused_board(client, headers, make_opportunity, refuse, view):
    make_opportunity()
    refuse("opportunity")
    response = client.get(f"/api/opportunities/board?view={view}", headers=headers)
    assert response.status_code == 403
    assert response.json() == FORBIDDEN


@pytest.mark.parametrize("view", ["all", "mine"])
def test_25_hidden_opportunities_are_left_out_of_columns_counts_and_totals(
    client, me, headers, make_opportunity, hide, view
):
    shown = make_opportunity(owner=me, stage="Proposal", amount=100)
    hidden_open = make_opportunity(owner=me, stage="Proposal", amount=5000)
    hidden_won = make_opportunity(
        owner=me, stage="Won", amount=7000, closed_date=app_clock.today_jst()
    )
    hide("opportunity", ids=[hidden_open.id, hidden_won.id])
    board = _board(client, headers, view)
    columns = {column["stage"]: column for column in board["columns"]}
    assert [card["id"] for card in columns["Proposal"]["cards"]] == [shown.id]
    assert (columns["Proposal"]["count"], columns["Proposal"]["total"]) == (1, 100)
    assert (columns["Won"]["count"], columns["Won"]["total"], columns["Won"]["cards"]) == (0, 0, [])
    every_id = {card["id"] for column in board["columns"] for card in column["cards"]}
    assert every_id == {shown.id}


def test_25_hidden_account_is_null_on_a_card(
    client, headers, make_account, make_opportunity, hide
):
    shown = make_account(name="Shown")
    hidden = make_account(name="Hidden")
    with_shown = make_opportunity(account=shown)
    with_hidden = make_opportunity(account=hidden)
    hide("account", ids=[hidden.id])
    cards = {card["id"]: card for card in _board(client, headers, "all")["columns"][0]["cards"]}
    assert cards[with_shown.id]["account"] == {"id": shown.id, "name": "Shown"}
    assert cards[with_hidden.id]["account"] is None
