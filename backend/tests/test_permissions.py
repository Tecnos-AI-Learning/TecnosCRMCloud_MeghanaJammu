"""The central permission check, app/permissions.py (001 US4-4, US4-5, FR-022): what does not need
a record. The rights of each role on each record are in test_role_matrix.py (005)."""

import pytest
from sqlalchemy import select

from app import permissions
from app.errors import AppError
from app.models import ROLE_ADMINISTRATOR, ROLE_SALES_MANAGER, ROLES, Account, User

ACTIONS = ["read", "create", "edit", "delete", "change_owner"]


def _user(*, role=ROLE_ADMINISTRATOR, is_active=True) -> User:
    return User(
        full_name="Someone",
        email="someone@example.com",
        password_hash="x",
        role=role,
        is_active=is_active,
        token_version=0,
    )


# ---- (a) actions on business records -------------------------------------------


# 005: what each role may do with any Account at all (lists, "New ..."), written by hand.
MAY_WITH_ACCOUNTS = {
    "Sales Rep": {"read", "create", "edit"},
    "Sales Manager": {"read", "create", "edit", "delete", "change_owner"},
    "CEO": {"read"},
    "Administrator": {"read", "create", "edit", "delete", "change_owner"},
}


@pytest.mark.parametrize("action", ACTIONS)
@pytest.mark.parametrize("role", ROLES)
def test_an_active_user_may_do_what_the_role_allows(action, role):
    expected = action in MAY_WITH_ACCOUNTS[role]
    assert permissions.can(_user(role=role), action, "account") is expected


@pytest.mark.parametrize("action", ACTIONS)
@pytest.mark.parametrize("role", ROLES)
def test_inactive_user_is_refused_every_action(action, role):
    assert permissions.can(_user(role=role, is_active=False), action, "account") is False


def test_an_unknown_role_may_do_and_see_nothing():
    """Only possible with a changed database: the safe answer is no."""
    user = _user(role="Boss")
    assert not any(permissions.can(user, action, "account") for action in ACTIONS)
    assert "false" in str(permissions.visible_records(user, "account", select(Account))).lower()


def test_no_user_is_refused():
    assert permissions.can(None, "read", "account") is False


def test_unknown_action_is_a_programming_error():
    with pytest.raises(ValueError):
        permissions.can(_user(), "approve", "account")


@pytest.mark.parametrize("user", [_user(), _user(is_active=False), None], ids=["active", "inactive", "none"])
def test_an_unknown_kind_is_a_programming_error(user):
    """005 research.md §2: never silently allowed, and also not silently refused."""
    with pytest.raises(ValueError):
        permissions.can(user, "read", "invoice")
    with pytest.raises(ValueError):
        permissions.visible_records(user, "invoice", select(Account))
    with pytest.raises(ValueError):
        permissions.allowed(user, "invoice", None)


def test_an_activity_has_no_owner_to_change():
    """Its rights come from its record (005 research.md §2)."""
    with pytest.raises(ValueError):
        permissions.can(_user(), "change_owner", "activity", Account(owner_id=1))


def test_require_passes_for_an_active_user():
    permissions.require(_user(), "edit", "account")  # does not raise


def test_require_raises_forbidden_for_an_inactive_user():
    with pytest.raises(AppError) as info:
        permissions.require(_user(is_active=False), "edit", "account")
    assert info.value.status == 403
    assert info.value.code == "forbidden"
    assert info.value.message == "You do not have permission to do this."


# ---- (b) list visibility ----------------------------------------------------------


def test_visible_records_returns_the_query_unchanged_for_who_sees_everything():
    query = select(Account)
    assert permissions.visible_records(_user(), "account", query) is query
    manager = _user(role=ROLE_SALES_MANAGER)
    manager.id = 1
    assert permissions.visible_records(manager, "account", query) is not query


@pytest.mark.parametrize("role", ROLES)
def test_the_kind_user_keeps_the_old_rule_until_phase_3(role):
    """The choice of a new owner: every active user sees every user (005 plan, Build order)."""
    query = select(User)
    assert permissions.visible_records(_user(role=role), "user", query) is query
    assert permissions.can(_user(role=role), "read", "user") is True


def test_visible_records_shows_everything_to_an_active_user(db, make_user):
    make_user()
    make_user()
    viewer = make_user()
    rows = db.scalars(permissions.visible_records(viewer, "user", select(User))).all()
    assert len(rows) == 3


def test_visible_records_shows_nothing_to_an_inactive_user(db, make_user):
    make_user()
    viewer = make_user(is_active=False)
    rows = db.scalars(permissions.visible_records(viewer, "user", select(User))).all()
    assert rows == []


# ---- (c) user management ------------------------------------------------------------


def test_active_admin_may_manage_users():
    assert permissions.can_manage_users(_user(role=ROLE_ADMINISTRATOR)) is True


def test_inactive_admin_may_not_manage_users():
    assert permissions.can_manage_users(_user(role=ROLE_ADMINISTRATOR, is_active=False)) is False


@pytest.mark.parametrize("role", [role for role in ROLES if role != ROLE_ADMINISTRATOR])
def test_every_other_role_may_not_manage_users(role):
    assert permissions.can_manage_users(_user(role=role)) is False


def test_no_user_may_not_manage_users():
    assert permissions.can_manage_users(None) is False
