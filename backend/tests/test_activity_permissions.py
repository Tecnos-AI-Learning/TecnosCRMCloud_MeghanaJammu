"""The permission rule of an Activity: it follows its Account or Opportunity (specs/009-activities
US4-3..US4-7, FR-037, FR-042; research.md §2).

Phase 1 (T007): the rule itself, by calling permissions.can / require / visible_records. Phase 2
(T016) added the endpoints 46-48 at the end of this file and phase 3 (T027) 49 and 50; phase 4
(T034) added 51, and phase 5 (T039) 52. The fixtures spy, refuse and hide (conftest.py) replace
the functions of the permissions module; the rule calls them through the module's own names, so
they also reach its inner calls.
"""

from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from sqlalchemy import select

from app import permissions
from app.errors import AppError
from app.models import Activity
from app.models.user import ROLE_SALES_MANAGER, ROLE_SALES_REP

ACTIONS = ["read", "create", "edit", "delete"]
CHANGES = ["create", "edit", "delete"]
KINDS = ["account", "opportunity"]

# What each action on an Activity asks on its record (FR-037).
ASKED = {"read": "read", "create": "edit", "edit": "edit", "delete": "edit"}


@pytest.fixture
def me(make_user):
    return make_user(full_name="Aiko Sato")


@pytest.fixture
def records(make_account, make_opportunity):
    """One Account and one Opportunity of other users, by kind."""
    return {"account": make_account(), "opportunity": make_opportunity()}


def _visible(db, user):
    """The ids of the Activities the user may see."""
    return set(db.scalars(permissions.visible_records(user, "activity", select(Activity.id))))


# ---------------------------------------------------------------------------
# can / require with the record


@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize("action", ACTIONS)
def test_active_user_may_do_everything(me, records, kind, action):
    assert permissions.can(me, action, "activity", records[kind]) is True
    permissions.require(me, action, "activity", records[kind])  # does not raise


@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize("action", ACTIONS)
def test_each_action_asks_for_the_right_on_the_record(me, records, spy, kind, action):
    permissions.can(me, action, "activity", records[kind])
    # Exactly one question, about the record's own kind; never about the other kind.
    assert spy == [("can", action, "activity"), ("can", ASKED[action], kind)]


@pytest.mark.parametrize("kind", KINDS)
def test_the_record_itself_is_passed_on(me, records, monkeypatch, kind):
    """005 decides by the record (its owner), so the inner question must carry it."""
    asked = []
    real_can = permissions.can

    def can(user, action, object_type, record=None):
        asked.append((object_type, record))
        return real_can(user, action, object_type, record)

    monkeypatch.setattr(permissions, "can", can)
    permissions.can(me, "edit", "activity", records[kind])
    assert asked[-1][0] == kind
    assert asked[-1][1] is records[kind]


@pytest.mark.parametrize("kind", KINDS)
def test_without_the_right_to_edit_the_record_only_read_is_left(me, records, refuse, kind):
    """US4-6, US4-7: may see the record, may not edit it."""
    refuse(kind, "edit")
    assert permissions.can(me, "read", "activity", records[kind]) is True
    for action in CHANGES:
        assert permissions.can(me, action, "activity", records[kind]) is False
        with pytest.raises(AppError) as info:
            permissions.require(me, action, "activity", records[kind])
        assert (info.value.status, info.value.code) == (403, "forbidden")


def test_a_refused_kind_does_not_change_the_other_kind(me, records, refuse):
    refuse("opportunity", "edit")
    for action in ACTIONS:
        assert permissions.can(me, action, "activity", records["account"]) is True


@pytest.mark.parametrize("kind", KINDS)
def test_the_rights_to_create_or_delete_the_record_do_not_matter(me, records, refuse, kind):
    """A user who may edit but not delete a record (the Sales Rep of 005) may delete its
    Activities."""
    refuse(kind, "delete")
    assert permissions.can(me, "delete", "activity", records[kind]) is True
    refuse(kind, "create")
    assert permissions.can(me, "create", "activity", records[kind]) is True


