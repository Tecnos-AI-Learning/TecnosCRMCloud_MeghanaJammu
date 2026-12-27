"""Activity changes at the same moment (specs/009-activities US1-16, US6-3, FR-039, FR-040, SC-006;
research.md §3).

- Older snapshot (as test_lead_concurrency.py): the request runs on a session whose snapshot AND
  identity map still hold what someone else has changed or deleted since. Without the locks and
  populate_existing of activity_service these tests fail (the lock proof of T015).
- A record that another open transaction has locked: a visible one makes the request wait, a
  hidden one gives 404 at once.
- 1213 / 1205 from a locked read, from the write or from the commit -> 409 try_again.

No test can hang: every wait has a time limit, and every transaction a test keeps open is rolled
back and closed in a fixture or a `finally`, also when the test fails.
"""

import re
import threading
import time

import pymysql
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, event, func, select, update
from sqlalchemy.exc import OperationalError

from app import permissions
from app.database import get_db
from app.models import Account, Activity, Opportunity
from app.services import activity_service
from tests.conftest import PARALLEL_TIMEOUT_SECONDS, REAL_VISIBLE_RECORDS

NOT_FOUND = {"error": {"code": "not_found", "message": "The requested item was not found."}}
TRY_AGAIN = {
    "error": {
        "code": "try_again",
        "message": "Someone else changed these records at the same moment. Please try again.",
    }
}
INTERNAL_ERROR = {
    "error": {"code": "internal_error", "message": "Something went wrong, please try again."}
}
MODELS = {"account": Account, "opportunity": Opportunity}
PATHS = {"account": "accounts", "opportunity": "opportunities"}
KINDS = ["account", "opportunity"]

# How long one side keeps its locks, so that the other side really has to wait.
HOLD_SECONDS = 1.0
# A request that waits for no lock is answered well within this time.
NO_WAIT_SECONDS = 5.0


@pytest.fixture(autouse=True)
def _fixed_clock(clock):
    return clock


@pytest.fixture
def headers(make_user, auth_header):
    return auth_header(make_user())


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
def records(make_account, make_opportunity):
    return {"account": make_account(name="Old name"), "opportunity": make_opportunity(name="Old name")}


def _body(kind, record_id):
    return {f"{kind}_id": record_id, "type": "Call", "activity_date": "2026-12-21", "text": "Hi"}


def _log(client, headers, kind, record_id):
    return client.post("/api/activities", json=_body(kind, record_id), headers=headers)


def _count(db, model=Activity):
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    return db.scalar(select(func.count()).select_from(model))


# ---------------------------------------------------------------------------
# Older snapshot


@pytest.fixture
def on_an_older_session(client, TestSession):
    """on_an_older_session(objects, change, request): `first` reads the objects (model, id), a
    colleague runs `change` in a second session and commits, then the request runs on `first`.
    Afterwards `first` is rolled back and closed and the client's get_db is put back."""
    overrides = client.app.dependency_overrides
    previous = overrides[get_db]  # the client fixture's

    def _run(objects, change, request):
        first = TestSession()
        try:
            held = [first.get(model, id_) for model, id_ in objects]
            assert None not in held
            with TestSession() as second:
                second.execute(change)
                second.commit()

            def _first_session():
                yield first

            overrides[get_db] = _first_session
            return request()
        finally:
            overrides[get_db] = previous
            first.rollback()
            first.close()

    return _run


@pytest.mark.parametrize("kind", KINDS)
def test_delete_of_an_activity_deleted_after_the_snapshot(
    quiet_client, db, headers, records, make_activity, on_an_older_session, kind
):
    """US6-3: 404, not a second 204."""
    record_id = records[kind].id
    activity_id = make_activity(**{kind: records[kind]}).id
    response = on_an_older_session(
        [(MODELS[kind], record_id), (Activity, activity_id)],
        delete(Activity).where(Activity.id == activity_id),
        lambda: quiet_client.delete(f"/api/activities/{activity_id}", headers=headers),
    )
    assert (response.status_code, response.json()) == (404, NOT_FOUND)


