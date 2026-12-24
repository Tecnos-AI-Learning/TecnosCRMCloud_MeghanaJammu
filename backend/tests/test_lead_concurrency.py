"""Lead changes at the same time (specs/004-leads US3-6, FR-019, SC-005; research.md §3).

Phase 2 (T022): the older-snapshot tests for edit and delete. MySQL's REPEATABLE READ gives
each transaction a snapshot taken at its first read, and the login check (get_current_user)
reads before the service does. An edit or delete must still see a conversion that another
user committed after that snapshot, so lead_service.get_locked reads the row with
SELECT ... FOR UPDATE and populate_existing. These tests make the request use a session whose
snapshot AND identity map already hold the old, open row: without the locked fresh read the
edit would be saved (200) and the delete would remove a converted Lead (204).

The setup and the cleanup are those of 003 research.md §9 (test_opportunity_concurrency.py):
1. the first session reads the row (its snapshot and identity map hold the old state);
2. another user changes the row in a second session and commits;
3. the request runs on the FIRST session (get_db override);
4. finally, also when the test fails: the first session is rolled back and closed (it may hold
   the row lock), and the get_db override that was there before (the client fixture's) is put
   back, not just removed.
Phase 3 (T035) added Not a fit and Reopen (without the locked fresh read, Not a fit would
mark a converted or already Not a fit Lead, and Reopen would reopen a converted or already
reopened one); phase 4 (T051) added Convert: its older-snapshot test, two Converts at once,
Convert at the same time as an Account delete and as a Contact delete (both orders), and the
1213 / 1205 answer. Every test that keeps a transaction open closes it in a fixture or a
`finally`, also when it fails, and every wait ends after PARALLEL_TIMEOUT_SECONDS.
"""

import threading
import time
from datetime import datetime, timezone

import pymysql
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, func, select
from sqlalchemy.exc import OperationalError

from app.database import get_db
from app.models import Account, Contact, Lead, Opportunity
from app.services import account_service, lead_convert, lead_service
from tests.conftest import PARALLEL_TIMEOUT_SECONDS

LEAD_CONVERTED = {
    "error": {
        "code": "lead_converted",
        "message": "This Lead has been converted and can no longer be changed.",
    }
}
LEAD_NOT_A_FIT = {
    "error": {
        "code": "lead_not_a_fit",
        "message": "This Lead is already Not a fit. Reopen it to change its stage.",
    }
}
CONVERTED_AT = datetime(2026, 12, 21, 10, 0, 0, tzinfo=timezone.utc)


@pytest.fixture(autouse=True)
def _fixed_clock(clock):
    return clock


@pytest.fixture
def headers(make_user, auth_header):
    return auth_header(make_user())


@pytest.fixture
def web_app():
    from app.main import app

    return app


def _request_on_an_older_session(
    app, client, TestSession, lead_id, colleague_change, method, path, body, headers
):
    """Run steps 1-4 above; return (the stage the first session held, the response)."""
    previous_override = app.dependency_overrides.get(get_db)  # the client fixture's
    first = TestSession()
    try:
        held_stage = first.get(Lead, lead_id).stage

        with TestSession() as second:
            colleague_change(second.get(Lead, lead_id))
            second.commit()

        def _first_session():
            yield first

        app.dependency_overrides[get_db] = _first_session
        response = client.request(method, path, json=body, headers=headers)
    finally:
        first.rollback()
        first.close()
        if previous_override is None:
            app.dependency_overrides.pop(get_db, None)
        else:
            app.dependency_overrides[get_db] = previous_override

    assert app.dependency_overrides.get(get_db) is previous_override is not None
    return held_stage, response


def _saved(db, lead_id):
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    return db.get(Lead, lead_id)


def _colleague_converts(row):
    row.stage = "Converted"
    row.converted_at = CONVERTED_AT


def _colleague_marks_not_a_fit(row):
    row.stage = "Not a fit"
    row.not_a_fit_reason = "No need"


def test_edit_sees_a_conversion_committed_after_its_snapshot(
    client, db, headers, make_lead, TestSession, web_app
):
    lead_id = make_lead(stage="Qualified", last_name="Kept").id
    held, response = _request_on_an_older_session(
        web_app, client, TestSession, lead_id, _colleague_converts,
        "PATCH", f"/api/leads/{lead_id}",
        {"opened_stage": "Qualified", "last_name": "Changed"}, headers,
    )
    assert held == "Qualified"
    assert response.status_code == 409, response.text
    assert response.json() == LEAD_CONVERTED
    saved = _saved(db, lead_id)
    assert (saved.stage, saved.last_name) == ("Converted", "Kept")