@pytest.mark.parametrize("kind", KINDS)
def test_without_the_right_to_read_the_record(me, records, refuse, kind):
    refuse(kind, "read")
    assert permissions.can(me, "read", "activity", records[kind]) is False


@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize("action", ACTIONS)
def test_inactive_or_no_user_is_refused(make_user, records, kind, action):
    inactive = make_user(is_active=False)
    assert permissions.can(inactive, action, "activity", records[kind]) is False
    assert permissions.can(None, action, "activity", records[kind]) is False


# ---------------------------------------------------------------------------
# can / require without a record


@pytest.mark.parametrize("action", CHANGES)
def test_a_change_without_a_record_is_always_refused(me, action):
    assert permissions.can(me, action, "activity") is False
    with pytest.raises(AppError) as info:
        permissions.require(me, action, "activity")
    assert (info.value.status, info.value.code) == (403, "forbidden")


def test_read_without_a_record_asks_for_both_kinds(me, spy):
    assert permissions.can(me, "read", "activity") is True
    assert spy == [
        ("can", "read", "activity"),
        ("can", "read", "account"),
        ("can", "read", "opportunity"),
    ]


@pytest.mark.parametrize("kind", KINDS)
def test_read_without_a_record_needs_both_kinds(me, refuse, kind):
    refuse(kind, "read")
    assert permissions.can(me, "read", "activity") is False


def test_read_without_a_record_for_an_inactive_or_no_user(make_user):
    assert permissions.can(make_user(is_active=False), "read", "activity") is False
    assert permissions.can(None, "read", "activity") is False


# ---------------------------------------------------------------------------
# Programming mistakes: ValueError


@pytest.mark.parametrize("action", ACTIONS)
def test_a_wrong_kind_of_record_is_a_programming_error(
    me, make_activity, make_contact, make_lead, action
):
    wrong = [make_activity(), make_contact(), make_lead(), me, SimpleNamespace(id=1), 5, "account"]
    for record in wrong:
        with pytest.raises(ValueError):
            permissions.can(me, action, "activity", record)
        with pytest.raises(ValueError):
            permissions.require(me, action, "activity", record)


def test_a_wrong_kind_of_record_is_an_error_for_an_inactive_user_too(make_user, make_activity):
    with pytest.raises(ValueError):
        permissions.can(make_user(is_active=False), "read", "activity", make_activity())


def test_an_unknown_action_is_a_programming_error(me, records):
    with pytest.raises(ValueError):
        permissions.can(me, "done", "activity", records["account"])


# ---------------------------------------------------------------------------
# visible_records


@pytest.fixture
def scene(make_user, make_account, make_opportunity, make_activity):
    """An Account with an Activity of its own and two Opportunities with one Activity each, and
    another Account with an Opportunity, with one Activity each."""
    account, other_account = make_account(), make_account()
    first = make_opportunity(account=account)
    second = make_opportunity(account=account)
    other = make_opportunity(account=other_account)
    return SimpleNamespace(
        account=account,
        first=first,
        second=second,
        on_account=make_activity(account=account).id,
        on_first=make_activity(opportunity=first).id,
        on_second=make_activity(opportunity=second).id,
        on_other_account=make_activity(account=other_account).id,
        on_other=make_activity(opportunity=other).id,
    )


def _all(scene):
    return {
        scene.on_account,
        scene.on_first,
        scene.on_second,
        scene.on_other_account,
        scene.on_other,
    }


def test_an_active_user_sees_every_activity_once(db, me, scene):
    rows = db.scalars(permissions.visible_records(me, "activity", select(Activity.id))).all()
    assert sorted(rows) == sorted(_all(scene))


def test_visible_records_asks_for_both_kinds(me, spy):
    permissions.visible_records(me, "activity", select(Activity))
    assert spy == [
        ("visible_records", None, "activity"),
        ("visible_records", None, "account"),
        ("visible_records", None, "opportunity"),
    ]


def test_a_filter_of_the_query_is_kept(db, me, scene):
    query = select(Activity.id).where(Activity.account_id == scene.account.id)
    rows = db.scalars(permissions.visible_records(me, "activity", query)).all()
    assert rows == [scene.on_account]


