"""Changes of a record that is hidden, or becomes hidden, at the same moment (specs/005-roles-access
US8-1, US8-2; FR-035, FR-036, FR-049; SC-009; research.md §3, §5).

Stop 2b: edit and delete of an Account (13, 14) and of a Contact (18, 19).

(a) Older snapshot, as in test_activity_concurrency.py: the request runs on a session whose
    snapshot AND objects still hold what someone else has changed since.
(b) Another open transaction has locked the record: a hidden one is answered at once, exactly as
    an unknown one; a visible one makes the request wait.

Lock proof (T034), three runs of services/record_access.py; each time tests here must fail:
1. without FOR UPDATE and populate_existing: (a);
2. without the fresh read of the owner: (a), the changes of the owner's team and role;
3. without the first read without a lock: (b), the hidden records.

The rules are the real ones of the four roles. The `hide` fixture would prove nothing in (b): it
filters on the id itself, so MySQL never comes to the lock.

No test can hang: every wait has a time limit, and every transaction a test keeps open is rolled
back and closed in a fixture or a `finally`, also when the test fails.
"""

import re
import threading

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, event, select, update

from app import permissions
from app.database import get_db
from app.models import (
    ROLE_ADMINISTRATOR,
    ROLE_CEO,
    ROLE_SALES_MANAGER,
    ROLE_SALES_REP,
    Account,
    Contact,
    User,
)
from tests.conftest import PARALLEL_TIMEOUT_SECONDS

# The same simulated MySQL errors as for the Activities (a fixture, used by its name).
from tests.test_activity_concurrency import break_statement  # noqa: F401

NOT_FOUND = {"error": {"code": "not_found", "message": "The requested item was not found."}}
FORBIDDEN = {
    "error": {"code": "forbidden", "message": "You do not have permission to do this."}
}
TRY_AGAIN = {
    "error": {
        "code": "try_again",
        "message": "Someone else changed these records at the same moment. Please try again.",
    }
}

# endpoint -> (method, kind of record, status when it is allowed)
ENDPOINTS = {
    13: ("PATCH", "account", 200),
    14: ("DELETE", "account", 204),
    18: ("PATCH", "contact", 200),
    19: ("DELETE", "contact", 204),
}
EDITS = [number for number, (method, _, _) in ENDPOINTS.items() if method == "PATCH"]
MODELS = {"account": Account, "contact": Contact}
UNKNOWN_ID = 999_999
NEW_PHONE = "078-999-9999"

# SC-009: the answer about a hidden record comes in less than 1 second.
NO_WAIT_SECONDS = 1.0
# A request that must wait is still waiting after this time.
WAITS_SECONDS = 0.5

LOCKED_READ = re.compile(r"FOR (SHARE|UPDATE)|LOCK IN SHARE MODE")


# ---------------------------------------------------------------------------
# People, records and requests


@pytest.fixture
def quiet_client(client):
    """Server errors are answered with the standard 500 instead of raised in the test."""
    with TestClient(client.app, raise_server_exceptions=False) as test_client:
        yield test_client


@pytest.fixture
def people(make_user):
    """Mari's team: Ken and Rin. Jun's team: Yui."""
    mari = make_user(full_name="Mari", role=ROLE_SALES_MANAGER)
    jun = make_user(full_name="Jun", role=ROLE_SALES_MANAGER)
    return {
        "aiko": make_user(full_name="Aiko", role=ROLE_ADMINISTRATOR),
        "sato": make_user(full_name="Sato", role=ROLE_CEO),
        "mari": mari,
        "jun": jun,
        "ken": make_user(full_name="Ken", role=ROLE_SALES_REP, manager=mari),
        "rin": make_user(full_name="Rin", role=ROLE_SALES_REP, manager=mari),
        "yui": make_user(full_name="Yui", role=ROLE_SALES_REP, manager=jun),
    }


@pytest.fixture
def ids(people):
    """The ids as numbers: no thread may use an object of the test's own session."""
    return {name: user.id for name, user in people.items()}


@pytest.fixture
def headers(people, auth_header):
    return {name: auth_header(user) for name, user in people.items()}


@pytest.fixture
def record_of(people, make_account, make_contact):
    """record_of(kind, name) -> the id of a new record of this person."""

    def _record_of(kind, name):
        if kind == "account":
            return make_account(owner=people[name], name="Old name", phone="078-1").id
        return make_contact(owner=people[name], last_name="Old name", phone="078-1").id

    return _record_of


def _send(client, headers, number, record_id, changes=None):
    method, kind, _ = ENDPOINTS[number]
    body = (changes or {"phone": NEW_PHONE}) if method == "PATCH" else None
    return client.request(method, f"/api/{kind}s/{record_id}", json=body, headers=headers)


