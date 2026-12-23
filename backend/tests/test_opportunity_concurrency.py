"""Opportunity changes at the same time (003 US3-13, SC-010; research.md §9).

Edit part (phase 2, T021). MySQL's REPEATABLE READ gives each transaction a snapshot taken at
its first read, and the login check (get_current_user) reads before the service does. An edit
must still see a close that another user committed after that snapshot, so the service reads
the row with SELECT ... FOR UPDATE and populate_existing (get_locked). This test makes the
request use a session whose snapshot AND identity map already hold the old, open row: without
the locked fresh read the edit would be saved (200) on a Won Opportunity.

Phase 3 adds the Won, Lost, reopen and move parts.
"""

from datetime import date

import pytest

from app.database import get_db
from app.models import Opportunity

ALREADY_CLOSED = {
    "error": {
        "code": "already_closed",
        "message": "This Opportunity is already closed. Reopen it to change its stage.",
    }
}


@pytest.fixture
def headers(make_user, auth_header):
    return auth_header(make_user())


@pytest.fixture
def web_app():
    from app.main import app

    return app


def test_edit_sees_a_close_committed_after_its_snapshot(
    client, db, headers, make_opportunity, TestSession, web_app
):
    app = web_app
    opportunity = make_opportunity(stage="Proposal", name="Kept", amount=100)
    previous_override = app.dependency_overrides.get(get_db)  # the client fixture's
    first = TestSession()
    try:
        # 1. The first session reads the row: its snapshot and identity map hold "Proposal".
        held = first.get(Opportunity, opportunity.id)
        assert held.stage == "Proposal"

        # 2. Another user closes it as Won and commits.
        with TestSession() as second:
            row = second.get(Opportunity, opportunity.id)
            row.stage = "Won"
            row.closed_date = date(2026, 12, 21)
            second.commit()

        # 3. The edit request uses the FIRST session (opened while the row was open).
        def _first_session():
            yield first

        app.dependency_overrides[get_db] = _first_session
        response = client.patch(
            f"/api/opportunities/{opportunity.id}",
            json={"opened_stage": "Proposal", "name": "Changed"},
            headers=headers,
        )
        assert response.status_code == 409, response.text
        assert response.json() == ALREADY_CLOSED
    finally:
        # The first session may still hold the row lock: end its transaction, close it, and
        # put back the override that was there before (not just remove it: without one, a
        # later request would use the real database from DATABASE_URL).
        first.rollback()
        first.close()
        if previous_override is None:
            app.dependency_overrides.pop(get_db, None)
        else:
            app.dependency_overrides[get_db] = previous_override

    assert app.dependency_overrides.get(get_db) is previous_override is not None
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    saved = db.get(Opportunity, opportunity.id)
    assert (saved.stage, saved.name) == ("Won", "Kept")
