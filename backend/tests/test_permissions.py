"""The central permission check, app/permissions.py (spec US4-4, US4-5, FR-022)."""

import pytest
from sqlalchemy import select

from app import permissions
from app.errors import AppError
from app.models import ROLE_ADMINISTRATOR, ROLES, User

ACTIONS = ["read", "create", "edit", "delete"]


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


@pytest.mark.parametrize("action", ACTIONS)
@pytest.mark.parametrize("role", ROLES)
def test_active_user_may_do_every_action(action, role):
    assert permissions.can(_user(role=role), action, "account") is True


@pytest.mark.parametrize("action", ACTIONS)
def test_inactive_user_is_refused_every_action(action):
    assert permissions.can(_user(is_active=False), action, "account") is False


def test_no_user_is_refused():
    assert permissions.can(None, "read", "account") is False


def test_unknown_action_is_a_programming_error():
    with pytest.raises(ValueError):
        permissions.can(_user(), "approve", "account")


def test_require_passes_for_an_active_user():
    permissions.require(_user(), "edit", "account")  # does not raise


def test_require_raises_forbidden_for_an_inactive_user():
    with pytest.raises(AppError) as info:
        permissions.require(_user(is_active=False), "edit", "account")
    assert info.value.status == 403
    assert info.value.code == "forbidden"
    assert info.value.message == "You do not have permission to do this."


# ---- (b) list visibility ----------------------------------------------------------


def test_visible_records_returns_the_query_unchanged_for_an_active_user():
    query = select(User)
    assert permissions.visible_records(_user(), "account", query) is query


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
