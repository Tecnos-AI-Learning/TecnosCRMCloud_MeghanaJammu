"""User changes at the same moment (specs/005-roles-access US1-15, US1-16; FR-005, FR-012, FR-049,
SC-008; research.md §4).

- Two Administrators at once (US1-15, US1-16): exactly one change is saved. Both requests have
  passed their login check before either takes the lock, and each save is slow, so without the
  lock both would look at the old state.
- A second session holds the lock and saves a change: the waiting request sees it.
- What does not wait for the lock: new records, set password (9), My Password (4).
- An email change and a new password at the same moment (T081): each one ends the logins.
- 1213 / 1205 for 4, 6, 8 and 9 -> 409 try_again, nothing saved.

Lock proof (T014), two runs: without the FOR UPDATE in user_lock.py, and without the
db.rollback() of step 2, also in user_lock.py. The tests marked LOCK PROOF must then fail.

The lock row is made before each test, as migration 0007 does: with a missing row the INSERT in
user_lock.py locks it too, and the proof without the FOR UPDATE would prove nothing.

No test can hang: every wait has a time limit, and the transaction a test keeps open is rolled
back and closed in a fixture, also when the test fails.
"""

import re
import threading
import time

import pymysql
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, event, select, update
from sqlalchemy.exc import OperationalError

from app.db_errors import LOCK_CONFLICT_ERRORS
from app.models import (
    ROLE_ADMINISTRATOR,
    ROLE_CEO,
    ROLE_SALES_MANAGER,
    ROLE_SALES_REP,
    AppLock,
    LoginAttempt,
    PasswordChangeAttempt,
    User,
)
from app.models.app_lock import USER_CHANGES_LOCK
from app.schemas.user import UserUpdate
from app.services import user_lock, user_service
from tests.conftest import PARALLEL_TIMEOUT_SECONDS

PASSWORD = "correct-password"
NEW_PASSWORD = "brand-new-password"
LAST_ADMIN = {
    "error": {"code": "last_admin", "message": "At least one active administrator must remain."}
}
HAS_TEAM = {
    "error": {
        "code": "manager_has_team",
        "message": "This Sales Manager still has a team. Give the team another manager first.",
    }
}
WRONG_MANAGER = {
    "error": {
        "code": "validation_error",
        "message": "Some fields are not valid.",
        "fields": {"manager_id": "Choose an active Sales Manager as manager."},
    }
}
TRY_AGAIN = {
    "error": {
        "code": "try_again",
        "message": "Someone else changed these records at the same moment. Please try again.",
    }
}
INTERNAL_ERROR = {
    "error": {"code": "internal_error", "message": "Something went wrong, please try again."}
}

# Each race runs this often (SC-008 "in every repetition").
REPEATS = 5
# How long one save takes, so that the other request reads before it is committed.
SAVE_SECONDS = 0.15
# A request that must wait is still waiting after this time.
WAITS_SECONDS = 0.7
# A request that waits for no lock is answered well within this time.
NO_WAIT_SECONDS = 5.0


@pytest.fixture(autouse=True)
def lock_row(db):
    db.add(AppLock(name=USER_CHANGES_LOCK))
    db.commit()


@pytest.fixture
def quiet_client(client):
    """Server errors are answered with the standard 500 instead of raised in the test."""
    with TestClient(client.app, raise_server_exceptions=False) as test_client:
        yield test_client


@pytest.fixture
def other_session(TestSession):
    """Another user's transaction that the test keeps open; always rolled back and closed."""
    session = TestSession()
    yield session
    session.rollback()
    session.close()


@pytest.fixture
def people(make_user):
    """Two Administrators, two Sales Managers and Ken in Jun's team: 4 seats and 1 seat."""
    jun = make_user(full_name="Jun Kato", email="jun@example.com", role=ROLE_SALES_MANAGER)
    return {
        "aiko": make_user(full_name="Aiko", email="aiko@example.com", role=ROLE_ADMINISTRATOR),
        "ben": make_user(full_name="Ben", email="ben@example.com", role=ROLE_ADMINISTRATOR),
        "mari": make_user(full_name="Mari", email="mari@example.com", role=ROLE_SALES_MANAGER),
        "jun": jun,
        "ken": make_user(
            full_name="Ken", email="ken@example.com", role=ROLE_SALES_REP, manager=jun
        ),
    }