def test_a_hidden_account_hides_exactly_its_own_activities(db, me, scene, hide):
    """US4-3 and US4-5: the Activities of its visible Opportunities are still seen."""
    hide("account", [scene.account.id])
    assert _visible(db, me) == _all(scene) - {scene.on_account}


def test_a_hidden_opportunity_hides_exactly_its_activities(db, me, scene, hide):
    """US4-4: an Account with a visible and a hidden Opportunity."""
    hide("opportunity", [scene.second.id])
    assert _visible(db, me) == _all(scene) - {scene.on_second}


def test_hiding_a_whole_kind(db, me, scene, hide):
    hide("opportunity")
    assert _visible(db, me) == {scene.on_account, scene.on_other_account}
    hide("account")  # replaces the first hide
    assert _visible(db, me) == {scene.on_first, scene.on_second, scene.on_other}


def test_logging_an_activity_gives_no_right_to_see_it(db, me, make_account, make_activity, hide):
    """FR-037: the record decides, never the user who logged the Activity."""
    account = make_account()
    make_activity(owner=me, account=account)
    hide("account", [account.id])
    assert _visible(db, me) == set()


def test_an_inactive_or_no_user_sees_none(db, scene, make_user):
    assert _visible(db, make_user(is_active=False)) == set()
    assert _visible(db, None) == set()


# ---------------------------------------------------------------------------
# The make_activity fixture (T005)


def test_make_activity_defaults(make_activity):
    activity = make_activity()
    assert activity.account_id is not None
    assert activity.opportunity_id is None
    assert (activity.type, activity.activity_date) == ("Call", date(2026, 12, 21))
    assert (activity.next_action, activity.due_date, activity.is_done) == (None, None, False)


def test_make_activity_saves_values_as_given(me, make_opportunity, make_activity):
    opportunity = make_opportunity()
    activity = make_activity(owner=me, opportunity=opportunity, activity_date=date(1990, 1, 2))
    assert (activity.owner_id, activity.account_id) == (me.id, None)
    assert activity.opportunity_id == opportunity.id
    assert activity.activity_date == date(1990, 1, 2)


def test_make_activity_refuses_two_records(make_account, make_opportunity, make_activity):
    with pytest.raises(ValueError):
        make_activity(account=make_account(), opportunity=make_opportunity())


# ---------------------------------------------------------------------------
# Endpoints 46-48 (T016), 49 and 50 (T027)

NOT_FOUND = {"error": {"code": "not_found", "message": "The requested item was not found."}}
FORBIDDEN = {
    "error": {"code": "forbidden", "message": "You do not have permission to do this."}
}
UNKNOWN_ID = 999_999
FOLLOW_UP = {"next_action": "Send the offer", "due_date": date(2026, 12, 28)}
MARKS = ["done", "not-done"]


@pytest.fixture
def headers(me, auth_header, clock):
    return auth_header(me)


def _get(client, headers, kind, record_id):
    return client.get(f"/api/activities?{kind}_id={record_id}", headers=headers)


def _log(client, headers, kind, record_id, **fields):
    body = {"type": "Call", "activity_date": "2026-12-21", "text": "Called.", **fields}
    return client.post("/api/activities", json={f"{kind}_id": record_id, **body}, headers=headers)


def _delete(client, headers, activity_id):
    return client.delete(f"/api/activities/{activity_id}", headers=headers)


def _mark(client, headers, activity_id, action):
    return client.post(f"/api/activities/{activity_id}/{action}", headers=headers)


def _saved(db):
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    return set(db.scalars(select(Activity.id)))


def _texts(response):
    assert response.status_code == 200, response.text
    return {row["text"] for row in response.json()["activities"]}