def test_edit_sees_a_not_a_fit_committed_after_its_snapshot(
    client, db, headers, make_lead, TestSession, web_app
):
    lead_id = make_lead(stage="Contacted", last_name="Kept").id
    held, response = _request_on_an_older_session(
        web_app, client, TestSession, lead_id, _colleague_marks_not_a_fit,
        "PATCH", f"/api/leads/{lead_id}",
        {"opened_stage": "Contacted", "stage": "Qualified", "last_name": "Changed"}, headers,
    )
    assert held == "Contacted"
    assert response.status_code == 409, response.text
    assert response.json() == LEAD_NOT_A_FIT
    saved = _saved(db, lead_id)
    assert (saved.stage, saved.last_name) == ("Not a fit", "Kept")


def test_delete_sees_a_conversion_committed_after_its_snapshot(
    client, db, headers, make_lead, TestSession, web_app
):
    lead_id = make_lead(stage="Qualified").id
    held, response = _request_on_an_older_session(
        web_app, client, TestSession, lead_id, _colleague_converts,
        "DELETE", f"/api/leads/{lead_id}", None, headers,
    )
    assert held == "Qualified"
    assert response.status_code == 409, response.text
    assert response.json() == LEAD_CONVERTED
    saved = _saved(db, lead_id)
    assert saved is not None and saved.stage == "Converted"


# ---------------------------------------------------------------------------
# Phase 3 (T035): Mark as Not a fit (40) and Reopen (41)

LEAD_ALREADY_NOT_A_FIT = {
    "error": {"code": "lead_already_not_a_fit", "message": "This Lead is already Not a fit."}
}
LEAD_ALREADY_OPEN = {
    "error": {"code": "lead_already_open", "message": "This Lead is already open."}
}


def _colleague_reopens(row):
    row.stage = "Contacted"
    row.not_a_fit_reason = None
    row.not_a_fit_note = None


def test_not_a_fit_sees_a_conversion_committed_after_its_snapshot(
    client, db, headers, make_lead, TestSession, web_app
):
    lead_id = make_lead(stage="Qualified").id
    held, response = _request_on_an_older_session(
        web_app, client, TestSession, lead_id, _colleague_converts,
        "POST", f"/api/leads/{lead_id}/not-a-fit", {"not_a_fit_reason": "No budget"}, headers,
    )
    assert held == "Qualified"
    assert response.status_code == 409, response.text
    assert response.json() == LEAD_CONVERTED
    saved = _saved(db, lead_id)
    assert (saved.stage, saved.not_a_fit_reason) == ("Converted", None)


def test_not_a_fit_sees_a_not_a_fit_committed_after_its_snapshot(
    client, db, headers, make_lead, TestSession, web_app
):
    """The colleague's reason and note stay as they were (FR-019)."""
    lead_id = make_lead(stage="New").id
    held, response = _request_on_an_older_session(
        web_app, client, TestSession, lead_id, _colleague_marks_not_a_fit,
        "POST", f"/api/leads/{lead_id}/not-a-fit",
        {"not_a_fit_reason": "Other", "not_a_fit_note": "Mine"}, headers,
    )
    assert held == "New"
    assert response.status_code == 409, response.text
    assert response.json() == LEAD_ALREADY_NOT_A_FIT
    saved = _saved(db, lead_id)
    assert (saved.stage, saved.not_a_fit_reason, saved.not_a_fit_note) == (
        "Not a fit",
        "No need",
        None,
    )


def test_reopen_sees_a_reopen_committed_after_its_snapshot(
    client, db, headers, make_lead, TestSession, web_app
):
    """The colleague's stage is kept: an old page never moves the Lead again."""
    lead_id = make_lead(stage="Not a fit", not_a_fit_reason="No reply").id
    held, response = _request_on_an_older_session(
        web_app, client, TestSession, lead_id, _colleague_reopens,
        "POST", f"/api/leads/{lead_id}/reopen", {"stage": "Qualified"}, headers,
    )
    assert held == "Not a fit"
    assert response.status_code == 409, response.text
    assert response.json() == LEAD_ALREADY_OPEN
    assert _saved(db, lead_id).stage == "Contacted"