@pytest.fixture
def ids(people):
    """The ids as numbers: no thread may use an object of the test's own session."""
    return {name: user.id for name, user in people.items()}


@pytest.fixture
def headers(people, auth_header):
    """Made once; the races change nothing that would end these logins, except deactivating."""
    return {name: auth_header(user) for name, user in people.items()}


def _edit(client, headers, user_id, changes):
    return client.patch(f"/api/users/{user_id}", json=changes, headers=headers)


def _new_rep(client, headers, manager_id):
    body = {
        "full_name": "Yui", "email": "yui@example.com", "password": PASSWORD,
        "role": ROLE_SALES_REP, "manager_id": manager_id,
    }
    return client.post("/api/users", json=body, headers=headers)


def _fresh(db, query):
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    return db.execute(query).all()


# ---------------------------------------------------------------------------
# Two Administrators at once


@pytest.fixture
def together(monkeypatch):
    """Both requests pass the login check before either one asks for the lock, and each save
    takes SAVE_SECONDS."""
    barrier = threading.Barrier(2, timeout=PARALLEL_TIMEOUT_SECONDS)
    real_start, real_save = user_lock.start_user_change, user_service._save

    def start_user_change(db):
        barrier.wait()
        real_start(db)

    def save(db, user):
        time.sleep(SAVE_SECONDS)
        return real_save(db, user)

    monkeypatch.setattr(user_lock, "start_user_change", start_user_change)
    monkeypatch.setattr(user_service, "_save", save)


@pytest.fixture
def reset(db, people, ids):
    """Everyone as in `people` again, and no new user."""
    values = {
        user.id: {
            "role": user.role, "manager_id": user.manager_id, "is_active": True, "token_version": 0
        }
        for user in people.values()
    }

    def _reset():
        db.rollback()
        db.execute(delete(User).where(User.id.not_in(list(values))))
        for user_id, row in values.items():
            db.execute(update(User).where(User.id == user_id).values(**row))
        db.commit()

    return _reset


def _active_administrators(db):
    return _fresh(
        db, select(User.id).where(User.role == ROLE_ADMINISTRATOR, User.is_active.is_(True))
    )


ACCESS_REMOVED = [{"is_active": False}, {"role": ROLE_CEO}]
ACCESS_IDS = ["deactivate", "another role"]


@pytest.mark.parametrize("ben_changes", ACCESS_REMOVED, ids=ACCESS_IDS)
@pytest.mark.parametrize("aiko_changes", ACCESS_REMOVED, ids=ACCESS_IDS)
def test_two_administrators_remove_each_other(
    quiet_client, db, ids, headers, at_once, together, reset, aiko_changes, ben_changes
):
    """US1-15. LOCK PROOF."""
    for _ in range(REPEATS):
        reset()
        results = at_once([
            lambda: _edit(quiet_client, headers["aiko"], ids["ben"], aiko_changes),
            lambda: _edit(quiet_client, headers["ben"], ids["aiko"], ben_changes),
        ])
        assert sorted(r.status_code for r in results) == [200, 409], [r.text for r in results]
        assert [r.json() for r in results if r.status_code == 409] == [LAST_ADMIN]
        assert len(_active_administrators(db)) == 1


def test_two_administrators_remove_each_other_while_the_lock_row_is_missing(
    quiet_client, db, ids, headers, at_once, together, reset
):
    """The row is made again, and the two requests still wait for each other: no deadlock."""
    for _ in range(REPEATS):
        reset()
        db.execute(delete(AppLock))
        db.commit()
        results = at_once([
            lambda: _edit(quiet_client, headers["aiko"], ids["ben"], {"role": ROLE_CEO}),
            lambda: _edit(quiet_client, headers["ben"], ids["aiko"], {"role": ROLE_CEO}),
        ])
        assert sorted(r.status_code for r in results) == [200, 409], [r.text for r in results]
        assert [r.json() for r in results if r.status_code == 409] == [LAST_ADMIN]
        assert len(_active_administrators(db)) == 1
        assert _fresh(db, select(AppLock.name)) == [(USER_CHANGES_LOCK,)]


