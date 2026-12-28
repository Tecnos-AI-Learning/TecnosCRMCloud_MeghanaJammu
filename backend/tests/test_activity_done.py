"""Done and Not done (specs/009-activities US2-1 to US2-5, FR-016, FR-027; contracts/api.md endpoints
49 and 50).

"Today" is 2026-12-21 (the `clock` fixture), never the PC's date. Permissions are in
test_activity_permissions.py, changes at the same moment in test_activity_concurrency.py.
"""

from datetime import date, datetime, timezone

import pytest

from app.models import Activity

NOT_FOUND = {"error": {"code": "not_found", "message": "The requested item was not found."}}
NO_NEXT_ACTION = {
    "error": {"code": "activity_no_next_action", "message": "This Activity has no next action."}
}
OLD = datetime(2026, 12, 1, 0, 0, 0, tzinfo=timezone.utc)
FOLLOW_UP = {"next_action": "Send the offer", "due_date": date(2026, 12, 28)}
# path, the state it saves
ACTIONS = [("done", True), ("not-done", False)]


@pytest.fixture(autouse=True)
def _fixed_clock(clock):
    return clock


@pytest.fixture
def headers(make_user, auth_header):
    return auth_header(make_user(full_name="Aiko Sato"))


def _mark(client, headers, activity_id, action):
    return client.post(f"/api/activities/{activity_id}/{action}", headers=headers)


def _list(client, headers, **params):
    response = client.get("/api/activities", params=params, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()["activities"]


def _fresh(db, record):
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    db.refresh(record)
    return record


@pytest.mark.parametrize("kind", ["account", "opportunity"])
def test_done_and_back(client, db, headers, make_user, make_account, make_opportunity,
                       make_activity, kind):
    """US2-1, US2-2: only `is_done` and `updated_at` change; the answer is the full object."""
    make = {"account": make_account, "opportunity": make_opportunity}[kind]
    record = make(owner=make_user(full_name="Ken Mori", is_active=False), name="Kobe Steel")
    activity = make_activity(created_at=OLD, updated_at=OLD, **{kind: record}, **FOLLOW_UP)
    (before,) = _list(client, headers, **{f"{kind}_id": record.id})
    assert before["is_done"] is False

    for action, is_done in ACTIONS:
        response = _mark(client, headers, activity.id, action)
        assert response.status_code == 200, response.text
        answer = response.json()
        assert answer == {**before, "is_done": is_done, "updated_at": "2026-12-21T09:00:00Z"}
        assert answer["record"]["owner"]["is_active"] is False
        assert _list(client, headers, **{f"{kind}_id": record.id}) == [answer]
        assert _fresh(db, activity).is_done is is_done


@pytest.mark.parametrize(("action", "is_done"), ACTIONS)
def test_the_same_state_again_saves_nothing(
    client, db, headers, make_activity, clock, action, is_done
):
    """US2-5: no error, and also the Activity's updated_at stays."""
    activity = make_activity(is_done=is_done, created_at=OLD, updated_at=OLD, **FOLLOW_UP)
    before = activity.updated_at
    for _ in range(2):
        clock.advance(minutes=5)
        response = _mark(client, headers, activity.id, action)
        assert response.status_code == 200, response.text
        assert response.json()["is_done"] is is_done
        assert response.json()["updated_at"] == "2026-12-01T00:00:00Z"
    assert _fresh(db, activity).updated_at == before


@pytest.mark.parametrize(("action", "is_done"), ACTIONS)
def test_without_a_next_action(client, db, headers, make_activity, action, is_done):
    """US2-3: refused also for the state it already has; nothing changes."""
    activity = make_activity(created_at=OLD, updated_at=OLD)
    before = activity.updated_at
    response = _mark(client, headers, activity.id, action)
    assert (response.status_code, response.json()) == (409, NO_NEXT_ACTION)
    _fresh(db, activity)
    assert (activity.is_done, activity.updated_at) == (False, before)


def test_next_action_emptied_by_someone_else(client, db, headers, make_activity):
    """Edge case: the page still offers "Done"."""
    activity = make_activity(**FOLLOW_UP)
    assert _list(client, headers, account_id=activity.account_id)[0]["next_action"]
    activity.next_action = activity.due_date = None
    db.commit()
    response = _mark(client, headers, activity.id, "done")
    assert (response.status_code, response.json()) == (409, NO_NEXT_ACTION)


def test_done_on_the_accounts_page_is_done_on_the_opportunity(
    client, headers, make_opportunity, make_activity
):
    """US2-4."""
    opportunity = make_opportunity()
    make_activity(opportunity=opportunity, **FOLLOW_UP)
    (row,) = _list(client, headers, account_id=opportunity.account_id)
    answer = _mark(client, headers, row["id"], "done").json()
    assert answer["record"]["type"] == "opportunity"
    assert _list(client, headers, account_id=opportunity.account_id) == [answer]
    assert _list(client, headers, opportunity_id=opportunity.id) == [answer]


def test_done_by_two_users(client, headers, make_user, auth_header, make_activity):
    """US2-5: the second one gets no error."""
    activity = make_activity(**FOLLOW_UP)
    for action, is_done in ACTIONS:
        for user_headers in (headers, auth_header(make_user())):
            response = _mark(client, user_headers, activity.id, action)
            assert (response.status_code, response.json()["is_done"]) == (200, is_done)


@pytest.mark.parametrize("closed", [
    {"stage": "Won", "closed_date": date(2026, 12, 10), "amount": 100},
    {"stage": "Lost", "closed_date": date(2026, 12, 10), "lost_reason": "Price"},
])
def test_done_on_a_closed_opportunity(client, headers, make_opportunity, make_activity, closed):
    """FR-017: a follow-up of a closed deal stays one until it is done."""
    activity = make_activity(opportunity=make_opportunity(**closed), **FOLLOW_UP)
    assert _mark(client, headers, activity.id, "done").json()["is_done"] is True


@pytest.mark.parametrize("kind", ["account", "opportunity"])
def test_the_records_last_changed_stays(
    client, db, headers, make_account, make_opportunity, make_activity, kind
):
    """FR-027; for an Opportunity also its Account's."""
    make = {"account": make_account, "opportunity": make_opportunity}[kind]
    account = make_account(created_at=OLD, updated_at=OLD)
    extra = {"account": account} if kind == "opportunity" else {}
    record = make(created_at=OLD, updated_at=OLD, **extra)
    activity = make_activity(**{kind: record}, **FOLLOW_UP)
    before = record.updated_at
    for action, _ in ACTIONS:
        assert _mark(client, headers, activity.id, action).status_code == 200
        assert _fresh(db, record).updated_at == before
        assert _fresh(db, account).updated_at == before


@pytest.mark.parametrize("action", ["done", "not-done"])
@pytest.mark.parametrize("activity_id", [0, -1, 999_999, 2_147_483_648, 10**30])
def test_an_unknown_id(client, headers, activity_id, action):
    response = _mark(client, headers, activity_id, action)
    assert (response.status_code, response.json()) == (404, NOT_FOUND)


def test_only_this_activity_changes(client, db, headers, make_account, make_activity):
    account = make_account()
    other, this = (make_activity(account=account, **FOLLOW_UP) for _ in range(2))
    assert _mark(client, headers, this.id, "done").status_code == 200
    db.rollback()
    assert (db.get(Activity, other.id).is_done, db.get(Activity, this.id).is_done) == (False, True)