def test_reopen_sees_a_conversion_committed_after_its_snapshot(
    client, db, headers, make_lead, TestSession, web_app
):
    """A Not a fit Lead cannot be converted directly, but a page showing it as Not a fit can
    be older than a reopen AND a conversion by others; the reopen must see "Converted"."""
    lead_id = make_lead(stage="Not a fit", not_a_fit_reason="No reply").id
    held, response = _request_on_an_older_session(
        web_app, client, TestSession, lead_id, _colleague_converts,
        "POST", f"/api/leads/{lead_id}/reopen", {"stage": "New"}, headers,
    )
    assert held == "Not a fit"
    assert response.status_code == 409, response.text
    assert response.json() == LEAD_CONVERTED
    assert _saved(db, lead_id).stage == "Converted"


# ---------------------------------------------------------------------------
# Phase 4 (T051): Convert (44): older snapshot, two Converts at once, Convert with an Account
# or a Contact delete at once, and the 1213 / 1205 answer (research.md §5, correction J)

LEAD_ALREADY_CONVERTED = {
    "error": {"code": "lead_already_converted", "message": "This Lead has already been converted."}
}
CONVERT_TRY_AGAIN = {
    "error": {
        "code": "convert_try_again",
        "message": "Someone else changed these records at the same moment. Please try again.",
    }
}
INTERNAL_ERROR = {
    "error": {"code": "internal_error", "message": "Something went wrong, please try again."}
}
ACCOUNT_FROM_LIST = "Choose an Account from the list."
CONTACT_FROM_LIST = "Choose a Contact from the list."
OPPORTUNITY = {"name": "Kobe renewal", "expected_close_date": "2027-02-15"}
NEW_NEW = {"account_choice": "new", "contact_choice": "new", "opportunity": OPPORTUNITY}

# How long the "first" side keeps its transaction open so that the other side really has to
# wait on its lock (well below MySQL's lock wait timeout and PARALLEL_TIMEOUT_SECONDS).
HOLD_SECONDS = 1.0


def _counts(db):
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    return tuple(
        db.scalar(select(func.count()).select_from(model))
        for model in (Account, Contact, Opportunity)
    )


def _convert(client, headers, lead_id, body=None):
    return client.post(
        f"/api/leads/{lead_id}/convert", json=NEW_NEW if body is None else body, headers=headers
    )


def _assert_not_converted(db, lead_id):
    saved = _saved(db, lead_id)
    assert saved.stage != "Converted"
    assert (saved.converted_at, saved.converted_by_id, saved.converted_account_id,
            saved.converted_contact_id, saved.converted_opportunity_id) == (None,) * 5


def test_convert_sees_a_conversion_committed_after_its_snapshot(
    client, db, headers, make_lead, TestSession, web_app
):
    """Without the locked fresh read of get_locked, the old open row would be converted a
    second time (a second set of records)."""
    lead_id = make_lead(stage="Qualified").id
    held, response = _request_on_an_older_session(
        web_app, client, TestSession, lead_id, _colleague_converts,
        "POST", f"/api/leads/{lead_id}/convert", NEW_NEW, headers,
    )
    assert held == "Qualified"
    assert response.status_code == 409, response.text
    assert response.json() == LEAD_ALREADY_CONVERTED
    assert _counts(db) == (0, 0, 0)
    saved = _saved(db, lead_id)
    assert (saved.stage, saved.converted_account_id) == ("Converted", None)


def test_two_converts_at_once_make_one_set_of_records(
    client, db, headers, make_lead, at_once, monkeypatch
):
    """US2-12: both requests reach the Lead's locked read together; exactly one 200 and one
    409 lead_already_converted, and one Account, Contact and Opportunity."""
    lead_id = make_lead(stage="New").id
    barrier = threading.Barrier(2, timeout=PARALLEL_TIMEOUT_SECONDS)
    real_get_locked = lead_service.get_locked

    def get_locked_together(*args, **kwargs):
        barrier.wait()
        return real_get_locked(*args, **kwargs)

    monkeypatch.setattr(lead_service, "get_locked", get_locked_together)
    results = at_once([lambda: _convert(client, headers, lead_id)] * 2)

    assert [r for r in results if isinstance(r, BaseException)] == []
    by_status = sorted(results, key=lambda r: r.status_code)
    assert [r.status_code for r in by_status] == [200, 409]
    assert by_status[1].json() == LEAD_ALREADY_CONVERTED
    assert _counts(db) == (1, 1, 1)
    saved = _saved(db, lead_id)
    assert saved.stage == "Converted"
    assert saved.converted_account_id == db.scalars(select(Account.id)).one()


