"""Changes of a record that is hidden, or becomes hidden, at the same moment (specs/005-roles-access
US8-1 to US8-4; FR-035 to FR-038, FR-049; SC-003, SC-009; research.md §3 to §5).

Stop 2b: edit and delete of an Account (13, 14) and of a Contact (18, 19). Stop 2c: every change of
an Opportunity (27 to 32) and of a Lead (38 to 41). Stop 2d: Convert (44), its Lead in the table
ENDPOINTS and its chosen Account and Contact in their own part; the Activities (47 to 50); the
creates (11, 16, 24, 36). Stop 7a: the table of every id that the app takes (T071, the last part):
a too large id is answered as an unknown one, and each id of a change names its case (b).

(a) Older snapshot, as in test_activity_concurrency.py: the request runs on a session whose
    snapshot AND objects still hold what someone else has changed since.
(b) Another open transaction has locked the record: a hidden one is answered at once, exactly as
    an unknown one; a visible one makes the request wait.

Lock proof (T034), three runs of services/record_access.py; each time tests here must fail:
1. without FOR UPDATE and populate_existing: (a);
2. without the fresh read of the owner: (a), the changes of the owner's team and role;
3. without the first read without a lock: (b), the hidden records.
For 27 to 32 and 38 to 41 (T037) the proof was the code before stop 2c, for 44, 47 to 50 and the
creates (T041, T043) the code before stop 2d. Delete an Account against an edit (T042): without the
answer of `_account_gone_or_raise`, "the delete first" with the new Account gives a 500.

The rules are the real ones of the four roles. The `hide` fixture would prove nothing in (b): it
filters on the id itself, so MySQL never comes to the lock.

No test can hang: every wait has a time limit, and every transaction a test keeps open is rolled
back and closed in a fixture or a `finally`, also when the test fails.
"""

import re
import threading
import time
from collections import Counter
from datetime import date, datetime, timezone
from importlib import import_module
from types import SimpleNamespace
from typing import NamedTuple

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
    Activity,
    Contact,
    Lead,
    Opportunity,
    User,
)
from tests.conftest import PARALLEL_TIMEOUT_SECONDS

# From the tests of the Activities: the simulated MySQL errors (a fixture, used by its name), the
# standard 500, and the requests 47 to 50.
from tests.test_activity_concurrency import (
    INTERNAL_ERROR,
    _before_mark,
    break_statement,  # noqa: F401
)
from tests.test_activity_concurrency import _request as _activity_request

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
    44: ("POST", "lead", 200),
}
EDITS = [number for number, (method, _, _) in ENDPOINTS.items() if method == "PATCH"]
# The endpoints that answer with the record.
ANSWERS = [number for number, (_, _, status) in ENDPOINTS.items() if status == 200]
# A Sales Rep may never delete an Account or an Opportunity.
NOT_FOR_A_SALES_REP = [14, 28]
MODELS = {
    "account": Account, "contact": Contact, "opportunity": Opportunity, "lead": Lead,
    "activity": Activity,
}
UNKNOWN_ID = 999_999
NEW_PHONE = "078-999-9999"