@pytest.mark.parametrize("kind", KINDS)
def test_every_endpoint_asks_with_the_record(client, headers, records, make_activity, spy, kind):
    record = records[kind]
    activity_id = make_activity(**{kind: record}, **FOLLOW_UP).id
    for call, action in [
        (lambda: _get(client, headers, kind, record.id), "read"),
        (lambda: _log(client, headers, kind, record.id), "create"),
        (lambda: _mark(client, headers, activity_id, "done"), "edit"),
        (lambda: _mark(client, headers, activity_id, "not-done"), "edit"),
        (lambda: _delete(client, headers, activity_id), "delete"),
    ]:
        spy.clear()
        assert call().status_code < 300
        assert ("visible_records", None, kind) in spy
        assert ("require", action, "activity") in spy
        assert ("can", ASKED[action], kind) in spy


@pytest.mark.parametrize("kind", KINDS)
def test_a_hidden_record_looks_like_an_unknown_one(
    client, db, me, headers, records, make_activity, hide, kind
):
    """US4-3, SC-006: also for an Activity the user logged themselves."""
    record_id = records[kind].id
    activity_id = make_activity(owner=me, **{kind: records[kind]}).id
    hide(kind, [record_id])
    for hidden, unknown in [
        (_get(client, headers, kind, record_id), _get(client, headers, kind, UNKNOWN_ID)),
        (_log(client, headers, kind, record_id), _log(client, headers, kind, UNKNOWN_ID)),
        # wrong in a rule with two fields: the 404 still comes first
        (_log(client, headers, kind, record_id, next_action="Send"),
         _log(client, headers, kind, UNKNOWN_ID, next_action="Send")),
        (_delete(client, headers, activity_id), _delete(client, headers, UNKNOWN_ID)),
        # it has no next action: the 404 comes before the 409
        *((_mark(client, headers, activity_id, action), _mark(client, headers, UNKNOWN_ID, action))
          for action in MARKS),
    ]:
        assert (hidden.status_code, hidden.json()) == (404, NOT_FOUND)
        assert (unknown.status_code, unknown.json()) == (404, NOT_FOUND)
    assert _saved(db) == {activity_id}


def test_an_account_says_nothing_about_a_hidden_opportunity(
    client, headers, make_account, make_opportunity, make_activity, hide
):
    """US4-4: exactly the answer of an Account without that Opportunity."""
    account = make_account()
    seen, secret = make_opportunity(account=account), make_opportunity(account=account)
    make_activity(account=account, text="own")
    make_activity(opportunity=seen, text="seen")
    without = _get(client, headers, "account", account.id).json()
    make_activity(opportunity=secret, text="secret")
    assert _texts(_get(client, headers, "account", account.id)) == {"own", "seen", "secret"}
    hide("opportunity", [secret.id])
    assert _get(client, headers, "account", account.id).json() == without


def test_an_opportunity_of_a_hidden_account_shows_its_activities(
    client, headers, make_account, make_opportunity, make_activity, hide
):
    """US4-5: and nothing of the Account is in the answer."""
    account = make_account(name="Secret Works")
    opportunity = make_opportunity(account=account)
    activity_id = make_activity(opportunity=opportunity, text="seen").id
    hide("account", [account.id])
    response = _get(client, headers, "opportunity", opportunity.id)
    assert _texts(response) == {"seen"}
    assert "Secret Works" not in response.text
    logged = _log(client, headers, "opportunity", opportunity.id)
    assert logged.status_code == 201 and "Secret Works" not in logged.text
    assert _delete(client, headers, activity_id).status_code == 204


@pytest.mark.parametrize("kind", KINDS)
def test_without_the_right_to_edit_the_record(
    client, db, me, headers, records, make_activity, refuse, kind
):
    """US4-6, US4-7: refused, also for an Activity the user logged; still shown."""
    activity_id = make_activity(owner=me, text="mine", **{kind: records[kind]}).id
    refuse(kind, "edit")
    for response in (
        _log(client, headers, kind, records[kind].id),
        # wrong in a rule with two fields: the 403 still comes first
        _log(client, headers, kind, records[kind].id, next_action="Send"),
        _delete(client, headers, activity_id),
        # it has no next action: the 403 comes before the 409
        *(_mark(client, headers, activity_id, action) for action in MARKS),
    ):
        assert (response.status_code, response.json()) == (403, FORBIDDEN)
    assert _saved(db) == {activity_id}
    assert _texts(_get(client, headers, kind, records[kind].id)) == {"mine"}


