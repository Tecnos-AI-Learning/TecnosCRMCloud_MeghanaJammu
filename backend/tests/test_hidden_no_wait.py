"""Changes of a record that is hidden, or becomes hidden, at the same moment (specs/005-roles-access
US8-1, US8-2; FR-035, FR-036, FR-049; SC-009; research.md §3, §5).

Stop 2b: edit and delete of an Account (13, 14) and of a Contact (18, 19). Stop 2c: every change of
an Opportunity (27 to 32) and of a Lead (38 to 41).

(a) Older snapshot, as in test_activity_concurrency.py: the request runs on a session whose
    snapshot AND objects still hold what someone else has changed since.
(b) Another open transaction has locked the record: a hidden one is answered at once, exactly as
    an unknown one; a visible one makes the request wait.

Lock proof (T034), three runs of services/record_access.py; each time tests here must fail:
1. without FOR UPDATE and populate_existing: (a);
2. without the fresh read of the owner: (a), the changes of the owner's team and role;
3. without the first read without a lock: (b), the hidden records.
For 27 to 32 and 38 to 41 (T037) the proof was the code before stop 2c.

The rules are the real ones of the four roles. The `hide` fixture would prove nothing in (b): it
filters on the id itself, so MySQL never comes to the lock.

No test can hang: every wait has a time limit, and every transaction a test keeps open is rolled
back and closed in a fixture or a `finally`, also when the test fails.
"""

import re
import threading
from datetime import date, datetime, timezone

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
    Lead,
    Opportunity,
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
    27: ("PATCH", "opportunity", 200),
    28: ("DELETE", "opportunity", 204),
    29: ("POST", "opportunity", 200),
    30: ("POST", "opportunity", 200),
    31: ("POST", "opportunity", 200),
    32: ("POST", "opportunity", 200),
    38: ("PATCH", "lead", 200),
    39: ("DELETE", "lead", 204),
    40: ("POST", "lead", 200),
    41: ("POST", "lead", 200),
}
EDITS = [number for number, (method, _, _) in ENDPOINTS.items() if method == "PATCH"]
# The endpoints that answer with the record.
ANSWERS = [number for number, (_, _, status) in ENDPOINTS.items() if status == 200]
# A Sales Rep may never delete an Account or an Opportunity.
NOT_FOR_A_SALES_REP = [14, 28]
MODELS = {"account": Account, "contact": Contact, "opportunity": Opportunity, "lead": Lead}
UNKNOWN_ID = 999_999
NEW_PHONE = "078-999-9999"

# The path after the id.
ACTIONS = {29: "/move", 30: "/won", 31: "/lost", 32: "/reopen", 40: "/not-a-fit", 41: "/reopen"}
# What is sent, and one value of the answer that it changes.
BODIES = {
    13: {"phone": NEW_PHONE},
    18: {"phone": NEW_PHONE},
    27: {"opened_stage": "New", "description": "New text"},
    29: {"stage": "Proposal"},
    31: {"lost_reason": "Price", "lost_note": "Too high"},
    32: {"stage": "Discovery"},
    38: {"opened_stage": "New", "phone": NEW_PHONE},
    40: {"not_a_fit_reason": "No budget", "not_a_fit_note": "Next year"},
    41: {"stage": "Contacted"},
}
CHANGED = {
    13: ("phone", NEW_PHONE), 18: ("phone", NEW_PHONE), 27: ("description", "New text"),
    29: ("stage", "Proposal"), 30: ("stage", "Won"), 31: ("stage", "Lost"),
    32: ("stage", "Discovery"), 38: ("phone", NEW_PHONE), 40: ("stage", "Not a fit"),
    41: ("stage", "Contacted"),
}

# States of an Opportunity and of a Lead that are not open. Without one, a record is "New".
WON = {"stage": "Won", "closed_date": date(2026, 12, 1)}
LOST = {"stage": "Lost", "closed_date": date(2026, 12, 1), "lost_reason": "Price"}
NOT_A_FIT = {"stage": "Not a fit", "not_a_fit_reason": "No reply"}
CONVERTED = {
    "stage": "Converted", "converted_at": datetime(2026, 12, 1, 9, 0, tzinfo=timezone.utc)
}
# The state in which the action is allowed, and one in which it is refused with 409.
RIGHT_STATE = {32: LOST, 41: NOT_A_FIT}
WRONG_STATE = {
    27: WON, 29: WON, 30: LOST, 31: WON, 32: {}, 38: CONVERTED, 39: CONVERTED, 40: NOT_A_FIT, 41: {}
}

# SC-009: the answer about a hidden record comes in less than 1 second.
NO_WAIT_SECONDS = 1.0
# A request that must wait is still waiting after this time.
WAITS_SECONDS = 0.5

LOCKED_READ = re.compile(r"FOR (SHARE|UPDATE)|LOCK IN SHARE MODE")


# ---------------------------------------------------------------------------
# People, records and requests