# The path after the id.
ACTIONS = {
    29: "/move", 30: "/won", 31: "/lost", 32: "/reopen", 40: "/not-a-fit", 41: "/reopen",
    44: "/convert",
}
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
    44: {"account_choice": "new", "contact_choice": "new",
         "opportunity": {"name": "Kobe renewal", "expected_close_date": "2027-02-15"}},
}
CHANGED = {
    13: ("phone", NEW_PHONE), 18: ("phone", NEW_PHONE), 27: ("description", "New text"),
    29: ("stage", "Proposal"), 30: ("stage", "Won"), 31: ("stage", "Lost"),
    32: ("stage", "Discovery"), 38: ("phone", NEW_PHONE), 40: ("stage", "Not a fit"),
    41: ("stage", "Contacted"), 44: ("stage", "Converted"),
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
    27: WON, 29: WON, 30: LOST, 31: WON, 32: {}, 38: CONVERTED, 39: CONVERTED, 40: NOT_A_FIT, 41: {},
    44: CONVERTED,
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


def _everything(db):
    """Every saved row of every kind of record, to compare "nothing is saved"."""
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    return {
        kind: db.execute(select(model.__table__).order_by(model.__table__.c.id)).all()
        for kind, model in MODELS.items()
    }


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
# Convert (44): the chosen Account and Contact (FR-036). Its Lead is in the tests above.

CHOSEN = ["account", "contact"]
ACCOUNT_REFUSED = {"account_id": "Choose an Account from the list."}
CONTACT_REFUSED = {"contact_id": "Choose a Contact from the list."}
# Without the Account the Contact is always refused too (004 research.md §4).
REFUSED_FIELDS = {"account": ACCOUNT_REFUSED | CONTACT_REFUSED, "contact": CONTACT_REFUSED}


@pytest.fixture
def conversion(people, make_account, make_contact, make_lead):
    """conversion(kind, owner, who, lead_owner, **state) -> the ids of a Lead, an Account and its
    Contact. The chosen record of this kind belongs to `owner`, the rest to `who`, who asks."""

    def _conversion(kind, owner, who="mari", lead_owner=None, **state):
        people_ = {"account": who, "contact": who, kind: owner}
        account = make_account(owner=people[people_["account"]], name="Old name")
        contact = make_contact(owner=people[people_["contact"]], account=account)
        lead = make_lead(owner=people[lead_owner or who], **state)
        return {"lead": lead.id, "account": account.id, "contact": contact.id}

    return _conversion


def _convert(client, headers, chosen):
    body = {"account_choice": "existing", "account_id": chosen["account"],
            "contact_choice": "existing", "contact_id": chosen["contact"]}
    return _send(client, headers, 44, chosen["lead"], body)


def _assert_refused(response, kind):
    assert response.status_code == 422, response.text
    assert response.json()["error"]["fields"] == REFUSED_FIELDS[kind]


@pytest.mark.parametrize("what", WHAT)
@pytest.mark.parametrize("kind", CHOSEN)
def test_a_chosen_record_that_became_hidden_after_the_snapshot(
    quiet_client, db, ids, headers, conversion, on_an_older_session, kind, what
):
    """US8-1 for Convert: the answer of an unknown one, and nothing is saved."""
    chosen = conversion(kind, "ken")
    after_the_colleague = []

    def _request():
        after_the_colleague.append(_everything(db))
        return _convert(quiet_client, headers["mari"], chosen)

    response = on_an_older_session(
        [(Account, chosen["account"]), (Contact, chosen["contact"]), (User, ids["ken"]),
         (User, ids["rin"])],
        _changes(what, kind, chosen[kind], ids),
        _request,
    )
    _assert_refused(response, kind)
    assert _everything(db) == after_the_colleague[0]


def test_a_chosen_contact_that_left_the_account_after_the_snapshot(
    quiet_client, db, headers, conversion, on_an_older_session
):
    chosen = conversion("contact", "ken")
    response = on_an_older_session(
        [(Contact, chosen["contact"])],
        [update(Contact).where(Contact.id == chosen["contact"]).values(account_id=None)],
        lambda: _convert(quiet_client, headers["mari"], chosen),
    )
    _assert_refused(response, "contact")
    assert _row(db, "lead", chosen["lead"]).stage == "New"


@pytest.mark.parametrize(("who", "owner"), HIDDEN)
@pytest.mark.parametrize("kind", CHOSEN)
def test_a_hidden_chosen_record_that_someone_saves_is_refused_at_once(
    quiet_client, db, headers, conversion, other_session, while_locked, kind, who, owner
):
    """US8-2, SC-009: as an unknown id, in less than 1 second. Who deletes an Account also holds
    its Contacts, so the visible Contact of a hidden Account must not be waited for either."""
    chosen = conversion(kind, owner, who)
    unknown = _convert(quiet_client, headers[who], {**chosen, kind: UNKNOWN_ID})
    before = _everything(db)
    _lock(other_session, kind, chosen[kind])
    if kind == "account":
        _lock(other_session, "contact", chosen["contact"])
    waited, response = while_locked(
        lambda: _convert(quiet_client, headers[who], chosen), NO_WAIT_SECONDS
    )
    assert not waited, "Convert waited for the lock on a hidden record"
    _assert_refused(response, kind)
    assert response.json() == unknown.json()
    assert _everything(db) == before


# (who asks, whose Lead, its state, the answer): refused because of the Lead.
LEAD_REFUSED = [("sato", "ken", {}, 403), ("mari", "yui", {}, 404), ("mari", "ken", CONVERTED, 409)]


@pytest.mark.parametrize(("who", "lead_owner", "state", "status"), LEAD_REFUSED)
def test_the_chosen_records_are_read_only_after_the_checks_of_the_lead(
    quiet_client, headers, conversion, other_session, while_locked, statements,
    who, lead_owner, state, status
):
    """contracts/api.md "Order of checks", Convert."""
    chosen = conversion("account", "ken", "mari", lead_owner, **state)
    for kind in CHOSEN:
        _lock(other_session, kind, chosen[kind])
    statements.clear()
    waited, response = while_locked(
        lambda: _convert(quiet_client, headers[who], chosen), NO_WAIT_SECONDS
    )
    assert (waited, response.status_code) == (False, status)
    assert [s for s in statements if re.search("FROM (accounts|contacts)", s)] == []


@pytest.mark.parametrize("kind", CHOSEN)
def test_a_visible_chosen_record_that_someone_saves_makes_convert_wait(
    quiet_client, headers, conversion, other_session, while_locked, kind
):
    """The control for the tests above."""
    chosen = conversion(kind, "ken")
    _lock(other_session, kind, chosen[kind])
    waited, response = while_locked(
        lambda: _convert(quiet_client, headers["mari"], chosen), WAITS_SECONDS
    )
    assert waited
    assert response.status_code == 200, response.text


@pytest.mark.parametrize("what", ["another owner", "the owner changes team"])
@pytest.mark.parametrize("kind", CHOSEN)
def test_a_waiting_convert_sees_what_was_saved(
    quiet_client, db, ids, headers, conversion, other_session, while_locked, kind, what
):
    chosen = conversion(kind, "ken")
    before = _everything(db)
    for change in _changes(what, kind, chosen[kind], ids):
        other_session.execute(change)  # not committed
    waited, response = while_locked(
        lambda: _convert(quiet_client, headers["mari"], chosen),
        WAITS_SECONDS,
        other_session.commit,
    )
    assert waited
    _assert_refused(response, kind)
    after = _everything(db)
    assert (after["lead"], after["opportunity"]) == (before["lead"], [])


def test_convert_locks_in_the_order_of_the_table(client, headers, conversion, statements):
    """research.md §4: the Lead and its owner, the Account and its owner, the Contact and its
    owner. Only the Lead is locked for a change, so two Leads can use one Account at once."""
    chosen = conversion("account", "ken")
    statements.clear()
    assert _convert(client, headers["mari"], chosen).status_code == 200
    locked = [s for s in statements if LOCKED_READ.search(s)]
    assert [re.search(r"FROM (\w+)", s).group(1) for s in locked] == [
        "leads", "users", "accounts", "users", "contacts", "users"
    ]
    assert ["FOR UPDATE" in s for s in locked] == [True] + [False] * 5


# ---------------------------------------------------------------------------
# Activities (47 to 50): the right before the first lock and after it (FR-037)

ACTIVITY_STATUS = {47: 201, 48: 204, 49: 200, 50: 200}
ACTIVITY_CASES = [
    (number, kind) for number in ACTIVITY_STATUS for kind in ("account", "opportunity")
]


@pytest.fixture
def activity_on(db, record_of, make_activity):
    """activity_on(number, kind, name) -> the ids of a record of this person and of an Activity
    on it, which 49 and 50 really change."""

    def _activity_on(number, kind, name):
        record_id = record_of(13 if kind == "account" else 27, name)
        values = _before_mark(number) if number in (49, 50) else {}
        return record_id, make_activity(**{kind: db.get(MODELS[kind], record_id)}, **values).id

    return _activity_on


@pytest.mark.parametrize("what", WHAT)
@pytest.mark.parametrize(("number", "kind"), ACTIVITY_CASES)
def test_an_activity_whose_record_became_hidden_after_the_snapshot(
    quiet_client, db, ids, headers, activity_on, on_an_older_session, number, kind, what
):
    """US8-1, FR-037: 404 for Mari, and nothing is saved."""
    record_id, activity_id = activity_on(number, kind, "ken")
    after_the_colleague = []

    def _request():
        after_the_colleague.append(_everything(db))
        return _activity_request(
            quiet_client, headers["mari"], number, kind, record_id, activity_id
        )()

    response = on_an_older_session(
        [(MODELS[kind], record_id), (Activity, activity_id), (User, ids["ken"]),
         (User, ids["rin"])],
        _changes(what, kind, record_id, ids),
        _request,
    )
    assert (response.status_code, response.json()) == (404, NOT_FOUND)
    assert _everything(db) == after_the_colleague[0]


@pytest.mark.parametrize(("number", "kind"), [c for c in ACTIVITY_CASES if c[0] != 48])
def test_the_answer_for_an_activity_has_the_record_and_owner_of_now(
    quiet_client, ids, headers, activity_on, on_an_older_session, number, kind
):
    record_id, activity_id = activity_on(number, kind, "ken")
    model = MODELS[kind]
    response = on_an_older_session(
        [(model, record_id), (User, ids["ken"])],
        [update(model).where(model.id == record_id).values(name="New name"),
         _set_user(ids["ken"], full_name="Ken M.")],
        _activity_request(quiet_client, headers["mari"], number, kind, record_id, activity_id),
    )
    assert response.status_code == ACTIVITY_STATUS[number], response.text
    record = response.json()["record"]
    assert (record["name"], record["owner"]["full_name"]) == ("New name", "Ken M.")


# (who asks, whose record, the answer)
ACTIVITY_REFUSED = [(who, owner, 404, NOT_FOUND) for who, owner in HIDDEN] + [
    ("sato", "ken", 403, FORBIDDEN), ("sato", "sato", 403, FORBIDDEN)
]


@pytest.mark.parametrize(("who", "owner", "status", "body"), ACTIVITY_REFUSED)
@pytest.mark.parametrize(("number", "kind"), ACTIVITY_CASES)
def test_a_refused_activity_on_a_record_that_someone_saves_is_answered_at_once(
    quiet_client, db, headers, activity_on, other_session, while_locked, statements,
    number, kind, who, owner, status, body
):
    """US8-2, US8-3, SC-009: in less than 1 second, and without any lock."""
    record_id, activity_id = activity_on(number, kind, owner)
    before = _everything(db)
    _lock(other_session, kind, record_id)
    _lock(other_session, "activity", activity_id)
    statements.clear()
    waited, response = while_locked(
        _activity_request(quiet_client, headers[who], number, kind, record_id, activity_id),
        NO_WAIT_SECONDS,
    )
    assert not waited, "the request waited although it is refused"
    assert (response.status_code, response.json()) == (status, body)
    assert [s for s in statements if LOCKED_READ.search(s)] == []
    assert _everything(db) == before


@pytest.mark.parametrize(("number", "kind"), ACTIVITY_CASES)
def test_an_allowed_activity_on_a_record_that_someone_saves_waits(
    quiet_client, headers, activity_on, other_session, while_locked, number, kind
):
    """The control for the test above."""
    record_id, activity_id = activity_on(number, kind, "ken")
    _lock(other_session, kind, record_id)
    waited, response = while_locked(
        _activity_request(quiet_client, headers["mari"], number, kind, record_id, activity_id),
        WAITS_SECONDS,
    )
    assert waited
    assert response.status_code == ACTIVITY_STATUS[number], response.text


@pytest.mark.parametrize("what", ["another owner", "the owner changes team"])
@pytest.mark.parametrize(("number", "kind"), ACTIVITY_CASES)
def test_a_waiting_activity_sees_what_was_saved(
    quiet_client, db, ids, headers, activity_on, other_session, while_locked, number, kind, what
):
    record_id, activity_id = activity_on(number, kind, "ken")
    before = _everything(db)["activity"]
    for change in _changes(what, kind, record_id, ids):
        other_session.execute(change)  # not committed
    waited, response = while_locked(
        _activity_request(quiet_client, headers["mari"], number, kind, record_id, activity_id),
        WAITS_SECONDS,
        other_session.commit,
    )
    assert waited
    assert (response.status_code, response.json()) == (404, NOT_FOUND)
    assert _everything(db)["activity"] == before


@pytest.mark.parametrize(("number", "kind"), ACTIVITY_CASES)
def test_an_activity_locks_its_record_the_owner_and_then_itself(
    client, headers, activity_on, statements, number, kind
):
    """research.md §4: the record and its owner shared, only the Activity for a change."""
    record_id, activity_id = activity_on(number, kind, "ken")
    statements.clear()
    response = _activity_request(client, headers["mari"], number, kind, record_id, activity_id)()
    assert response.status_code == ACTIVITY_STATUS[number]
    locked = [s for s in statements if LOCKED_READ.search(s)]
    expected = [(MODELS[kind].__tablename__, False), ("users", False), ("activities", True)]
    assert [(re.search(r"FROM (\w+)", s).group(1), "FOR UPDATE" in s) for s in locked] == (
        expected[:2] if number == 47 else expected
    )


# ---------------------------------------------------------------------------
# The creates (11, 16, 24, 36)

# endpoint -> (kind of record, what is sent, and the Account for 16 and 24)
CREATES = {
    11: ("account", {"name": "New one"}),
    16: ("contact", {"last_name": "New one"}),
    24: ("opportunity", {"name": "New one", "amount": "2,500", "expected_close_date": "2027-02-01"}),
    36: ("lead", {"last_name": "New one", "company": "Kobe", "email": "new@example.com"}),
}


@pytest.fixture
def create(record_of):
    """create(client, headers, number) -> a call that sends the create."""

    def _create(client, headers, number):
        kind, body = CREATES[number]
        if number in (16, 24):
            body = {**body, "account_id": record_of(13, "mari")}
        path = f"/api/{MODELS[kind].__tablename__}"
        return lambda: client.post(path, json=body, headers=headers)

    return _create


@pytest.mark.parametrize("number", CREATES)
def test_the_answer_of_a_create_is_built_before_the_commit(
    client, headers, create, statements, number
):
    kind = CREATES[number][0]
    call = create(client, headers["mari"], number)
    statements.clear()
    response = call()
    assert response.status_code == 201, response.text
    assert statements.count("COMMIT") == 1
    assert statements[-1] == "COMMIT"
    # The answer is the same as the one of a new request.
    path = _path(kind, response.json()["id"])
    assert client.get(path, headers=headers["mari"]).json() == response.json()


# ---------------------------------------------------------------------------
# Delete an Account (14) against an edit that sets another Account (18, 27): opposite directions
# (research.md §4, "Tests of the pairs"). 409 try_again is always allowed here: MySQL decides whether
# one side waits or is stopped. One order really gives a deadlock, see the last test of this part.

RACES = 10
# How long the first side keeps its locks when the order is fixed, so that the other really waits.
HOLD_SECONDS = 0.5

PAIRS = [(number, deleted) for number in (18, 27) for deleted in ("new", "old")]
# The other field that the edit sends: its name, what is sent, and what is saved.
OTHER_FIELD = {18: ("phone", NEW_PHONE, NEW_PHONE), 27: ("amount", "2,500", 2500)}


@pytest.fixture
def pair(people, make_account, make_contact, make_opportunity, make_activity):
    """pair(number, deleted) -> a record in the "old" Account that the edit moves to the "new" one.
    The Account that is deleted has one more Contact and an Activity."""

    def _pair(number, deleted):
        mari = people["mari"]
        accounts = {name: make_account(owner=mari, name=name) for name in ("old", "new")}
        if number == 18:
            record = make_contact(owner=mari, account=accounts["old"], phone="078-1")
        else:
            record = make_opportunity(owner=mari, account=accounts["old"], amount=1000)
        return SimpleNamespace(
            number=number, kind=ENDPOINTS[number][1], record=record.id,
            old=accounts["old"].id, new=accounts["new"].id, deleted=accounts[deleted].id,
            contact=make_contact(owner=mari, account=accounts[deleted]).id,
            activity=make_activity(owner=mari, account=accounts[deleted]).id,
            before=getattr(record, OTHER_FIELD[number][0]),
        )

    return _pair


@pytest.fixture
def ended(test_engine):
    """The sides (14, 18, 27) in the order in which their transactions end, by commit or rollback.
    The first FOR UPDATE of a request shows which one it is."""
    sides = {"accounts": 14, "contacts": 18, "opportunities": 27}
    order = []

    def _statement(conn, cursor, statement, parameters, context, executemany):
        found = re.search(r"FROM (\w+).*FOR UPDATE", statement, re.DOTALL)
        if found and found.group(1) in sides:
            conn.info["side"] = sides[found.group(1)]

    def _end(conn):
        side = conn.info.pop("side", None)
        if side is not None:
            order.append(side)

    listeners = [("before_cursor_execute", _statement), ("commit", _end), ("rollback", _end)]
    for name, listener in listeners:
        event.listen(test_engine, name, listener)
    yield order
    for name, listener in listeners:
        event.remove(test_engine, name, listener)


def _edit_and_delete(client, headers, case):
    """The two requests, as calls."""
    name, sent, _ = OTHER_FIELD[case.number]
    changes = {"account_id": case.new, name: sent}
    return (
        lambda: _send(client, headers, case.number, case.record, changes),
        lambda: _send(client, headers, 14, case.deleted),
    )


def _outcome(response):
    """The status, and for a refusal its code or its fields."""
    assert not isinstance(response, BaseException), repr(response)
    if response.status_code < 300:
        return response.status_code
    error = response.json()["error"]
    return response.status_code, error.get("fields") or error["code"]


REFUSED_EDIT = (422, ACCOUNT_REFUSED)
HAS_OPPORTUNITIES = (409, "account_has_opportunities")
TRY_AGAIN_OUTCOME = (409, "try_again")


def _check_pair(db, case, edited, deleted):
    """Only the allowed answers, and nothing is half saved."""
    assert edited in (200, REFUSED_EDIT, TRY_AGAIN_OUTCOME)
    allowed = [204, TRY_AGAIN_OUTCOME] + ([HAS_OPPORTUNITIES] if case.number == 27 else [])
    assert deleted in allowed

    # The delete: all or nothing.
    is_there = _row(db, "account", case.deleted) is not None
    assert is_there == (deleted != 204)
    assert _row(db, "contact", case.contact).account_id == (case.deleted if is_there else None)
    assert (_row(db, "activity", case.activity) is not None) == is_there

    # The edit: all or nothing. A Contact whose Account was deleted has none.
    name, _, saved = OTHER_FIELD[case.number]
    row = _row(db, case.kind, case.record)
    assert getattr(row, name) == (saved if edited == 200 else case.before)
    account_id = case.new if edited == 200 else case.old
    assert row.account_id == (
        account_id if _row(db, "account", account_id) is not None else None
    )
    for model in (Contact, Opportunity):
        gone = model.account_id.is_not(None) & model.account_id.not_in(select(Account.id))
        assert db.scalars(select(model.id).where(gone)).all() == []


@pytest.mark.parametrize(("number", "deleted"), PAIRS)
def test_delete_of_an_account_and_an_edit_at_once(
    quiet_client, db, headers, pair, ended, at_once, number, deleted
):
    """Without a fixed order. `pytest -s` shows how often each side ended first."""
    first = Counter()
    for run in range(RACES):
        case = pair(number, deleted)
        calls = _edit_and_delete(quiet_client, headers["mari"], case)
        ended.clear()
        if run % 2:  # the delete starts a little earlier
            answers = at_once(calls[::-1])[::-1]
        else:
            answers = at_once(calls)
        outcomes = [_outcome(answer) for answer in answers]
        stopped = [
            f"try_again for {side}"
            for side, outcome in zip((number, 14), outcomes, strict=True)
            if outcome == TRY_AGAIN_OUTCOME
        ]
        first[" and ".join(stopped) or ended[0]] += 1
        _check_pair(db, case, *outcomes)
    print(f"\n14 against {number}, the {deleted} Account deleted; first: {dict(first)}")


@pytest.fixture
def pause_after(test_engine):
    """pause_after(where) -> an Event: after the next matching statement its transaction stays open,
    with its locks, for HOLD_SECONDS."""
    listeners = []

    def _install(where):
        reached = threading.Event()

        def _pause(conn, cursor, statement, parameters, context, executemany):
            if not reached.is_set() and re.search(where, statement, re.DOTALL):
                reached.set()
                time.sleep(HOLD_SECONDS)

        event.listen(test_engine, "after_cursor_execute", _pause)
        listeners.append(_pause)
        return reached

    yield _install
    for listener in listeners:
        event.remove(test_engine, "after_cursor_execute", listener)


# (endpoint, the deleted Account, who is first) -> the answers of the edit and of the delete
FIXED_ORDER = {
    (18, "new", "edit"): (200, 204),
    (18, "new", "delete"): (REFUSED_EDIT, 204),
    (18, "old", "edit"): (200, 204),
    (18, "old", "delete"): (200, 204),
    (27, "new", "edit"): (200, HAS_OPPORTUNITIES),
    (27, "new", "delete"): (REFUSED_EDIT, 204),
    (27, "old", "edit"): (200, 204),
    (27, "old", "delete"): (200, HAS_OPPORTUNITIES),
}


@pytest.mark.parametrize(("number", "deleted", "first"), FIXED_ORDER)
def test_delete_of_an_account_and_an_edit_in_a_fixed_order(
    quiet_client, db, headers, pair, ended, at_once, pause_after, other_session,
    number, deleted, first
):
    """The first side has written and keeps its locks while the second runs. LOCK PROOF (T042)."""
    case = pair(number, deleted)
    edit, delete_ = _edit_and_delete(quiet_client, headers["mari"], case)
    ended.clear()
    if (number, deleted, first) == (27, "old", "delete"):
        # The database refuses this delete at once, so there is nothing to keep open. Another
        # transaction holds the Opportunity instead, and the edit waits until the delete is refused.
        _lock(other_session, "opportunity", case.record)

        def delete_then_free_the_edit():
            try:
                time.sleep(HOLD_SECONDS)
                return delete_()
            finally:
                other_session.rollback()

        answers = at_once([edit, delete_then_free_the_edit])
    else:
        table = MODELS[case.kind].__tablename__
        reached = pause_after(f"^UPDATE {table}" if first == "edit" else "^DELETE FROM accounts")

        def after_the_first(call):
            def _run():
                assert reached.wait(PARALLEL_TIMEOUT_SECONDS), "the first side did not write"
                return call()

            return _run

        if first == "edit":
            answers = at_once([edit, after_the_first(delete_)])
        else:
            answers = at_once([after_the_first(edit), delete_])
    outcomes = tuple(_outcome(answer) for answer in answers)
    assert outcomes == FIXED_ORDER[number, deleted, first]
    assert ended[0] == (number if first == "edit" else 14)
    _check_pair(db, case, *outcomes)


def test_a_real_deadlock_of_a_delete_and_an_edit(
    quiet_client, db, headers, pair, at_once, pause_after
):
    """The edit has locked the Contact but not written it yet. The delete of the old Account holds the
    Contact's entry in the index on account_id and waits for the Contact; then the edit needs that entry.
    MySQL stops one of them (1213): 409 try_again, and the other one is saved."""
    case = pair(18, "old")
    edit, delete_ = _edit_and_delete(quiet_client, headers["mari"], case)
    reached = pause_after("FROM contacts.*FOR UPDATE")

    def delete_after_the_lock():
        assert reached.wait(PARALLEL_TIMEOUT_SECONDS), "the edit did not lock the Contact"
        return delete_()

    outcomes = [_outcome(answer) for answer in at_once([edit, delete_after_the_lock])]
    assert outcomes in ([TRY_AGAIN_OUTCOME, 204], [200, TRY_AGAIN_OUTCOME])
    _check_pair(db, case, *outcomes)


# ---------------------------------------------------------------------------
# 1213 / 1205 (FR-049), for every save. 14, 28 and 47 to 50 are in test_activity_concurrency.py, 44
# with its own code in test_lead_concurrency.py.

ERROR_CASES = [
    (number, where)
    for number, (method, kind, _) in ENDPOINTS.items()
    if number not in (14, 28, 44)
    for where in (
        "FOR UPDATE",
        "FROM users.*(FOR SHARE|LOCK IN SHARE MODE)",
        f"^{'DELETE FROM' if method == 'DELETE' else 'UPDATE'} {MODELS[kind].__tablename__}",
        "commit",
    )
] + [
    (number, where)
    for number, (kind, _) in CREATES.items()
    for where in (
        # The first read of the action: the duplicate check, or the check of the chosen Account.
        "FROM leads" if number == 36 else "FROM accounts",
        f"^INSERT INTO {MODELS[kind].__tablename__}",
        "commit",
    )
] + [(16, "FROM contacts")]


@pytest.fixture
def no_lock_is_left(test_engine):
    """An action that does not roll back after a refused commit gives its connection back to the
    pool with its locks, and the next test would wait for them. Close every connection then."""
    yield
    test_engine.dispose()


@pytest.fixture
def broken_save(
    quiet_client, db, headers, record_of, create, no_lock_is_left, break_statement  # noqa: F811
):
    """Send the request with this MySQL error at this step; nothing may be saved."""

    def _run(number, where, code):
        if number in CREATES:
            call = create(quiet_client, headers["mari"], number)
        else:
            record_id = record_of(number, "ken")
            call = lambda: _send(quiet_client, headers["mari"], number, record_id)  # noqa: E731
        before = _everything(db)
        stopped = break_statement(where, code)
        response = call()
        assert len(stopped) == 1, "the error was not raised where the test wanted it"
        assert _everything(db) == before
        return response

    return _run


@pytest.mark.parametrize("code", [1213, 1205])
@pytest.mark.parametrize(("number", "where"), ERROR_CASES)
def test_a_deadlock_or_lock_wait_timeout_asks_to_try_again(broken_save, number, where, code):
    """The whole action is inside try_again_on_lock_conflict: each of its steps can fail."""
    response = broken_save(number, where, code)
    assert (response.status_code, response.json()) == (409, TRY_AGAIN)


@pytest.mark.parametrize(("number", "where"), ERROR_CASES)
def test_another_database_error_stays_a_500(broken_save, number, where):
    response = broken_save(number, where, 2013)  # lost connection
    assert (response.status_code, response.json()) == (500, INTERNAL_ERROR)


# ---------------------------------------------------------------------------
# (b) for the Account that a Contact or an Opportunity gets (16, 18, 24, 27)

CHOOSES_AN_ACCOUNT = [16, 18, 24, 27]


@pytest.fixture
def choose_account(record_of):
    """choose_account(client, headers, number, who) -> send(account_id): a create, or an edit of a
    record of this person, with this Account."""

    def _choose_account(client, headers, number, who):
        if number not in CREATES:
            record_id = record_of(number, who)
            return lambda id_: _send(client, headers[who], number, record_id, {"account_id": id_})
        kind, body = CREATES[number]
        path = f"/api/{MODELS[kind].__tablename__}"
        return lambda id_: client.post(
            path, json={**body, "account_id": id_}, headers=headers[who]
        )

    return _choose_account


@pytest.mark.parametrize(("who", "owner"), HIDDEN)
@pytest.mark.parametrize("number", CHOOSES_AN_ACCOUNT)
def test_a_hidden_account_for_a_record_that_someone_saves_is_refused_at_once(
    quiet_client, db, headers, record_of, choose_account, other_session, while_locked,
    number, who, owner
):
    """SC-003, SC-009: as an unknown id, in less than 1 second."""
    account_id = record_of(13, owner)
    send = choose_account(quiet_client, headers, number, who)
    unknown = send(UNKNOWN_ID)
    before = _everything(db)
    _lock(other_session, "account", account_id)
    waited, response = while_locked(lambda: send(account_id), NO_WAIT_SECONDS)
    assert not waited, "the request waited for the lock on a hidden Account"
    assert (response.status_code, response.json()) == (422, unknown.json())
    assert response.json()["error"]["fields"] == ACCOUNT_REFUSED
    assert _everything(db) == before


@pytest.mark.parametrize("number", CHOOSES_AN_ACCOUNT)
def test_a_visible_account_for_a_record_that_someone_saves_makes_the_request_wait(
    quiet_client, headers, record_of, choose_account, other_session, while_locked, number
):
    """The control for the test above."""
    account_id = record_of(13, "ken")
    send = choose_account(quiet_client, headers, number, "mari")
    _lock(other_session, "account", account_id)
    waited, response = while_locked(lambda: send(account_id), WAITS_SECONDS)
    assert waited
    assert response.status_code == (201 if number in CREATES else 200), response.text


# ---------------------------------------------------------------------------
# Every id that the app takes: in the path, in the query or in the body (T071)
#
# A new endpoint with an id needs an entry here, or test_every_id_of_the_app_has_an_entry fails.

# The first is one more than MySQL's INT can hold. MySQL 8.0 compares even the last one without an
# error, but nothing promises that for every version and query, so none may get to the database.
TOO_LARGE = {"INT + 1": 2_147_483_648, "10**30": 10**30, "10**400": 10**400}

MISSING = (404, NOT_FOUND)
NOTHING = (200, [])


def _refused(fields):
    error = {"code": "validation_error", "message": "Some fields are not valid.", "fields": fields}
    return 422, {"error": error}


NO_ACCOUNT = _refused(ACCOUNT_REFUSED)
NO_CONTACT = _refused(CONTACT_REFUSED)
NO_ACCOUNT_AND_CONTACT = _refused(ACCOUNT_REFUSED | CONTACT_REFUSED)
NO_OWNER = _refused({"owner_id": "Choose an owner from the list."})
NO_MANAGER = _refused({"manager_id": "Choose an active Sales Manager as manager."})

# Case (b) of T034, the test in which someone else saves the hidden record. None: nothing is
# changed, or a user is changed (6, 8, 9): FR-036 is about records, only Administrators may call
# these, and no user is hidden from them (developer, 2026-12-28).
RECORD = "test_hidden_no_wait::test_a_hidden_record_that_someone_saves_is_answered_at_once"
ACTIVITY = (
    "test_hidden_no_wait"
    "::test_a_refused_activity_on_a_record_that_someone_saves_is_answered_at_once"
)
IN_CONVERT = (
    "test_hidden_no_wait::test_a_hidden_chosen_record_that_someone_saves_is_refused_at_once"
)
ITS_ACCOUNT = (
    "test_hidden_no_wait::test_a_hidden_account_for_a_record_that_someone_saves_is_refused_at_once"
)
OWNER = "test_new_owner::test_a_refused_new_owner_is_answered_without_waiting"
SUMMARY = "test_ai_permissions::test_a_record_that_someone_saves_is_answered_at_once"

# In `sent`: the id of the record in `world`.
OF_THE_WORLD = object()

CONVERT_EXISTING = {
    "account_choice": "existing", "account_id": OF_THE_WORLD,
    "contact_choice": "existing", "contact_id": OF_THE_WORLD,
}
LOG = {"type": "Call", "activity_date": "2026-12-21", "text": "Called."}
NEW_USER = {
    "full_name": "Nao", "email": "nao@example.com", "password": "correct-password",
    "role": ROLE_SALES_REP,
}


class IdEntry(NamedTuple):
    number: int  # the endpoint
    method: str
    path: str
    place: str  # path, query or body
    name: str
    answer: tuple  # the answer for an unknown id
    case_b: str | None = None
    sent: dict | None = None  # the rest of the body


def _in_path(number, method, path, case_b=None, sent=None):
    name = re.search(r"{(\w+)}", path).group(1)
    return IdEntry(number, method, path, "path", name, MISSING, case_b, sent)


ID_ENTRIES = [
    # Users
    IdEntry(6, "POST", "/api/users", "body", "manager_id", NO_MANAGER, None, NEW_USER),
    _in_path(7, "GET", "/api/users/{user_id}"),
    _in_path(8, "PATCH", "/api/users/{user_id}", None, {"full_name": "New name"}),
    IdEntry(8, "PATCH", "/api/users/{user_id}", "body", "manager_id", NO_MANAGER),
    _in_path(9, "PUT", "/api/users/{user_id}/password", None, {"new_password": "a-new-password"}),
    # Accounts
    _in_path(12, "GET", "/api/accounts/{account_id}"),
    _in_path(13, "PATCH", "/api/accounts/{account_id}", RECORD, BODIES[13]),
    IdEntry(13, "PATCH", "/api/accounts/{account_id}", "body", "owner_id", NO_OWNER, OWNER,
            BODIES[13]),
    _in_path(14, "DELETE", "/api/accounts/{account_id}", RECORD),
    # Contacts
    IdEntry(15, "GET", "/api/contacts", "query", "account_id", NOTHING),
    IdEntry(16, "POST", "/api/contacts", "body", "account_id", NO_ACCOUNT, ITS_ACCOUNT,
            CREATES[16][1]),
    _in_path(17, "GET", "/api/contacts/{contact_id}"),
    _in_path(18, "PATCH", "/api/contacts/{contact_id}", RECORD, BODIES[18]),
    IdEntry(18, "PATCH", "/api/contacts/{contact_id}", "body", "account_id", NO_ACCOUNT,
            ITS_ACCOUNT, BODIES[18]),
    IdEntry(18, "PATCH", "/api/contacts/{contact_id}", "body", "owner_id", NO_OWNER, OWNER,
            BODIES[18]),
    _in_path(19, "DELETE", "/api/contacts/{contact_id}", RECORD),
    # Opportunities
    IdEntry(23, "GET", "/api/opportunities", "query", "account_id", NOTHING),
    IdEntry(24, "POST", "/api/opportunities", "body", "account_id", NO_ACCOUNT, ITS_ACCOUNT,
            CREATES[24][1]),
    _in_path(26, "GET", "/api/opportunities/{opportunity_id}"),
    _in_path(27, "PATCH", "/api/opportunities/{opportunity_id}", RECORD, BODIES[27]),
    IdEntry(27, "PATCH", "/api/opportunities/{opportunity_id}", "body", "account_id", NO_ACCOUNT,
            ITS_ACCOUNT, BODIES[27]),
    IdEntry(27, "PATCH", "/api/opportunities/{opportunity_id}", "body", "owner_id", NO_OWNER,
            OWNER, BODIES[27]),
    _in_path(28, "DELETE", "/api/opportunities/{opportunity_id}", RECORD),
    _in_path(29, "POST", "/api/opportunities/{opportunity_id}/move", RECORD, BODIES[29]),
    _in_path(30, "POST", "/api/opportunities/{opportunity_id}/won", RECORD),
    _in_path(31, "POST", "/api/opportunities/{opportunity_id}/lost", RECORD, BODIES[31]),
    _in_path(32, "POST", "/api/opportunities/{opportunity_id}/reopen", RECORD, BODIES[32]),
    # Leads
    _in_path(37, "GET", "/api/leads/{lead_id}"),
    _in_path(38, "PATCH", "/api/leads/{lead_id}", RECORD, BODIES[38]),
    IdEntry(38, "PATCH", "/api/leads/{lead_id}", "body", "owner_id", NO_OWNER, OWNER, BODIES[38]),
    _in_path(39, "DELETE", "/api/leads/{lead_id}", RECORD),
    _in_path(40, "POST", "/api/leads/{lead_id}/not-a-fit", RECORD, BODIES[40]),
    _in_path(41, "POST", "/api/leads/{lead_id}/reopen", RECORD, BODIES[41]),
    _in_path(42, "GET", "/api/leads/{lead_id}/convert"),
    _in_path(43, "GET", "/api/leads/{lead_id}/convert/contacts"),
    IdEntry(43, "GET", "/api/leads/{lead_id}/convert/contacts", "query", "account_id",
            (200, {"contacts": [], "email_elsewhere": []})),
    _in_path(44, "POST", "/api/leads/{lead_id}/convert", RECORD, BODIES[44]),
    IdEntry(44, "POST", "/api/leads/{lead_id}/convert", "body", "account_id",
            NO_ACCOUNT_AND_CONTACT, IN_CONVERT, CONVERT_EXISTING),
    IdEntry(44, "POST", "/api/leads/{lead_id}/convert", "body", "contact_id", NO_CONTACT,
            IN_CONVERT, CONVERT_EXISTING),
    # Activities
    IdEntry(46, "GET", "/api/activities", "query", "account_id", MISSING),
    IdEntry(46, "GET", "/api/activities", "query", "opportunity_id", MISSING),
    IdEntry(47, "POST", "/api/activities", "body", "account_id", MISSING, ACTIVITY, LOG),
    IdEntry(47, "POST", "/api/activities", "body", "opportunity_id", MISSING, ACTIVITY, LOG),
    _in_path(48, "DELETE", "/api/activities/{activity_id}", ACTIVITY),
    _in_path(49, "POST", "/api/activities/{activity_id}/done", ACTIVITY),
    _in_path(50, "POST", "/api/activities/{activity_id}/not-done", ACTIVITY),
    # AI
    IdEntry(58, "POST", "/api/ai/visit-summary", "body", "opportunity_id", MISSING, SUMMARY,
            {"language": "en"}),
    IdEntry(58, "POST", "/api/ai/visit-summary", "body", "account_id", MISSING, SUMMARY,
            {"language": "en"}),
    IdEntry(59, "POST", "/api/ai/rough-note", "body", "opportunity_id", MISSING,
            "test_ai_permissions::test_a_note_for_a_record_that_someone_saves_is_answered_at_once",
            {"note": "hello"}),
    IdEntry(59, "POST", "/api/ai/rough-note", "body", "account_id", MISSING,
            "test_ai_permissions::test_a_note_for_a_record_that_someone_saves_is_answered_at_once",
            {"note": "hello"}),
]


def _entry_name(entry):
    return f"{entry.number}-{entry.place}-{entry.name}"


@pytest.fixture
def world(ids, record_of, make_contact, make_activity, db):
    """One record of each kind, all of Ken: the ids that an entry does not test. The Account has a
    Contact and an Opportunity, so an answer for it would not be empty."""
    account_id = record_of(13, "ken")
    ken, account = db.get(User, ids["ken"]), db.get(Account, account_id)
    contact_id = make_contact(owner=ken, account=account).id
    opportunity_id = record_of(27, "ken")
    db.execute(update(Opportunity).values(account_id=account_id))
    db.commit()
    return {
        "user_id": ids["ken"], "account_id": account_id, "contact_id": contact_id,
        "opportunity_id": opportunity_id, "lead_id": record_of(38, "ken"),
        "activity_id": make_activity(owner=ken, account=account).id,
    }


def _send_id(client, headers, entry, world, value):
    """The request of the entry with this id; every other id is one that exists."""
    in_path = {**world, entry.name: value} if entry.place == "path" else world
    body = entry.sent
    if entry.place == "body":
        body = {**(entry.sent or {}), entry.name: value}
    if body is not None:
        body = {k: world[k] if v is OF_THE_WORLD else v for k, v in body.items()}
    return client.request(
        entry.method, entry.path.format(**in_path), headers=headers, json=body,
        params={entry.name: value} if entry.place == "query" else None,
    )


def _everything_and_users(db):
    users = User.__table__
    return {**_everything(db), "user": db.execute(select(users).order_by(users.c.id)).all()}


@pytest.fixture
def sent_to_the_database(test_engine):
    """Every value that goes to MySQL with a statement from now on."""
    values = []

    def _statement(conn, cursor, statement, parameters, context, executemany):
        for row in parameters if executemany else [parameters]:
            values.extend(row.values() if isinstance(row, dict) else row)

    event.listen(test_engine, "before_cursor_execute", _statement)
    yield values
    event.remove(test_engine, "before_cursor_execute", _statement)


@pytest.mark.parametrize("value", TOO_LARGE.values(), ids=TOO_LARGE)
@pytest.mark.parametrize("entry", ID_ENTRIES, ids=_entry_name)
def test_a_too_large_id_is_answered_as_an_unknown_one(
    quiet_client, db, headers, world, sent_to_the_database, entry, value
):
    """US8-4, FR-038: the same status and body, nothing is saved, and the id is checked before the
    first read (research.md §5, step 1)."""
    before = _everything_and_users(db)
    unknown = _send_id(quiet_client, headers["aiko"], entry, world, UNKNOWN_ID)
    assert (unknown.status_code, unknown.json()) == entry.answer
    response = _send_id(quiet_client, headers["aiko"], entry, world, value)
    assert (response.status_code, response.json()) == entry.answer
    assert value not in sent_to_the_database
    assert _everything_and_users(db) == before


@pytest.mark.parametrize("value", TOO_LARGE.values(), ids=TOO_LARGE)
@pytest.mark.parametrize("number", EDITS)
def test_a_too_large_owner_does_not_change_the_order_of_the_checks(
    quiet_client, db, headers, record_of, number, value
):
    """contracts/api.md "owner_id in an edit": a Sales Rep gets 403, whoever is sent (FR-020)."""
    record_id = record_of(number, "ken")
    before = _everything(db)
    response = _send(quiet_client, headers["ken"], number, record_id, {"owner_id": value})
    assert (response.status_code, response.json()) == (403, FORBIDDEN)
    assert _everything(db) == before


def _is_id_name(name):
    return name == "id" or name.endswith(("_id", "_ids"))


def _field_names(spec, schema):
    """The names of all fields of a request model, also of the models inside it."""
    if "$ref" in schema:
        schema = spec["components"]["schemas"][schema["$ref"].rsplit("/", 1)[-1]]
    for name, field in schema.get("properties", {}).items():
        yield name
        yield from _field_names(spec, field)
    for part in [*schema.get("anyOf", []), *schema.get("allOf", []), schema.get("items")]:
        if part:
            yield from _field_names(spec, part)


def _ids_of_the_app():
    """(method, path, place, name) of every id, from FastAPI's own description of the app."""
    from app.main import app
    from tests.test_access_rules import _all_routes

    spec = app.openapi()
    routes = {route.path for route in _all_routes(app.routes) if route.path.startswith("/api/")}
    assert routes == set(spec["paths"]), "a route is not in the description"
    found = set()
    for path, operations in spec["paths"].items():
        for method, operation in operations.items():
            names = [(p["in"], p["name"]) for p in operation.get("parameters", [])]
            for content in operation.get("requestBody", {}).get("content", {}).values():
                names += [("body", name) for name in _field_names(spec, content["schema"])]
            found |= {
                (method.upper(), path, place, name) for place, name in names if _is_id_name(name)
            }
    return found


def test_every_id_of_the_app_has_an_entry():
    """SC-003, SC-009 for all endpoints, also for later ones."""
    listed = [(e.method, e.path, e.place, e.name) for e in ID_ENTRIES]
    assert len(listed) == len(set(listed))
    found = _ids_of_the_app()
    assert sorted(found - set(listed)) == [], "ids of the app without an entry in ID_ENTRIES"
    assert sorted(set(listed) - found) == [], "entries for ids that the app does not take"


@pytest.mark.parametrize("entry", ID_ENTRIES, ids=_entry_name)
def test_every_id_of_a_change_has_its_case_with_an_open_transaction(entry):
    """The named test exists, and it runs for this endpoint."""
    changes_a_record = entry.method != "GET" and not entry.path.startswith("/api/users")
    assert (entry.case_b is not None) == changes_a_record
    if entry.case_b is None:
        return
    file, name = entry.case_b.split("::")
    case = getattr(import_module(f"tests.{file}"), name)
    numbers = set()
    for mark in case.pytestmark:
        names, values = mark.args
        if names == "number":
            numbers |= set(values)
        elif names[0] == "number":
            numbers |= {value[0] for value in values}
    # Without "number": all four edits with an owner, or Convert.
    assert entry.number in (numbers or {*EDITS, 44})