@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize(("action", "is_done"), [("done", False), ("not-done", True)])
def test_a_refused_or_hidden_mark_changes_nothing(
    client, db, me, headers, records, make_activity, refuse, hide, kind, action, is_done
):
    """US4-3, US4-6: also for the user who logged the Activity."""
    activity = make_activity(owner=me, is_done=is_done, **{kind: records[kind]}, **FOLLOW_UP)
    activity_id, before = activity.id, activity.updated_at
    record_id = records[kind].id

    def _unchanged():
        db.rollback()  # new snapshot: MySQL REPEATABLE READ
        db.refresh(activity)
        return (activity.is_done, activity.updated_at) == (is_done, before)

    refuse(kind, "edit")
    response = _mark(client, headers, activity_id, action)
    assert (response.status_code, response.json()) == (403, FORBIDDEN)
    assert _unchanged()
    hide(kind, [record_id])
    response = _mark(client, headers, activity_id, action)
    assert (response.status_code, response.json()) == (404, NOT_FOUND)
    assert _unchanged()


def test_done_on_an_opportunity_of_a_hidden_account(
    client, headers, make_account, make_opportunity, make_activity, hide
):
    """US4-5: it works, and nothing of the Account is in the answer."""
    account = make_account(name="Secret Works")
    activity_id = make_activity(opportunity=make_opportunity(account=account), **FOLLOW_UP).id
    hide("account", [account.id])
    response = _mark(client, headers, activity_id, "done")
    assert (response.status_code, response.json()["is_done"]) == (200, True)
    assert "Secret Works" not in response.text


@pytest.mark.parametrize("kind", KINDS)
def test_without_the_right_to_read_the_record(client, headers, records, refuse, kind):
    refuse(kind, "read")
    response = _get(client, headers, kind, records[kind].id)
    assert (response.status_code, response.json()) == (403, FORBIDDEN)


@pytest.mark.parametrize("kind", KINDS)
def test_the_right_to_delete_the_record_is_not_needed(
    client, headers, records, make_activity, refuse, kind
):
    activity_id = make_activity(**{kind: records[kind]}, **FOLLOW_UP).id
    refuse(kind, "delete")
    for action in MARKS:
        assert _mark(client, headers, activity_id, action).status_code == 200
    assert _delete(client, headers, activity_id).status_code == 204


# ---------------------------------------------------------------------------
# My Day, endpoint 51 (T034): US3-15, US4-8, FR-038, FR-042

LONG_AGO = datetime(2026, 12, 1, 3, 0, tzinfo=timezone.utc)  # 20 days before the clock fixture
DUE = {"next_action": "Send the offer", "due_date": date(2026, 12, 20)}


def _my_day(client, headers):
    return client.get("/api/my-day", headers=headers)


@pytest.fixture
def my_deal(me, make_account, make_opportunity, make_activity):
    """An own Opportunity on an Account of another user, in all three lists: overdue, quiet (its Activity is
    old) and with a follow-up due."""
    account = make_account(name="Secret Works")
    deal = make_opportunity(
        owner=me, account=account, updated_at=LONG_AGO, expected_close_date=date(2026, 12, 10)
    )
    make_activity(opportunity=deal, activity_date=date(2026, 12, 1), **DUE)
    return SimpleNamespace(deal=deal, account=account)


def _accounts(response):
    assert response.status_code == 200, response.text
    return [[row["account"] for row in rows] for rows in response.json().values()]


def test_my_day_asks_for_each_kind(client, headers, my_deal, spy):
    assert _my_day(client, headers).status_code == 200
    for kind in ("account", "opportunity", "activity"):
        assert ("require", "read", kind) in spy
        assert ("visible_records", None, kind) in spy
    assert ("can", "edit", "activity") in spy  # `allowed` of the follow-up


@pytest.mark.parametrize("kind", ["account", "opportunity", "activity"])
def test_my_day_without_the_right_to_read(client, headers, my_deal, refuse, kind):
    refuse(kind, "read")
    response = _my_day(client, headers)
    assert (response.status_code, response.json()) == (403, FORBIDDEN)