@pytest.mark.parametrize("how", ["edit", "create"])
@pytest.mark.parametrize("mari_changes", ACCESS_REMOVED, ids=ACCESS_IDS)
def test_a_sales_manager_stops_and_gets_a_sales_rep(
    quiet_client, db, ids, headers, at_once, together, reset, mari_changes, how
):
    """US1-16: Ken (or a new user) never has a manager who is not an active Sales Manager.
    LOCK PROOF."""
    if how == "edit":
        def choose_mari():
            return _edit(quiet_client, headers["ben"], ids["ken"], {"manager_id": ids["mari"]})
    else:
        def choose_mari():
            return _new_rep(quiet_client, headers["ben"], ids["mari"])

    for _ in range(REPEATS):
        reset()
        stopped, chosen = at_once([
            lambda: _edit(quiet_client, headers["aiko"], ids["mari"], mari_changes), choose_mari
        ])
        if stopped.status_code == 200:
            assert (chosen.status_code, chosen.json()) == (422, WRONG_MANAGER)
        else:
            assert (stopped.status_code, stopped.json()) == (409, HAS_TEAM)
            assert chosen.status_code == (200 if how == "edit" else 201), chosen.text
        managers = select(User.manager_id).where(User.manager_id.is_not(None))
        correct = select(User.id).where(
            User.role == ROLE_SALES_MANAGER, User.is_active.is_(True)
        )
        assert _fresh(db, managers.where(User.manager_id.not_in(correct))) == []


@pytest.mark.parametrize("has_failed_logins", [False, True])
def test_an_email_change_and_a_login(
    quiet_client, db, ids, headers, at_once, clock, has_failed_logins
):
    """They lock login_attempts and users in the same order: no deadlock, no 500."""
    emails = ["ken@example.com", "kenji@example.com"]
    for turn in range(REPEATS):
        old, new = emails[turn % 2], emails[(turn + 1) % 2]
        login = {"email": old, "password": PASSWORD}
        if has_failed_logins:
            wrong = quiet_client.post("/api/auth/login", json=login | {"password": "wrong-one"})
            assert wrong.status_code == 401
        logged_in, changed = at_once([
            lambda: quiet_client.post("/api/auth/login", json=login),
            lambda: _edit(quiet_client, headers["aiko"], ids["ken"], {"email": new}),
        ])
        assert logged_in.status_code in (200, 401), logged_in.text
        assert changed.status_code == 200, changed.text
        # The new email works from now on, whoever was first.
        again = quiet_client.post("/api/auth/login", json={"email": new, "password": PASSWORD})
        assert again.status_code == 200, again.text


# ---------------------------------------------------------------------------
# A second session holds the lock


def _hold_the_lock(session):
    query = select(AppLock.name).where(AppLock.name == USER_CHANGES_LOCK).with_for_update()
    assert session.scalar(query) == USER_CHANGES_LOCK


@pytest.fixture
def after_the_wait():
    """after_the_wait(request, release) -> response: the request must still be waiting after
    WAITS_SECONDS; then `release` ends the other transaction and the request goes on."""

    def _run(request, release):
        result = []

        def _call():
            try:
                result.append(request())
            except BaseException as exc:  # reported below, never lost in the thread
                result.append(exc)

        thread = threading.Thread(target=_call, daemon=True)
        thread.start()
        thread.join(WAITS_SECONDS)
        waited = thread.is_alive()
        release()
        thread.join(PARALLEL_TIMEOUT_SECONDS)
        assert result, "the request did not end, even without the lock"
        assert waited, f"the request did not wait for the lock: {result[0]}"
        return result[0]

    return _run


def test_the_waiting_change_sees_that_the_manager_was_deactivated(
    quiet_client, db, ids, headers, other_session, after_the_wait
):
    """8. LOCK PROOF."""
    _hold_the_lock(other_session)
    other_session.execute(update(User).where(User.id == ids["mari"]).values(is_active=False))
    response = after_the_wait(
        lambda: _edit(quiet_client, headers["aiko"], ids["ken"], {"manager_id": ids["mari"]}),
        other_session.commit,
    )
    assert (response.status_code, response.json()) == (422, WRONG_MANAGER)
    ken = _fresh(db, select(User.manager_id).where(User.id == ids["ken"]))
    assert ken == [(ids["jun"],)]