@pytest.fixture(autouse=True)
def _fixed_clock(clock):
    """Won and Lost save the date of today: never the PC's real date."""
    return clock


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
def record_of(people, make_account, make_contact, make_opportunity, make_lead):
    """record_of(number, name, state=None) -> the id of a new record of this person, of the kind
    and in a state for this endpoint. An Opportunity belongs to an Account of the same person."""

    def _record_of(number, name, state=None):
        kind, owner = ENDPOINTS[number][1], people[name]
        if state is None:
            state = RIGHT_STATE.get(number, {})
        if kind == "account":
            return make_account(owner=owner, name="Old name", phone="078-1").id
        if kind == "contact":
            return make_contact(owner=owner, last_name="Old name", phone="078-1").id
        if kind == "lead":
            return make_lead(owner=owner, last_name="Old name", phone="078-1", **state).id
        account = make_account(owner=owner)
        return make_opportunity(
            owner=owner, account=account, name="Old name", amount=1000, **state
        ).id

    return _record_of


def _path(kind, record_id):
    return f"/api/{MODELS[kind].__tablename__}/{record_id}"


def _send(client, headers, number, record_id, changes=None):
    """`changes` is sent together with the body of the endpoint."""
    method, kind, _ = ENDPOINTS[number]
    body = {**BODIES[number], **(changes or {})} if number in BODIES else None
    path = _path(kind, record_id) + ACTIONS.get(number, "")
    return client.request(method, path, json=body, headers=headers)


def _row(db, kind, record_id):
    """The saved row with every column, or None."""
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    table = MODELS[kind].__table__
    return db.execute(select(table).where(table.c.id == record_id)).one_or_none()


def _values(row):
    """The row without the time of the last change, to compare it after a colleague's change."""
    return {name: value for name, value in row._asdict().items() if name != "updated_at"}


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
    record_id = record_of(number, "ken")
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


@pytest.mark.parametrize("number", [n for n in ENDPOINTS if n not in NOT_FOR_A_SALES_REP])
def test_the_own_record_of_a_sales_rep_got_another_owner(
    quiet_client, db, ids, headers, record_of, on_an_older_session, number
):
    """US8-1 as Ken. LOCK PROOF 1."""
    kind = ENDPOINTS[number][1]
    record_id = record_of(number, "ken")
    before = _row(db, kind, record_id)
    response = on_an_older_session(
        [(MODELS[kind], record_id)],
        _changes("another owner", kind, record_id, ids),
        lambda: _send(quiet_client, headers["ken"], number, record_id),
    )
    assert (response.status_code, response.json()) == (404, NOT_FOUND)
    assert _values(_row(db, kind, record_id)) == {**_values(before), "owner_id": ids["yui"]}


@pytest.mark.parametrize("number", ANSWERS)
def test_the_answer_has_what_a_colleague_saved_meanwhile(
    quiet_client, ids, headers, record_of, on_an_older_session, number
):
    """Only what was sent is changed, and the answer shows the record and owner of now.
    LOCK PROOF 1."""
    kind = ENDPOINTS[number][1]
    record_id = record_of(number, "ken")
    model, name = MODELS[kind], "last_name" if kind in ("contact", "lead") else "name"
    response = on_an_older_session(
        [(model, record_id), (User, ids["ken"])],
        [update(model).where(model.id == record_id).values({name: "New name"}),
         _set_user(ids["ken"], full_name="Ken M.")],
        lambda: _send(quiet_client, headers["mari"], number, record_id),
    )
    assert response.status_code == 200, response.text
    body = response.json()
    field, value = CHANGED[number]
    assert (body[name], body[field], body["owner"]["full_name"]) == ("New name", value, "Ken M.")


# How the record is hidden from Mari: before her request, or only since its snapshot.
@pytest.mark.parametrize("hidden", ["always", "since the snapshot"])
@pytest.mark.parametrize("number", WRONG_STATE)
def test_a_hidden_record_in_a_wrong_state_is_not_found(
    quiet_client, db, ids, headers, record_of, on_an_older_session, number, hidden
):
    """contracts/api.md "Order of checks": 404 comes before the state. A 409 would show that the
    record exists, and its stage. LOCK PROOF 2."""
    kind = ENDPOINTS[number][1]
    record_id = record_of(number, "yui" if hidden == "always" else "ken", WRONG_STATE[number])
    before = _row(db, kind, record_id)
    if hidden == "always":
        response = _send(quiet_client, headers["mari"], number, record_id)
    else:
        response = on_an_older_session(
            [(MODELS[kind], record_id), (User, ids["ken"])],
            _changes("the owner changes team", kind, record_id, ids),
            lambda: _send(quiet_client, headers["mari"], number, record_id),
        )
    assert (response.status_code, response.json()) == (404, NOT_FOUND)
    # The control: the state really is a wrong one for somebody who sees the record.
    assert _send(quiet_client, headers["aiko"], number, record_id).status_code == 409
    assert _row(db, kind, record_id) == before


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
    record_id = record_of(number, owner)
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
REFUSED = [(number, "sato", "ken") for number in ENDPOINTS] + [
    (number, "ken", "ken") for number in NOT_FOR_A_SALES_REP
]