@pytest.fixture
def other_session(TestSession):
    """A second user's transaction that the test keeps open; always rolled back and closed,
    also when the test fails, so no lock is left behind."""
    session = TestSession()
    yield session
    session.rollback()
    session.close()


def _commit_later(session):
    def _run():
        time.sleep(HOLD_SECONDS)
        session.commit()
        return "committed"

    return _run


def test_account_delete_first_then_convert_is_refused(
    client, db, headers, make_lead, make_account, other_session, at_once
):
    """research.md §5: the delete holds the Account; Convert waits on its shared lock, then
    finds no row -> 422 account_id, nothing saved."""
    lead_id = make_lead().id
    account_id = make_account().id
    other_session.execute(delete(Account).where(Account.id == account_id))  # not committed

    body = {"account_choice": "existing", "account_id": account_id,
            "contact_choice": "new", "opportunity": OPPORTUNITY}
    results = at_once([lambda: _convert(client, headers, lead_id, body),
                       _commit_later(other_session)])

    response, committed = results
    assert committed == "committed"
    assert response.status_code == 422, response.text
    assert response.json()["error"]["fields"] == {"account_id": ACCOUNT_FROM_LIST}
    assert _counts(db) == (0, 0, 0)
    _assert_not_converted(db, lead_id)


@pytest.fixture
def pause_before_commit(monkeypatch):
    """Convert writes everything, then signals `ready` and keeps its transaction (and its
    locks) open for HOLD_SECONDS before the commit."""
    ready = threading.Event()
    real = lead_convert._mark_converted

    def mark_then_wait(*args):
        real(*args)
        ready.set()
        time.sleep(HOLD_SECONDS)

    monkeypatch.setattr(lead_convert, "_mark_converted", mark_then_wait)
    return ready


def _after(ready, call):
    def _run():
        assert ready.wait(PARALLEL_TIMEOUT_SECONDS), "Convert did not get to its writes"
        return call()

    return _run


@pytest.mark.parametrize("with_opportunity", [True, False])
def test_convert_first_then_account_delete(
    client, db, headers, make_lead, make_account, at_once, pause_before_commit,
    with_opportunity,
):
    """research.md §5: the delete waits; after Convert's commit it runs on the new state:
    with the new Opportunity it is refused (409 account_has_opportunities); without one the
    Account is deleted, the new Contact keeps no Account and the Lead shows null."""
    lead_id = make_lead().id
    account_id = make_account().id
    body = {"account_choice": "existing", "account_id": account_id, "contact_choice": "new",
            "opportunity": OPPORTUNITY if with_opportunity else None}

    converted, deleted = at_once([
        lambda: _convert(client, headers, lead_id, body),
        _after(pause_before_commit,
               lambda: client.delete(f"/api/accounts/{account_id}", headers=headers)),
    ])

    assert converted.status_code == 200, converted.text
    if with_opportunity:
        assert deleted.status_code == 409, deleted.text
        assert deleted.json()["error"]["code"] == "account_has_opportunities"
        assert _counts(db) == (1, 1, 1)
        assert _saved(db, lead_id).converted_account_id == account_id
    else:
        assert deleted.status_code == 204, deleted.text
        assert _counts(db) == (0, 1, 0)
        assert db.scalars(select(Contact)).one().account_id is None
        saved = _saved(db, lead_id)
        assert (saved.stage, saved.converted_account_id) == ("Converted", None)
        assert saved.converted_contact_id is not None


def test_contact_delete_first_then_convert_is_refused(
    client, db, headers, make_lead, make_account, make_contact, other_session, at_once
):
    lead_id = make_lead().id
    account = make_account()
    contact_id = make_contact(account=account).id
    other_session.execute(delete(Contact).where(Contact.id == contact_id))  # not committed

    body = {"account_choice": "existing", "account_id": account.id,
            "contact_choice": "existing", "contact_id": contact_id, "opportunity": OPPORTUNITY}
    response, committed = at_once([lambda: _convert(client, headers, lead_id, body),
                                   _commit_later(other_session)])

    assert committed == "committed"
    assert response.status_code == 422, response.text
    assert response.json()["error"]["fields"] == {"contact_id": CONTACT_FROM_LIST}
    assert _counts(db) == (1, 0, 0)  # only the existing Account
    _assert_not_converted(db, lead_id)