def test_the_waiting_create_sees_that_the_manager_was_deactivated(
    quiet_client, db, ids, headers, other_session, after_the_wait
):
    """6. LOCK PROOF."""
    _hold_the_lock(other_session)
    other_session.execute(update(User).where(User.id == ids["mari"]).values(is_active=False))
    response = after_the_wait(
        lambda: _new_rep(quiet_client, headers["aiko"], ids["mari"]), other_session.commit
    )
    assert (response.status_code, response.json()) == (422, WRONG_MANAGER)
    assert _fresh(db, select(User.id).where(User.email == "yui@example.com")) == []


def test_the_waiting_change_sees_the_new_team(
    quiet_client, db, ids, headers, other_session, after_the_wait
):
    """8. LOCK PROOF."""
    _hold_the_lock(other_session)
    other_session.execute(
        update(User).where(User.id == ids["ken"]).values(manager_id=ids["mari"])
    )
    response = after_the_wait(
        lambda: _edit(quiet_client, headers["aiko"], ids["mari"], {"is_active": False}),
        other_session.commit,
    )
    assert (response.status_code, response.json()) == (409, HAS_TEAM)
    assert _fresh(db, select(User.is_active).where(User.id == ids["mari"])) == [(True,)]


def test_the_waiting_administrator_has_lost_the_role_meanwhile(
    quiet_client, db, ids, headers, other_session, after_the_wait
):
    """US1-15 in a fixed order: the message is about the last Administrator, not "You do not have
    permission to do this." (research.md §4). LOCK PROOF."""
    _hold_the_lock(other_session)
    other_session.execute(update(User).where(User.id == ids["aiko"]).values(role=ROLE_CEO))
    response = after_the_wait(
        lambda: _edit(quiet_client, headers["aiko"], ids["ben"], {"role": ROLE_CEO}),
        other_session.commit,
    )
    assert (response.status_code, response.json()) == (409, LAST_ADMIN)
    assert _active_administrators(db) == [(ids["ben"],)]


def test_the_waiting_change_keeps_what_was_saved_meanwhile(
    quiet_client, ids, headers, other_session, after_the_wait
):
    """A changed name does not bring the old manager back, and the answer has the new one."""
    _hold_the_lock(other_session)
    other_session.execute(
        update(User).where(User.id == ids["ken"]).values(manager_id=ids["mari"])
    )
    response = after_the_wait(
        lambda: _edit(quiet_client, headers["aiko"], ids["ken"], {"full_name": "Ken M."}),
        other_session.commit,
    )
    assert response.status_code == 200, response.text
    assert (response.json()["full_name"], response.json()["manager"]["id"]) == (
        "Ken M.", ids["mari"]
    )


def test_a_create_of_a_record_does_not_wait_for_a_waiting_user_change(
    quiet_client, ids, headers, other_session, after_the_wait
):
    """Ken creates an Account while a change of Ken waits for the lock."""
    _hold_the_lock(other_session)
    created = []

    def _create_then_release():
        started = time.monotonic()
        response = quiet_client.post(
            "/api/accounts", json={"name": "Kobe Steel"}, headers=headers["ken"]
        )
        created.append((response.status_code, time.monotonic() - started < NO_WAIT_SECONDS))
        other_session.rollback()

    changed = after_the_wait(
        lambda: _edit(quiet_client, headers["aiko"], ids["ken"], {"full_name": "Ken M."}),
        _create_then_release,
    )
    assert created == [(201, True)]
    assert changed.status_code == 200, changed.text


@pytest.mark.parametrize("number", [4, 9])
def test_passwords_do_not_use_the_lock(
    quiet_client, ids, headers, other_session, at_once, number
):
    """at_once has a time limit shorter than MySQL's own, so waiting would fail the test."""
    _hold_the_lock(other_session)
    started = time.monotonic()
    [response] = at_once([_request(quiet_client, headers, ids, number)])
    assert response.status_code == 204, response.text
    assert time.monotonic() - started < NO_WAIT_SECONDS


# ---------------------------------------------------------------------------
# Two changes that both end the logins (T081; 001 research.md §18 (i) B)