@pytest.mark.parametrize(("number", "who", "owner"), REFUSED)
def test_a_refused_action_is_answered_at_once(
    quiet_client, db, headers, record_of, other_session, while_locked, number, who, owner
):
    """contracts/api.md "Order of checks": also 403 before any waiting. LOCK PROOF 3."""
    kind = ENDPOINTS[number][1]
    record_id = record_of(number, owner)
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
    record_id = record_of(number, "ken")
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
    record_id = record_of(number, "ken")
    expected = _values(_row(db, kind, record_id))
    if what == "another owner":
        expected["owner_id"] = ids["yui"]
    for change in _changes(what, kind, record_id, ids):
        other_session.execute(change)  # not committed
    waited, response = while_locked(
        lambda: _send(quiet_client, headers["mari"], number, record_id),
        WAITS_SECONDS,
        other_session.commit,
    )
    assert waited
    assert (response.status_code, response.json()) == (404, NOT_FOUND)
    assert _values(_row(db, kind, record_id)) == expected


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
    record_id = record_of(number, "yui")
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
    record_id = record_of(number, "ken")
    statements.clear()
    assert _send(client, headers["mari"], number, record_id).status_code == status
    locked = [s for s in statements if LOCKED_READ.search(s)]
    assert [re.search(r"FROM (\w+)", s).group(1) for s in locked] == [
        MODELS[kind].__tablename__, "users"
    ]
    assert "FOR UPDATE" in locked[0]
    assert "FOR UPDATE" not in locked[1]  # shared: two records of one owner can be saved at once


ANSWER_CASES = [(number, "mari") for number in ANSWERS] + [(number, "ken") for number in EDITS]


@pytest.mark.parametrize(("number", "new_owner"), ANSWER_CASES)
def test_the_answer_is_built_after_the_flush_and_before_the_commit(
    client, ids, headers, record_of, statements, monkeypatch, number, new_owner
):
    """`allowed` is asked for the owner that is saved, and nothing is read after the commit. A
    record of Mari stays hers, or an edit gives it to Ken."""
    kind = ENDPOINTS[number][1]
    record_id = record_of(number, "mari")
    changes = {"owner_id": ids["ken"]} if new_owner == "ken" else {}
    if number in (18, 27):
        changes["account_id"] = record_of(13, "mari")
    if number == 27:  # sent as text, saved as a number and a date
        changes |= {"amount": "2,500", "expected_close_date": "2027-02-01"}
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
    assert asked == [(ids[new_owner], ids[new_owner], True)]
    assert statements.count("COMMIT") == 1
    assert statements[-1] == "COMMIT"

    body = response.json()
    field, value = CHANGED[number]
    assert (body["owner"]["id"], body[field]) == (ids[new_owner], value)
    if number in (18, 27):
        assert body["account"]["id"] == changes["account_id"]
    # The answer is the same as the one of a new request.
    assert client.get(_path(kind, record_id), headers=headers["mari"]).json() == body


# ---------------------------------------------------------------------------
# 1213 / 1205 (FR-049), without 14 and 28 (test_activity_concurrency.py). T043 does this for every
# save.

ERROR_CASES = [
    (number, where)
    for number, (method, kind, _) in ENDPOINTS.items()
    if number not in (14, 28)
    for where in (
        "FOR UPDATE",
        "FROM users.*(FOR SHARE|LOCK IN SHARE MODE)",
        f"^{'DELETE FROM' if method == 'DELETE' else 'UPDATE'} {MODELS[kind].__tablename__}",
        "commit",
    )
]


@pytest.fixture
def no_lock_is_left(test_engine):
    """An action that does not roll back after a refused commit gives its connection back to the
    pool with its locks, and the next test would wait for them. Close every connection then."""
    yield
    test_engine.dispose()


@pytest.mark.parametrize("code", [1213, 1205])
@pytest.mark.parametrize(("number", "where"), ERROR_CASES)
def test_a_deadlock_or_lock_wait_timeout_asks_to_try_again(
    quiet_client, db, headers, record_of, no_lock_is_left, break_statement,  # noqa: F811
    number, where, code
):
    """The whole action is inside try_again_on_lock_conflict: each of its steps can fail."""
    kind = ENDPOINTS[number][1]
    record_id = record_of(number, "ken")
    before = _row(db, kind, record_id)
    stopped = break_statement(where, code)
    response = _send(quiet_client, headers["mari"], number, record_id)
    assert len(stopped) == 1, "the error was not raised where the test wanted it"
    assert (response.status_code, response.json()) == (409, TRY_AGAIN)
    assert _row(db, kind, record_id) == before