@pytest.mark.parametrize("kind", KINDS)
def test_delete_of_an_activity_whose_record_was_deleted_after_the_snapshot(
    quiet_client, db, headers, records, make_activity, on_an_older_session, kind
):
    record_id = records[kind].id
    activity_id = make_activity(**{kind: records[kind]}).id
    response = on_an_older_session(
        [(MODELS[kind], record_id), (Activity, activity_id)],
        delete(MODELS[kind]).where(MODELS[kind].id == record_id),
        lambda: quiet_client.delete(f"/api/activities/{activity_id}", headers=headers),
    )
    assert (response.status_code, response.json()) == (404, NOT_FOUND)
    assert _count(db) == 0


@pytest.mark.parametrize("kind", KINDS)
def test_log_on_a_record_deleted_after_the_snapshot(
    quiet_client, db, headers, records, on_an_older_session, kind
):
    """US1-16: 404, never a 500 from the foreign key."""
    record_id = records[kind].id
    response = on_an_older_session(
        [(MODELS[kind], record_id)],
        delete(MODELS[kind]).where(MODELS[kind].id == record_id),
        lambda: _log(quiet_client, headers, kind, record_id),
    )
    assert (response.status_code, response.json()) == (404, NOT_FOUND)
    assert _count(db) == 0


@pytest.mark.parametrize("kind", KINDS)
def test_log_answers_with_the_record_as_it_is_now(
    quiet_client, headers, records, on_an_older_session, kind
):
    """The locked read is fresh (populate_existing): the check in 005 needs the record of now."""
    model, record_id = MODELS[kind], records[kind].id
    response = on_an_older_session(
        [(model, record_id)],
        update(model).where(model.id == record_id).values(name="New name"),
        lambda: _log(quiet_client, headers, kind, record_id),
    )
    assert response.status_code == 201, response.text
    assert response.json()["record"]["name"] == "New name"


# ---------------------------------------------------------------------------
# The answer of a log is complete before the commit


def test_log_reads_nothing_after_the_commit(client, headers, records, test_engine):
    happened = []

    def _statement(conn, cursor, statement, parameters, context, executemany):
        happened.append(statement)

    def _commit(conn):
        happened.append("COMMIT")

    event.listen(test_engine, "before_cursor_execute", _statement)
    event.listen(test_engine, "commit", _commit)
    try:
        response = _log(client, headers, "account", records["account"].id)
    finally:
        event.remove(test_engine, "before_cursor_execute", _statement)
        event.remove(test_engine, "commit", _commit)
    assert response.status_code == 201, response.text
    assert happened.count("COMMIT") == 1
    assert happened[-1] == "COMMIT", happened[happened.index("COMMIT"):]


@pytest.mark.parametrize("kind", KINDS)
def test_record_deleted_right_after_the_commit_of_a_log(
    quiet_client, db, headers, records, TestSession, kind
):
    """Someone deletes the record between the commit and the answer: 201 and not 500."""
    model, record_id = MODELS[kind], records[kind].id
    overrides = quiet_client.app.dependency_overrides
    previous = overrides[get_db]
    session = TestSession()
    real_commit = session.commit

    def commit_then_a_colleague_deletes():
        real_commit()
        with TestSession() as colleague:
            colleague.execute(delete(model).where(model.id == record_id))
            colleague.commit()

    session.commit = commit_then_a_colleague_deletes

    def _session():
        yield session

    overrides[get_db] = _session
    try:
        response = _log(quiet_client, headers, kind, record_id)
    finally:
        overrides[get_db] = previous
        session.rollback()
        session.close()
    assert response.status_code == 201, response.text
    assert response.json()["record"]["name"] == "Old name"
    assert _count(db) == 0


# ---------------------------------------------------------------------------
# Log against delete of the record


@pytest.mark.parametrize("kind", KINDS)
def test_delete_first_then_the_log_finds_no_record(
    quiet_client, db, headers, records, other_session, at_once, kind
):
    model, record_id = MODELS[kind], records[kind].id
    other_session.execute(delete(model).where(model.id == record_id))  # not committed

    def _commit_later():
        time.sleep(HOLD_SECONDS)
        other_session.commit()
        return "committed"

    response, committed = at_once(
        [lambda: _log(quiet_client, headers, kind, record_id), _commit_later]
    )
    assert committed == "committed"
    assert (response.status_code, response.json()) == (404, NOT_FOUND)
    assert _count(db) == 0