def _row(db, kind, record_id):
    """The saved row with every column, or None."""
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    table = MODELS[kind].__table__
    return db.execute(select(table).where(table.c.id == record_id)).one_or_none()


# ---------------------------------------------------------------------------
# (a) Older snapshot


@pytest.fixture
def on_an_older_session(quiet_client, TestSession):
    """on_an_older_session(objects, changes, request): `first` reads the objects (model, id), a
    colleague runs `changes` in a second session and commits, then the request runs on `first`.
    Afterwards `first` is rolled back and closed and the client's get_db is put back."""
    overrides = quiet_client.app.dependency_overrides
    previous = overrides[get_db]  # the client fixture's

    def _run(objects, changes, request):
        first = TestSession()
        try:
            held = [first.get(model, id_) for model, id_ in objects]
            assert None not in held
            with TestSession() as second:
                for change in changes:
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


def _set_user(user_id, **values):
    return update(User).where(User.id == user_id).values(**values)


def _changes(what, kind, record_id, ids):
    """What the colleague saves. Afterwards Mari may no longer see Ken's record."""
    model = MODELS[kind]

    def give_to(name):
        return update(model).where(model.id == record_id).values(owner_id=ids[name])

    return {
        "another owner": [give_to("yui")],
        "the owner changes team": [_set_user(ids["ken"], manager_id=ids["jun"])],
        "the owner becomes CEO": [_set_user(ids["ken"], role=ROLE_CEO, manager_id=None)],
        # The old snapshot still says that Rin is in Mari's team, so only the fresh owner helps.
        "another owner, who left the team": [
            _set_user(ids["rin"], manager_id=ids["jun"]), give_to("rin")
        ],
        "deleted": [delete(model).where(model.id == record_id)],
    }[what]


WHAT = [
    "another owner", "the owner changes team", "the owner becomes CEO",
    "another owner, who left the team", "deleted",
]


@pytest.mark.parametrize("what", WHAT)
@pytest.mark.parametrize("number", ENDPOINTS)
def test_a_record_that_became_hidden_after_the_snapshot(
    quiet_client, db, ids, headers, record_of, on_an_older_session, number, what
):
    """US8-1: 404 for Mari, and nothing of the request is saved. LOCK PROOF 1 and 2."""
    kind = ENDPOINTS[number][1]
    record_id = record_of(kind, "ken")
    after_the_colleague = []

    def _request():
        after_the_colleague.append(_row(db, kind, record_id))
        return _send(quiet_client, headers["mari"], number, record_id)

    response = on_an_older_session(
        [(MODELS[kind], record_id), (User, ids["ken"]), (User, ids["rin"])],
        _changes(what, kind, record_id, ids),
        _request,
    )
    assert (response.status_code, response.json()) == (404, NOT_FOUND)
    assert _row(db, kind, record_id) == after_the_colleague[0]


@pytest.mark.parametrize("number", [13, 18, 19])  # a Sales Rep may never delete an Account
def test_the_own_record_of_a_sales_rep_got_another_owner(
    quiet_client, db, ids, headers, record_of, on_an_older_session, number
):
    """US8-1 as Ken. LOCK PROOF 1."""
    kind = ENDPOINTS[number][1]
    record_id = record_of(kind, "ken")
    response = on_an_older_session(
        [(MODELS[kind], record_id)],
        _changes("another owner", kind, record_id, ids),
        lambda: _send(quiet_client, headers["ken"], number, record_id),
    )
    assert (response.status_code, response.json()) == (404, NOT_FOUND)
    row = _row(db, kind, record_id)
    assert (row.owner_id, row.phone) == (ids["yui"], "078-1")


