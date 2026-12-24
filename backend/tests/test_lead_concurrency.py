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
reopened one); phase 4 (T051) adds Convert.
"""

from datetime import datetime, timezone

import pytest

from app.database import get_db
from app.models import Lead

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