def _login_headers(client, email, password):
    """A login that works at this moment."""
    response = client.post("/api/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    headers = {"Authorization": f"Bearer {response.json()['access_token']}"}
    assert client.get("/api/me", headers=headers).status_code == 200
    return headers


def _assert_both_changes_counted(client, db, ids, login_between):
    assert _fresh(db, select(User.token_version).where(User.id == ids["ken"])) == [(2,)]
    me = client.get("/api/me", headers=login_between)
    assert (me.status_code, me.json()["error"]["code"]) == (401, "session_ended")


def test_an_email_change_while_a_password_is_set(
    quiet_client, db, ids, headers, monkeypatch, TestSession
):
    """During the slow hash of 9, after it has read the user."""
    real_hash = user_service.hash_password
    logins = []

    def hash_while_the_email_changes(password):
        with TestSession() as other:
            aiko = other.get(User, ids["aiko"])
            user_service.update_user(other, aiko, ids["ken"], UserUpdate(email="kenji@example.com"))
        logins.append(_login_headers(quiet_client, "kenji@example.com", PASSWORD))
        return real_hash(password)

    monkeypatch.setattr(user_service, "hash_password", hash_while_the_email_changes)
    response = _request(quiet_client, headers, ids, 9)()

    assert response.status_code == 204, response.text
    [login_between] = logins
    _assert_both_changes_counted(quiet_client, db, ids, login_between)
    _login_headers(quiet_client, "kenji@example.com", NEW_PASSWORD)  # both changes are saved


def test_a_new_password_while_an_email_is_changed(
    quiet_client, db, ids, headers, monkeypatch, TestSession
):
    """8 has no slow password step. So 9 runs when 8 has read the user and checks the new email:
    before 8 writes anything."""
    real_check = user_service._email_in_use
    logins = []

    def check_while_the_password_is_set(*args, **kwargs):
        with TestSession() as other:
            user_service.set_password(other, ids["ken"], NEW_PASSWORD)
        logins.append(_login_headers(quiet_client, "ken@example.com", NEW_PASSWORD))
        return real_check(*args, **kwargs)

    monkeypatch.setattr(user_service, "_email_in_use", check_while_the_password_is_set)
    response = _edit(quiet_client, headers["aiko"], ids["ken"], {"email": "kenji@example.com"})

    assert response.status_code == 200, response.text
    [login_between] = logins
    _assert_both_changes_counted(quiet_client, db, ids, login_between)
    _login_headers(quiet_client, "kenji@example.com", NEW_PASSWORD)  # both changes are saved


# ---------------------------------------------------------------------------
# The answer is complete before the commit


def _request(client, headers, ids, number):
    """A correct request of 4, 6, 8 or 9. The edit changes the email, so it uses every table."""
    if number == 4:
        body = {"current_password": PASSWORD, "new_password": NEW_PASSWORD}
        return lambda: client.put("/api/me/password", json=body, headers=headers["ken"])
    if number == 6:
        return lambda: _new_rep(client, headers["aiko"], ids["mari"])
    if number == 8:
        changes = {"email": "kenji@example.com", "manager_id": ids["mari"]}
        return lambda: _edit(client, headers["aiko"], ids["ken"], changes)
    path, body = f"/api/users/{ids['ken']}/password", {"new_password": NEW_PASSWORD}
    return lambda: client.put(path, json=body, headers=headers["aiko"])


@pytest.mark.parametrize(("number", "status"), [(6, 201), (8, 200)])
def test_nothing_is_read_after_the_commit(client, ids, headers, test_engine, number, status):
    happened = []

    def _statement(conn, cursor, statement, parameters, context, executemany):
        happened.append(statement)

    def _commit(conn):
        happened.append("COMMIT")

    event.listen(test_engine, "before_cursor_execute", _statement)
    event.listen(test_engine, "commit", _commit)
    try:
        response = _request(client, headers, ids, number)()
    finally:
        event.remove(test_engine, "before_cursor_execute", _statement)
        event.remove(test_engine, "commit", _commit)
    assert response.status_code == status, response.text
    assert response.json()["manager"] == {"id": ids["mari"], "full_name": "Mari"}
    assert happened.count("COMMIT") == 1
    assert happened[-1] == "COMMIT"


# ---------------------------------------------------------------------------
# 1213 / 1205 (FR-049)

# (endpoint, where the error comes from): the text of the SQL statement, or "commit".
ERROR_CASES = [
    (4, "FROM users.*FOR UPDATE"),
    (4, "^UPDATE users"),
    (4, "commit"),
    (6, "FROM app_locks.*FOR UPDATE"),
    (6, "^INSERT INTO users"),
    (6, "commit"),
    (8, "FROM app_locks.*FOR UPDATE"),
    (8, "^DELETE FROM login_attempts"),
    (8, "^UPDATE users"),
    (8, "commit"),
    (9, "^DELETE FROM login_attempts"),
    (9, "^UPDATE users"),
    (9, "^DELETE FROM password_change_attempts"),
    (9, "commit"),
]


@pytest.fixture
def break_statement(test_engine):
    """break_statement(where, code): the next matching statement (or commit) raises this MySQL
    error instead of running, as in test_activity_concurrency.py. The list it returns shows what
    was stopped."""
    listeners = []

    def _install(where, code):
        stopped = []

        def _fail(text):
            stopped.append(text)
            raise OperationalError(
                text, {}, pymysql.err.OperationalError(code, "the database refused")
            )

        def _statement(conn, cursor, statement, parameters, context, executemany):
            if not stopped and re.search(where, statement, re.DOTALL):
                _fail(statement)

        def _commit(conn):
            if not stopped:
                if code not in LOCK_CONFLICT_ERRORS:
                    # A lost connection: MySQL itself undoes everything. Without this the open
                    # transaction would go back into the pool, still with its locks.
                    conn.connection.rollback()
                _fail("COMMIT")

        name, listener = (
            ("commit", _commit) if where == "commit" else ("before_cursor_execute", _statement)
        )
        event.listen(test_engine, name, listener)
        listeners.append((name, listener))
        return stopped

    yield _install
    for name, listener in listeners:
        event.remove(test_engine, name, listener)


@pytest.fixture
def broken_request(quiet_client, db, ids, headers, clock, break_statement):
    """Send 4, 6, 8 or 9 with the error; nothing may be saved, also no counted attempt lost."""

    def _everything():
        db.rollback()
        db.expire_all()
        return [
            db.execute(select(*model.__table__.columns).order_by(*model.__table__.primary_key)).all()
            for model in (User, LoginAttempt, PasswordChangeAttempt)
        ]

    def _run(number, where, code):
        # One wrong login and one wrong current password of Ken, which 4, 8 and 9 delete.
        login = {"email": "ken@example.com", "password": "wrong-password"}
        assert quiet_client.post("/api/auth/login", json=login).status_code == 401
        wrong = {"current_password": "wrong-password", "new_password": NEW_PASSWORD}
        answer = quiet_client.put("/api/me/password", json=wrong, headers=headers["ken"])
        assert answer.status_code == 422
        before = _everything()
        assert [len(rows) for rows in before] == [5, 1, 1]

        stopped = break_statement(where, code)
        response = _request(quiet_client, headers, ids, number)()
        assert len(stopped) == 1, "the error was not raised where the test wanted it"
        assert _everything() == before
        return response

    return _run


@pytest.mark.parametrize("code", [1213, 1205])
@pytest.mark.parametrize(("number", "where"), ERROR_CASES)
def test_deadlock_or_lock_wait_timeout_asks_to_try_again(broken_request, number, where, code):
    response = broken_request(number, where, code)
    assert (response.status_code, response.json()) == (409, TRY_AGAIN)


@pytest.mark.parametrize("code", [1213, 1205])
def test_a_wrong_current_password_that_cannot_be_counted_asks_to_try_again(
    quiet_client, db, headers, break_statement, code
):
    """4 also saves something when the password is wrong: the count."""
    break_statement("^INSERT INTO password_change_attempts", code)
    wrong = {"current_password": "wrong-password", "new_password": NEW_PASSWORD}
    response = quiet_client.put("/api/me/password", json=wrong, headers=headers["ken"])
    assert (response.status_code, response.json()) == (409, TRY_AGAIN)
    assert _fresh(db, select(PasswordChangeAttempt.user_id)) == []


@pytest.mark.parametrize(("number", "where"), ERROR_CASES)
def test_other_database_errors_stay_a_500(broken_request, number, where):
    response = broken_request(number, where, 2013)  # lost connection
    assert (response.status_code, response.json()) == (500, INTERNAL_ERROR)