@pytest.mark.parametrize("kind", KINDS)
def test_log_first_then_the_delete_takes_the_new_activity_along(
    quiet_client, db, headers, records, at_once, monkeypatch, kind
):
    record_id = records[kind].id
    inserted = threading.Event()
    real_to_out = activity_service.to_out

    def to_out_then_wait(activity):
        answer = real_to_out(activity)
        inserted.set()
        time.sleep(HOLD_SECONDS)  # inserted, locked, not committed
        return answer

    monkeypatch.setattr(activity_service, "to_out", to_out_then_wait)

    def _delete():
        assert inserted.wait(PARALLEL_TIMEOUT_SECONDS), "the log did not get to its insert"
        return quiet_client.delete(f"/api/{PATHS[kind]}/{record_id}", headers=headers)

    logged, deleted = at_once([lambda: _log(quiet_client, headers, kind, record_id), _delete])
    assert (logged.status_code, deleted.status_code) == (201, 204), (logged.text, deleted.text)
    assert _count(db) == 0


@pytest.mark.parametrize("kind", KINDS)
def test_log_and_delete_at_once(quiet_client, db, headers, records, at_once, kind):
    """Without a fixed order: always one of the two good results, and nothing is left over."""
    record_id = records[kind].id
    logged, deleted = at_once([
        lambda: _log(quiet_client, headers, kind, record_id),
        lambda: quiet_client.delete(f"/api/{PATHS[kind]}/{record_id}", headers=headers),
    ])
    assert logged.status_code in (201, 404), logged.text
    assert deleted.status_code == 204, deleted.text
    assert _count(db) == 0


# ---------------------------------------------------------------------------
# A record that another open transaction has locked


@pytest.fixture
def answer_while_locked(other_session):
    """answer_while_locked(call) -> (waited, response): run the request while other_session
    holds its locks. If there is no answer after NO_WAIT_SECONDS the locks are given back, so
    the request can end and nothing hangs; `waited` is then True."""

    def _run(call, limit=NO_WAIT_SECONDS):
        result = []

        def _call():
            try:
                result.append(call())
            except BaseException as exc:  # reported below, never lost in the thread
                result.append(exc)

        thread = threading.Thread(target=_call, daemon=True)
        thread.start()
        thread.join(limit)
        waited = thread.is_alive()
        other_session.rollback()
        thread.join(PARALLEL_TIMEOUT_SECONDS)
        assert result, "the request did not end, even without the lock"
        return waited, result[0]

    return _run


def _request(client, headers, number, kind, record_id, activity_id):
    if number == 47:
        return lambda: _log(client, headers, kind, record_id)
    path = f"activities/{activity_id}" if number == 48 else f"opportunities/{record_id}"
    return lambda: client.delete(f"/api/{path}", headers=headers)


@pytest.fixture
def hide_owner(monkeypatch):
    """hide_owner(kind, owner_id): hide the records of this owner, as a rule of 005 will. The
    shared `hide` filters on the id itself: MySQL then knows without reading the row that there
    is no result, never comes to the lock, and the test would prove nothing for 47 and 28."""

    def _hide(kind, owner_id):
        def visible_records(user, object_type, query):
            query = REAL_VISIBLE_RECORDS(user, object_type, query)
            return query.where(MODELS[kind].owner_id != owner_id) if object_type == kind else query

        monkeypatch.setattr(permissions, "visible_records", visible_records)

    return _hide


LOCKED_CASES = [(47, "account"), (47, "opportunity"), (48, "account"), (48, "opportunity"),
                (28, "opportunity")]


def _lock(session, kind, record_id, activity_id):
    """Someone else is changing the record and its Activity."""
    for model, id_ in ((MODELS[kind], record_id), (Activity, activity_id)):
        assert session.scalar(select(model.id).where(model.id == id_).with_for_update())


