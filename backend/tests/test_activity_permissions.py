"""The permission rule of an Activity: it follows its Account or Opportunity (specs/009-activities
US4-3..US4-7, FR-037, FR-042; research.md §2).

Phase 1 (T007): the rule itself, by calling permissions.can / require / visible_records. Later
phases add the endpoints (46-48 in T016). The fixtures spy, refuse and hide (conftest.py) replace
the functions of the permissions module; the rule calls them through the module's own names, so
they also reach its inner calls.
"""

from datetime import date
from types import SimpleNamespace

import pytest
from sqlalchemy import select

from app import permissions
from app.errors import AppError
from app.models import Activity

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