@pytest.mark.parametrize("number", EDITS)
def test_the_answer_has_what_a_colleague_saved_meanwhile(
    quiet_client, ids, headers, record_of, on_an_older_session, number
):
    """Only the field sent is changed, and the answer shows the record and owner of now.
    LOCK PROOF 1."""
    kind = ENDPOINTS[number][1]
    record_id = record_of(kind, "ken")
    model, name = MODELS[kind], "name" if kind == "account" else "last_name"
    response = on_an_older_session(
        [(model, record_id), (User, ids["ken"])],
        [update(model).where(model.id == record_id).values({name: "New name"}),
         _set_user(ids["ken"], full_name="Ken M.")],
        lambda: _send(quiet_client, headers["mari"], number, record_id),
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert (body[name], body["phone"], body["owner"]["full_name"]) == (
        "New name", NEW_PHONE, "Ken M."
    )


# ---------------------------------------------------------------------------
# (b) Another open transaction


@pytest.fixture
def other_session(TestSession):
    """Another user's transaction that the test keeps open; always rolled back and closed."""
    session = TestSession()
    yield session
    session.rollback()
    session.close()


@pytest.fixture
def while_locked(other_session):
    """while_locked(call, limit, release) -> (waited, response): run the request while
    other_session holds its locks. After `limit` seconds, or after the answer, `release` ends the
    other transaction (default: rollback), so the request can end and nothing hangs."""

    def _run(call, limit, release=other_session.rollback):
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
        release()
        thread.join(PARALLEL_TIMEOUT_SECONDS)
        assert result, "the request did not end, even without the lock"
        return waited, result[0]

    return _run


def _lock(session, kind, record_id):
    """Someone else is saving the record."""
    model = MODELS[kind]
    query = select(model.id).where(model.id == record_id).with_for_update()
    assert session.scalar(query) == record_id


# (who asks, whose record): hidden for this person.
HIDDEN = [("ken", "yui"), ("ken", "rin"), ("ken", "mari"), ("mari", "yui"), ("mari", "sato")]


@pytest.mark.parametrize(("who", "owner"), HIDDEN)
@pytest.mark.parametrize("number", ENDPOINTS)
def test_a_hidden_record_that_someone_saves_is_answered_at_once(
    quiet_client, db, headers, record_of, other_session, while_locked, number, who, owner
):
    """US8-2, SC-009: as an unknown id, in less than 1 second. LOCK PROOF 3."""
    kind = ENDPOINTS[number][1]
    record_id = record_of(kind, owner)
    before = _row(db, kind, record_id)
    unknown = _send(quiet_client, headers[who], number, UNKNOWN_ID)
    _lock(other_session, kind, record_id)
    waited, response = while_locked(
        lambda: _send(quiet_client, headers[who], number, record_id), NO_WAIT_SECONDS
    )
    assert not waited, "the request waited for the lock on a hidden record"
    assert (response.status_code, response.json()) == (404, NOT_FOUND)
    assert (unknown.status_code, unknown.json()) == (404, NOT_FOUND)
    assert _row(db, kind, record_id) == before


# (endpoint, who asks, whose record): visible, but the action is refused.
REFUSED = [(number, "sato", "ken") for number in ENDPOINTS] + [(14, "ken", "ken")]


@pytest.mark.parametrize(("number", "who", "owner"), REFUSED)
def test_a_refused_action_is_answered_at_once(
    quiet_client, db, headers, record_of, other_session, while_locked, number, who, owner
):
    """contracts/api.md "Order of checks": also 403 before any waiting. LOCK PROOF 3."""
    kind = ENDPOINTS[number][1]
    record_id = record_of(kind, owner)
    before = _row(db, kind, record_id)
    _lock(other_session, kind, record_id)
    waited, response = while_locked(
        lambda: _send(quiet_client, headers[who], number, record_id), NO_WAIT_SECONDS
    )
    assert not waited, "the request waited although it is refused"
    assert (response.status_code, response.json()) == (403, FORBIDDEN)
    assert _row(db, kind, record_id) == before


@pytest.mark.parametrize("number", ENDPOINTS)
def test_a_visible_record_that_someone_saves_makes_the_request_wait(
    quiet_client, headers, record_of, other_session, while_locked, number
):
    """The control for the tests above: the same lock does stop a request that may lock.
    LOCK PROOF 1 for the edits is in (a): their UPDATE would wait here too."""
    _, kind, status = ENDPOINTS[number]
    record_id = record_of(kind, "ken")
    _lock(other_session, kind, record_id)
    waited, response = while_locked(
        lambda: _send(quiet_client, headers["mari"], number, record_id), WAITS_SECONDS
    )
    assert waited
    assert response.status_code == status, response.text


@pytest.mark.parametrize("what", ["another owner", "the owner changes team"])
@pytest.mark.parametrize("number", ENDPOINTS)
def test_the_waiting_request_sees_what_was_saved(
    quiet_client, db, ids, headers, record_of, other_session, while_locked, number, what
):
    """US8-1 with two open transactions: the first change waits for the lock on the record, the
    second for the lock on the owner. LOCK PROOF 1 and 2."""
    kind = ENDPOINTS[number][1]
    record_id = record_of(kind, "ken")
    for change in _changes(what, kind, record_id, ids):
        other_session.execute(change)  # not committed
    waited, response = while_locked(
        lambda: _send(quiet_client, headers["mari"], number, record_id),
        WAITS_SECONDS,
        other_session.commit,
    )
    assert waited
    assert (response.status_code, response.json()) == (404, NOT_FOUND)
    assert _row(db, kind, record_id).phone == "078-1"


# ---------------------------------------------------------------------------
# The statements of one request


@pytest.fixture
def statements(test_engine):
    """Every SQL statement and "COMMIT" from now on, in order."""
    happened = []

    def _statement(conn, cursor, statement, parameters, context, executemany):
        happened.append(statement)

    def _commit(conn):
        happened.append("COMMIT")

    event.listen(test_engine, "before_cursor_execute", _statement)
    event.listen(test_engine, "commit", _commit)
    yield happened
    event.remove(test_engine, "before_cursor_execute", _statement)
    event.remove(test_engine, "commit", _commit)


@pytest.mark.parametrize("number", ENDPOINTS)
def test_a_request_about_a_hidden_record_takes_no_lock(
    client, headers, record_of, statements, number
):
    """LOCK PROOF 3."""
    record_id = record_of(ENDPOINTS[number][1], "yui")
    statements.clear()
    assert _send(client, headers["mari"], number, record_id).status_code == 404
    assert statements
    assert [s for s in statements if LOCKED_READ.search(s)] == []


@pytest.mark.parametrize("number", ENDPOINTS)
def test_the_locks_are_taken_in_the_order_record_then_owner(
    client, headers, record_of, statements, number
):
    """research.md §4, "The record locks of each action"."""
    _, kind, status = ENDPOINTS[number]
    record_id = record_of(kind, "ken")
    statements.clear()
    assert _send(client, headers["mari"], number, record_id).status_code == status
    locked = [s for s in statements if LOCKED_READ.search(s)]
    assert [re.search(r"FROM (\w+)", s).group(1) for s in locked] == [f"{kind}s", "users"]
    assert "FOR UPDATE" in locked[0]
    assert "FOR UPDATE" not in locked[1]  # shared: two records of one owner can be saved at once


@pytest.mark.parametrize("number", EDITS)
def test_the_answer_is_built_after_the_flush_and_before_the_commit(
    client, ids, headers, record_of, statements, monkeypatch, number
):
    """`allowed` is asked for the owner that is saved, and nothing is read after the commit."""
    kind = ENDPOINTS[number][1]
    record_id = record_of(kind, "mari")
    changes = {"phone": NEW_PHONE, "owner_id": ids["ken"]}
    if kind == "contact":
        changes["account_id"] = record_of("account", "mari")
    asked = []
    real_allowed = permissions.allowed

    def allowed(user, kind_, record):
        asked.append((record.owner_id, record.owner.id, any(
            s.startswith("UPDATE") for s in statements
        )))
        return real_allowed(user, kind_, record)

    monkeypatch.setattr(permissions, "allowed", allowed)
    statements.clear()
    response = _send(client, headers["mari"], number, record_id, changes)
    assert response.status_code == 200, response.text
    assert asked == [(ids["ken"], ids["ken"], True)]
    assert statements.count("COMMIT") == 1
    assert statements[-1] == "COMMIT"

    body = response.json()
    assert (body["owner"]["id"], body["phone"]) == (ids["ken"], NEW_PHONE)
    # The answer is the same as the one of a new request.
    path = f"/api/{kind}s/{record_id}"
    assert client.get(path, headers=headers["mari"]).json() == body


# ---------------------------------------------------------------------------
# 1213 / 1205 for 13, 18 and 19 (FR-049). T043 does this for every save.

ERROR_CASES = [
    (number, where)
    for number, write in ((13, "^UPDATE accounts"), (18, "^UPDATE contacts"),
                          (19, "^DELETE FROM contacts"))
    for where in ("FOR UPDATE", "FROM users.*(FOR SHARE|LOCK IN SHARE MODE)", write, "commit")
]


@pytest.mark.parametrize("code", [1213, 1205])
@pytest.mark.parametrize(("number", "where"), ERROR_CASES)
def test_a_deadlock_or_lock_wait_timeout_asks_to_try_again(
    quiet_client, db, headers, record_of, break_statement, number, where, code  # noqa: F811
):
    """The whole action is inside try_again_on_lock_conflict: each of its steps can fail."""
    kind = ENDPOINTS[number][1]
    record_id = record_of(kind, "ken")
    before = _row(db, kind, record_id)
    stopped = break_statement(where, code)
    response = _send(quiet_client, headers["mari"], number, record_id)
    assert len(stopped) == 1, "the error was not raised where the test wanted it"
    assert (response.status_code, response.json()) == (409, TRY_AGAIN)
    assert _row(db, kind, record_id) == before