def test_my_day_never_names_a_hidden_account(client, headers, my_deal, hide):
    """US3-15, FR-039: null in all three lists."""
    shown = {"id": my_deal.account.id, "name": "Secret Works"}
    assert _accounts(_my_day(client, headers)) == [[shown]] * 3
    hide("account", [my_deal.account.id])
    response = _my_day(client, headers)
    assert _accounts(response) == [[None]] * 3
    assert "Secret Works" not in response.text


def test_my_day_of_a_sales_rep_with_an_account_of_another_team(
    client, auth_header, clock, make_user, make_account, make_opportunity, make_activity
):
    """US3-15 with the real rights of 005, without `hide`."""
    ken = make_user(role=ROLE_SALES_REP, manager=make_user(role=ROLE_SALES_MANAGER))
    deal = make_opportunity(
        owner=ken, account=make_account(name="Secret Works"), updated_at=LONG_AGO,
        expected_close_date=date(2026, 12, 10),
    )
    make_activity(opportunity=deal, activity_date=date(2026, 12, 1), **DUE)
    response = _my_day(client, auth_header(ken))
    assert _accounts(response) == [[None]] * 3
    assert "Secret Works" not in response.text


def test_my_day_shows_nothing_of_hidden_records(
    client, me, headers, my_deal, make_account, make_activity, hide
):
    """US4-8: an own record that the user may not see is in no list, and neither are its follow-ups."""
    account = make_account(owner=me, name="Mine")
    make_activity(account=account, **DUE)
    hide("opportunity", [my_deal.deal.id])
    answer = _my_day(client, headers).json()
    assert [row["record"]["name"] for row in answer["follow_ups"]] == ["Mine"]
    assert (answer["overdue_deals"], answer["quiet_deals"]) == ([], [])
    hide("account", [account.id])  # replaces the first hide
    answer = _my_day(client, headers).json()
    assert [row["record"]["id"] for row in answer["follow_ups"]] == [my_deal.deal.id]
    hide("activity")
    answer = _my_day(client, headers).json()
    assert answer["follow_ups"] == []
    assert [row["id"] for row in answer["quiet_deals"]] == [my_deal.deal.id]


def test_my_day_without_the_right_to_edit(client, headers, my_deal, refuse):
    """E8: the follow-up is shown, and `allowed` says no."""
    refuse("opportunity", "edit")
    (row,) = _my_day(client, headers).json()["follow_ups"]
    assert row["allowed"] == {"edit": False, "delete": False}


# ---------------------------------------------------------------------------
# The quiet panel, endpoint 52 (T039): US4-8, US7-12, FR-038, FR-042


def _panel(client, headers):
    return client.get("/api/my-day/quiet-deals", headers=headers)


def test_the_panel_asks_for_opportunity_and_activity(client, headers, my_deal, spy):
    response = _panel(client, headers)
    assert [row["id"] for row in response.json()] == [my_deal.deal.id]
    for kind in ("opportunity", "activity"):
        assert ("require", "read", kind) in spy
        assert ("visible_records", None, kind) in spy
    assert ("require", "read", "account") not in spy


@pytest.mark.parametrize("kind", ["opportunity", "activity"])
def test_the_panel_without_the_right_to_read(client, headers, my_deal, refuse, kind):
    refuse(kind, "read")
    response = _panel(client, headers)
    assert (response.status_code, response.json()) == (403, FORBIDDEN)


def test_the_panel_never_shows_or_counts_a_hidden_deal(
    client, me, headers, my_deal, make_opportunity, hide
):
    """The next ones take its place: with four quiet deals and the first one hidden, three are shown."""
    others = [
        make_opportunity(owner=me, name=name, updated_at=LONG_AGO + timedelta(days=1))
        for name in ("A", "B", "C")
    ]
    assert [row["id"] for row in _panel(client, headers).json()] == [
        my_deal.deal.id, others[0].id, others[1].id,
    ]
    hide("opportunity", [my_deal.deal.id])
    response = _panel(client, headers)
    assert [row["id"] for row in response.json()] == [deal.id for deal in others]
    assert my_deal.deal.name not in response.text