@pytest.mark.parametrize(("number", "kind"), LOCKED_CASES)
def test_a_hidden_locked_record_gives_404_without_waiting(
    quiet_client, db, headers, records, make_activity, hide_owner, other_session,
    answer_while_locked, number, kind
):
    """FR-039, SC-006: waiting (and then try_again) would show that it exists."""
    record_id = records[kind].id
    activity_id = make_activity(**{kind: records[kind]}).id
    hide_owner(kind, records[kind].owner_id)
    _lock(other_session, kind, record_id, activity_id)
    waited, response = answer_while_locked(
        _request(quiet_client, headers, number, kind, record_id, activity_id)
    )
    assert not waited, "the request waited for the lock on a hidden record"
    assert (response.status_code, response.json()) == (404, NOT_FOUND)
    assert _count(db) == 1


@pytest.mark.parametrize(("number", "kind"), LOCKED_CASES)
def test_a_visible_locked_record_makes_the_request_wait(
    quiet_client, headers, records, make_activity, other_session, answer_while_locked,
    number, kind
):
    """The control for the test above: the same lock does stop a request that may lock."""
    record_id = records[kind].id
    activity_id = make_activity(**{kind: records[kind]}).id
    _lock(other_session, kind, record_id, activity_id)
    waited, response = answer_while_locked(
        _request(quiet_client, headers, number, kind, record_id, activity_id), HOLD_SECONDS
    )
    assert waited
    assert response.status_code == (201 if number == 47 else 204), response.text


@pytest.mark.parametrize("kind", KINDS)
def test_two_users_can_log_on_the_same_record_at_once(
    quiet_client, headers, records, other_session, answer_while_locked, kind
):
    """The lock on the record is shared: the first log does not stop the second."""
    model, record_id = MODELS[kind], records[kind].id
    other_session.scalar(select(model.id).where(model.id == record_id).with_for_update(read=True))
    waited, response = answer_while_locked(lambda: _log(quiet_client, headers, kind, record_id))
    assert not waited
    assert response.status_code == 201, response.text


# ---------------------------------------------------------------------------
# 1213 / 1205 (FR-040, Q2)

LOCKED_READ = r"FOR (SHARE|UPDATE)|LOCK IN SHARE MODE"

# (endpoint, where the error comes from): the text of the SQL statement, or "commit".
ERROR_CASES = [
    (47, LOCKED_READ),
    (47, "^INSERT INTO activities"),
    (47, "commit"),
    (48, LOCKED_READ),
    (48, "FROM activities.*FOR UPDATE"),
    (48, "^DELETE FROM activities"),
    (48, "commit"),
    (14, "^DELETE FROM accounts"),
    (14, "commit"),
    (28, LOCKED_READ),
    (28, "^DELETE FROM opportunities"),
    (28, "commit"),
]


@pytest.fixture
def break_statement(test_engine):
    """break_statement(where, code): the next matching statement (or commit) raises this MySQL
    error instead of running. The list it returns shows what was stopped."""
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
def broken_request(quiet_client, db, headers, make_account, make_opportunity, make_activity,
                   break_statement):
    """Send 47, 48, 14 or 28 with the error; nothing may be saved or deleted."""

    def _run(number, where, code):
        kind = "account" if number == 14 else "opportunity"
        record = make_account() if number == 14 else make_opportunity()
        record_id, activity_id = record.id, make_activity(**{kind: record}).id
        call = (
            (lambda: quiet_client.delete(f"/api/accounts/{record_id}", headers=headers))
            if number == 14
            else _request(quiet_client, headers, number, kind, record_id, activity_id)
        )
        stopped = break_statement(where, code)
        response = call()
        assert len(stopped) == 1, "the error was not raised where the test wanted it"
        db.rollback()
        assert db.scalars(select(Activity.id)).all() == [activity_id]
        assert db.scalars(select(MODELS[kind].id)).all() == [record_id]
        return response

    return _run


@pytest.mark.parametrize("code", [1213, 1205])
@pytest.mark.parametrize(("number", "where"), ERROR_CASES)
def test_deadlock_or_lock_wait_timeout_asks_to_try_again(broken_request, number, where, code):
    response = broken_request(number, where, code)
    assert (response.status_code, response.json()) == (409, TRY_AGAIN)


@pytest.mark.parametrize(("number", "where"), ERROR_CASES)
def test_other_database_errors_stay_a_500(broken_request, number, where):
    response = broken_request(number, where, 2013)  # lost connection
    assert (response.status_code, response.json()) == (500, INTERNAL_ERROR)
