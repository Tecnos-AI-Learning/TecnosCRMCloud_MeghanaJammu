"""Activities of a record: list, log, delete (specs/009-activities US1, US2-6, US4-1, US6; FR-001 to
FR-010, FR-014, FR-046; contracts/api.md endpoints 46-48; research.md §1, §4, §7).

"Today" is 2026-12-21 (the `clock` fixture), never the PC's date. Field rules are in
test_activity_fields.py, permissions in test_activity_permissions.py, deletes of the record in
test_activity_cascade.py, changes at the same moment in test_activity_concurrency.py.
"""

import re
from datetime import date, datetime, timezone

import pytest
from sqlalchemy import event, func, select

from app.models import Account, Activity, Opportunity
from app.services import activity_service

API_TIME = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
NOT_FOUND = {"error": {"code": "not_found", "message": "The requested item was not found."}}
OLD = datetime(2026, 12, 1, 0, 0, 0, tzinfo=timezone.utc)


@pytest.fixture(autouse=True)
def _fixed_clock(clock):
    return clock


@pytest.fixture
def me(make_user):
    return make_user(full_name="Aiko Sato")


@pytest.fixture
def headers(me, auth_header):
    return auth_header(me)


def _list(client, headers, **params):
    response = client.get("/api/activities", params=params, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def _texts(answer):
    return [row["text"] for row in answer["activities"]]


def _log(client, headers, **body):
    body = {"type": "Call", "activity_date": "2026-12-21", "text": "Called.", **body}
    return client.post("/api/activities", json=body, headers=headers)


def _count(db):
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    return db.scalar(select(func.count()).select_from(Activity))


# ---------------------------------------------------------------------------
# Log (47)


@pytest.mark.parametrize("kind", ["account", "opportunity"])
def test_log_with_only_the_text(client, db, me, headers, make_user, make_account,
                                make_opportunity, kind):
    """US1-1, US1-2: the screen fills in the type and today; the answer is the full object."""
    ken = make_user(full_name="Ken Mori")
    make = {"account": make_account, "opportunity": make_opportunity}[kind]
    record = make(owner=ken, name="Kobe Steel")
    response = _log(client, headers, **{f"{kind}_id": record.id}, text="  Called.\nAgain. ")
    assert response.status_code == 201, response.text
    body = response.json()
    assert API_TIME.match(body.pop("created_at")) and API_TIME.match(body.pop("updated_at"))
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    saved = db.scalars(select(Activity)).one()
    assert body == {
        "id": saved.id,
        "type": "Call",
        "activity_date": "2026-12-21",
        "text": "Called.\nAgain.",
        "next_action": None,
        "due_date": None,
        "is_done": False,
        "logged_by": {"id": me.id, "full_name": "Aiko Sato"},
        "record": {
            "type": kind,
            "id": record.id,
            "name": "Kobe Steel",
            "owner": {"id": ken.id, "full_name": "Ken Mori", "is_active": True},
        },
        "allowed": {"edit": True, "delete": True},
    }
    assert getattr(saved, f"{kind}_id") == record.id
    assert (saved.account_id is None) != (saved.opportunity_id is None)


def test_log_with_every_field(client, headers, make_opportunity):
    """US1-3."""
    opportunity = make_opportunity()
    response = _log(
        client, headers, opportunity_id=opportunity.id, type="Visit", activity_date="2026-12-20",
        text="Showed the plan.", next_action="Send the offer", due_date="2026-12-28",
    )
    assert response.status_code == 201, response.text
    (row,) = _list(client, headers, opportunity_id=opportunity.id)["activities"]
    assert row == response.json()
    assert (row["type"], row["activity_date"], row["text"]) == (
        "Visit", "2026-12-20", "Showed the plan."
    )
    assert (row["next_action"], row["due_date"], row["is_done"]) == (
        "Send the offer", "2026-12-28", False
    )


@pytest.mark.parametrize("closed", [
    {"stage": "Won", "closed_date": date(2026, 12, 10), "amount": 100},
    {"stage": "Lost", "closed_date": date(2026, 12, 10), "lost_reason": "Price"},
])
def test_log_on_a_closed_opportunity_changes_nothing_of_it(
    client, db, headers, make_opportunity, closed
):
    """US1-8."""
    opportunity = make_opportunity(**closed)
    assert _log(client, headers, opportunity_id=opportunity.id).status_code == 201
    db.rollback()
    db.refresh(opportunity)
    assert (opportunity.stage, opportunity.closed_date) == (closed["stage"], date(2026, 12, 10))


@pytest.mark.parametrize("kind", ["account", "opportunity"])
def test_log_and_delete_keep_the_records_last_changed(
    client, db, headers, make_account, make_opportunity, kind
):
    """US1-22, FR-027."""
    make = {"account": make_account, "opportunity": make_opportunity}[kind]
    record = make(created_at=OLD, updated_at=OLD)
    before = record.updated_at
    logged = _log(client, headers, **{f"{kind}_id": record.id})
    assert logged.status_code == 201
    db.rollback()
    db.refresh(record)
    assert record.updated_at == before
    client.delete(f"/api/activities/{logged.json()['id']}", headers=headers)
    db.rollback()
    db.refresh(record)
    assert record.updated_at == before


def test_owner_done_and_unknown_fields_of_the_request_are_ignored(
    client, db, me, headers, make_user, make_account
):
    """US4-1, FR-007."""
    account = make_account()
    response = _log(
        client, headers, account_id=account.id, owner_id=make_user().id, is_done=True, id=999,
        logged_by=5, record={"type": "opportunity", "id": 1}, something="else",
    )
    assert response.status_code == 201, response.text
    assert response.json()["logged_by"]["id"] == me.id
    assert response.json()["record"]["id"] == account.id
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    saved = db.scalars(select(Activity)).one()
    assert (saved.owner_id, saved.is_done, saved.account_id) == (me.id, False, account.id)


def test_the_same_text_twice_makes_two_activities(client, headers, make_account):
    account = make_account()
    first, second = (_log(client, headers, account_id=account.id).json() for _ in range(2))
    ids = [row["id"] for row in _list(client, headers, account_id=account.id)["activities"]]
    assert ids == [second["id"], first["id"]]


def test_add_activity_needs_one_real_record(db, me, make_lead):
    """The guard for "exactly one record" (research.md §1): the database has none."""
    for wrong in (None, make_lead(), 5):
        with pytest.raises(ValueError):
            activity_service.add_activity(
                db, wrong, me, type="Call", activity_date=date(2026, 12, 21), text="x",
                next_action=None, due_date=None,
            )
    assert _count(db) == 0


# ---------------------------------------------------------------------------
# The Activities of a record (46)


def _at(day, hour):
    return datetime(2026, 12, day, hour, 0, 0, tzinfo=timezone.utc)


def test_newest_first(client, headers, make_account, make_activity):
    """US1-9: by date, then by the time of logging."""
    account = make_account()
    for text, day, created in [
        ("Dec 20", 20, _at(20, 1)),
        ("Dec 21, 15:00", 21, _at(21, 6)),
        ("Dec 21, 10:00", 21, _at(21, 1)),
        ("Dec 10, logged last", 10, _at(21, 8)),
    ]:
        make_activity(account=account, text=text, activity_date=date(2026, 12, day),
                      created_at=created)
    assert _texts(_list(client, headers, account_id=account.id)) == [
        "Dec 21, 15:00", "Dec 21, 10:00", "Dec 20", "Dec 10, logged last"
    ]


def test_same_date_and_time_the_later_one_first(client, headers, make_account, make_activity):
    account = make_account()
    for text in ("first", "second", "third"):
        make_activity(account=account, text=text, created_at=_at(21, 1))
    assert _texts(_list(client, headers, account_id=account.id)) == ["third", "second", "first"]


def test_an_account_shows_its_own_and_its_opportunities_activities(
    client, headers, make_account, make_opportunity, make_activity
):
    """US1-10, and nothing of another Account."""
    account = make_account(name="Kobe Steel")
    renewal = make_opportunity(account=account, name="Renewal")
    line = make_opportunity(account=account, name="Line 2")
    make_activity(account=account, text="own", activity_date=date(2026, 12, 18))
    make_activity(opportunity=renewal, text="renewal", activity_date=date(2026, 12, 20))
    make_activity(opportunity=line, text="line", activity_date=date(2026, 12, 19))
    make_activity(text="another Account")
    make_activity(opportunity=make_opportunity(), text="another Opportunity")

    answer = _list(client, headers, account_id=account.id)
    assert (answer["record"]["type"], answer["record"]["name"]) == ("account", "Kobe Steel")
    assert [(r["text"], r["record"]["type"], r["record"]["name"]) for r in answer["activities"]] == [
        ("renewal", "opportunity", "Renewal"),
        ("line", "opportunity", "Line 2"),
        ("own", "account", "Kobe Steel"),
    ]


def test_an_opportunity_shows_only_its_own(
    client, headers, make_account, make_opportunity, make_activity
):
    """US1-11."""
    account = make_account()
    one, two = make_opportunity(account=account), make_opportunity(account=account)
    make_activity(account=account, text="of the Account")
    make_activity(opportunity=one, text="one")
    make_activity(opportunity=two, text="two")
    assert _texts(_list(client, headers, opportunity_id=one.id)) == ["one"]


def test_a_moved_opportunity_takes_its_activities_along(
    client, headers, make_account, make_opportunity, make_activity
):
    """US1-12."""
    old, new = make_account(), make_account()
    opportunity = make_opportunity(account=old)
    make_activity(opportunity=opportunity, text="moves")
    make_activity(account=old, text="stays")
    moved = client.patch(
        f"/api/opportunities/{opportunity.id}",
        json={"opened_stage": "New", "account_id": new.id}, headers=headers,
    )
    assert moved.status_code == 200, moved.text
    assert _texts(_list(client, headers, account_id=old.id)) == ["stays"]
    assert _texts(_list(client, headers, account_id=new.id)) == ["moves"]


@pytest.mark.parametrize("is_active", [True, False])
@pytest.mark.parametrize("kind", ["account", "opportunity"])
def test_a_record_without_activities_still_has_its_owner(
    client, headers, make_user, make_account, make_opportunity, kind, is_active
):
    """US1-13, US2-6: the form needs the owner before the first Activity exists."""
    ken = make_user(full_name="Ken Mori", is_active=is_active)
    make = {"account": make_account, "opportunity": make_opportunity}[kind]
    record = make(owner=ken, name="Quiet one")
    assert _list(client, headers, **{f"{kind}_id": record.id}) == {
        "record": {
            "type": kind,
            "id": record.id,
            "name": "Quiet one",
            "owner": {"id": ken.id, "full_name": "Ken Mori", "is_active": is_active},
        },
        "activities": [],
    }


def test_each_activity_names_the_owner_of_its_own_record(
    client, headers, make_user, make_account, make_opportunity, make_activity
):
    """An Opportunity of Ken on an Account of Yui."""
    yui, ken = make_user(full_name="Yui Abe"), make_user(full_name="Ken Mori")
    account = make_account(owner=yui)
    make_activity(opportunity=make_opportunity(owner=ken, account=account))
    answer = _list(client, headers, account_id=account.id)
    assert answer["record"]["owner"]["full_name"] == "Yui Abe"
    assert answer["activities"][0]["record"]["owner"]["full_name"] == "Ken Mori"


@pytest.mark.parametrize("number", [5, 12])
def test_the_answer_has_every_activity(client, headers, make_account, make_activity, me, number):
    """US1-23 to US1-25: the screen shows 5 and "Show all (N)"; 46 always sends all."""
    account = make_account()
    for _ in range(number):
        make_activity(owner=me, account=account)
    assert len(_list(client, headers, account_id=account.id)["activities"]) == number


def test_an_inactive_person_who_logged_is_still_named(
    client, headers, make_user, make_account, make_activity
):
    account = make_account()
    make_activity(owner=make_user(full_name="Old Colleague", is_active=False), account=account)
    (row,) = _list(client, headers, account_id=account.id)["activities"]
    assert row["logged_by"]["full_name"] == "Old Colleague"
    assert set(row["logged_by"]) == {"id", "full_name"}


def test_the_number_of_queries_does_not_grow(
    client, headers, make_user, make_account, make_opportunity, make_activity, test_engine
):
    """research.md §7: 3 Activities on 2 Opportunities, then 30 on 8, with more owners and
    people who logged: the same number of database statements."""

    def _account_with(opportunities, activities):
        account = make_account()
        records = [{"account": account}] + [
            {"opportunity": make_opportunity(owner=make_user(), account=account)}
            for _ in range(opportunities)
        ]
        for n in range(activities):
            make_activity(owner=make_user(), **records[n % len(records)])
        return account.id

    def _statements_for(account_id, expected):
        statements = []

        def _record(conn, cursor, statement, parameters, context, executemany):
            statements.append(statement)

        event.listen(test_engine, "before_cursor_execute", _record)
        try:
            answer = _list(client, headers, account_id=account_id)
        finally:
            event.remove(test_engine, "before_cursor_execute", _record)
        assert len(answer["activities"]) == expected
        return len(statements)

    small, large = _account_with(2, 3), _account_with(8, 30)
    assert _statements_for(large, 30) == _statements_for(small, 3)


# ---------------------------------------------------------------------------
# Delete (48)


@pytest.mark.parametrize("logged_by_me", [True, False])
def test_delete_an_activity(
    client, db, me, headers, make_opportunity, make_activity, logged_by_me
):
    """US6-1, US6-2: for good, also one that another user logged; nothing else goes."""
    opportunity = make_opportunity()
    kept = make_activity(opportunity=opportunity, text="kept")
    gone = make_activity(owner=me if logged_by_me else None, opportunity=opportunity)
    gone_id = gone.id
    response = client.delete(f"/api/activities/{gone_id}", headers=headers)
    assert (response.status_code, response.content) == (204, b"")
    assert _texts(_list(client, headers, opportunity_id=opportunity.id)) == ["kept"]
    db.rollback()
    assert db.scalars(select(Activity.id)).all() == [kept.id]
    assert db.scalar(select(func.count()).select_from(Opportunity)) == 1
    assert db.scalar(select(func.count()).select_from(Account)) == 1

    again = client.delete(f"/api/activities/{gone_id}", headers=headers)
    assert (again.status_code, again.json()) == (404, NOT_FOUND)