def test_convert_first_then_contact_delete(
    client, db, headers, make_lead, make_account, make_contact, at_once, pause_before_commit
):
    """The delete runs after Convert's commit; the Lead then shows null for the Contact."""
    lead_id = make_lead().id
    account = make_account()
    contact_id = make_contact(account=account).id
    body = {"account_choice": "existing", "account_id": account.id,
            "contact_choice": "existing", "contact_id": contact_id, "opportunity": None}

    converted, deleted = at_once([
        lambda: _convert(client, headers, lead_id, body),
        _after(pause_before_commit,
               lambda: client.delete(f"/api/contacts/{contact_id}", headers=headers)),
    ])

    assert converted.status_code == 200, converted.text
    assert deleted.status_code == 204, deleted.text
    assert _counts(db) == (1, 0, 0)
    saved = _saved(db, lead_id)
    assert (saved.stage, saved.converted_account_id, saved.converted_contact_id) == (
        "Converted", account.id, None
    )


# 1213 / 1205 (research.md §5 "Safety net", correction J)


@pytest.fixture
def quiet_client(client, web_app):
    """Server errors answered with the standard 500 instead of raised in the test."""
    with TestClient(web_app, raise_server_exceptions=False) as test_client:
        yield test_client


def _mysql_error(code):
    return OperationalError(
        "SELECT ...", {}, pymysql.err.OperationalError(code, "the database refused")
    )


def _raise_from_statement(monkeypatch, where, code):
    """Raise the MySQL error from the Lead's locked read, or from the Account insert after
    the Lead and its owner were read (a statement in the middle of Convert)."""
    if where == "lead read":
        def failing(*args, **kwargs):
            raise _mysql_error(code)

        monkeypatch.setattr(lead_service, "get_locked", failing)
    else:
        real = account_service.add_account

        def failing(*args, **kwargs):
            real(*args, **kwargs)
            raise _mysql_error(code)

        monkeypatch.setattr(account_service, "add_account", failing)


def _raise_from_commit(monkeypatch, code):
    real = lead_convert._mark_converted

    def mark_then_break_the_commit(db_, *args):
        real(db_, *args)

        def commit():
            raise _mysql_error(code)

        db_.commit = commit  # only this request's session

    monkeypatch.setattr(lead_convert, "_mark_converted", mark_then_break_the_commit)


@pytest.mark.parametrize("code", [1213, 1205])
@pytest.mark.parametrize("where", ["lead read", "account insert", "commit"])
def test_deadlock_or_lock_wait_timeout_asks_to_try_again(
    quiet_client, db, headers, make_lead, monkeypatch, code, where
):
    lead_id = make_lead().id
    if where == "commit":
        _raise_from_commit(monkeypatch, code)
    else:
        _raise_from_statement(monkeypatch, where, code)
    response = _convert(quiet_client, headers, lead_id)
    assert response.status_code == 409, response.text
    assert response.json() == CONVERT_TRY_AGAIN
    assert _counts(db) == (0, 0, 0)
    _assert_not_converted(db, lead_id)


@pytest.mark.parametrize("where", ["lead read", "account insert", "commit"])
def test_other_database_errors_stay_a_500(quiet_client, db, headers, make_lead, monkeypatch, where):
    lead_id = make_lead().id
    if where == "commit":
        _raise_from_commit(monkeypatch, 2013)  # lost connection: not ours
    else:
        _raise_from_statement(monkeypatch, where, 2013)
    response = _convert(quiet_client, headers, lead_id)
    assert response.status_code == 500
    assert response.json() == INTERNAL_ERROR
    assert _counts(db) == (0, 0, 0)
    _assert_not_converted(db, lead_id)


@pytest.mark.parametrize(("code", "ours"), [(1213, True), (1205, True), (1451, False), (2013, False)])
def test_lock_conflict_is_recognised_only_for_1213_and_1205(code, ours):
    assert lead_convert.is_lock_conflict(_mysql_error(code)) is ours
