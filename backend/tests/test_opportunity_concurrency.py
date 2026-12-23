"""Opportunity changes at the same time (003 US3-13, SC-010; research.md §9).

Edit part (phase 2, T021). MySQL's REPEATABLE READ gives each transaction a snapshot taken at
its first read, and the login check (get_current_user) reads before the service does. An edit
must still see a close that another user committed after that snapshot, so the service reads
the row with SELECT ... FOR UPDATE and populate_existing (get_locked). This test makes the
request use a session whose snapshot AND identity map already hold the old, open row: without
the locked fresh read the edit would be saved (200) on a Won Opportunity.

Phase 3 (T043, added 2026-12-23) adds the Won, Lost and reopen parts, with the same setup and
the same cleanup; phase 4 (T057) adds the move part at the end of this file, through the same
helper _request_on_an_older_session.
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


# ===========================================================================
# Won, Lost and reopen (phase 3, T043; research.md §9)
#
# The same older-snapshot setup and cleanup as the edit test above, in one helper:
# 1. the first session reads the row (its snapshot and identity map hold the old state);
# 2. another user changes the row in a second session and commits;
# 3. the request runs on the FIRST session (get_db override);
# 4. finally, also when the test fails: the first session is rolled back and closed (it may
#    hold the row lock), and the get_db override that was there before (the client
#    fixture's) is put back, not just removed.

ALREADY_WON = {"error": {"code": "already_won", "message": "This Opportunity is already Won."}}
ALREADY_LOST = {"error": {"code": "already_lost", "message": "This Opportunity is already Lost."}}
ALREADY_OPEN = {"error": {"code": "already_open", "message": "This Opportunity is already open."}}
COLLEAGUES_CLOSED_DATE = date(2026, 12, 1)


def _request_on_an_older_session(
    app, client, TestSession, opportunity, colleague_change, path, body, headers
):
    """Run steps 1-4 above; return (the stage the first session held, the response)."""
    previous_override = app.dependency_overrides.get(get_db)  # the client fixture's
    first = TestSession()
    try:
        held_stage = first.get(Opportunity, opportunity.id).stage

        with TestSession() as second:
            colleague_change(second.get(Opportunity, opportunity.id))
            second.commit()

        def _first_session():
            yield first

        app.dependency_overrides[get_db] = _first_session
        response = client.post(path, json=body, headers=headers)
    finally:
        first.rollback()
        first.close()
        if previous_override is None:
            app.dependency_overrides.pop(get_db, None)
        else:
            app.dependency_overrides[get_db] = previous_override

    assert app.dependency_overrides.get(get_db) is previous_override is not None
    return held_stage, response


def _saved(db, opportunity):
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    return db.get(Opportunity, opportunity.id)


def test_won_sees_a_won_committed_after_its_snapshot(
    client, db, headers, make_opportunity, TestSession, web_app
):
    opportunity = make_opportunity(stage="Proposal", amount=100)

    def colleague_marks_won(row):
        row.stage = "Won"
        row.closed_date = COLLEAGUES_CLOSED_DATE

    held, response = _request_on_an_older_session(
        web_app, client, TestSession, opportunity, colleague_marks_won,
        f"/api/opportunities/{opportunity.id}/won", None, headers,
    )
    assert held == "Proposal"
    assert response.status_code == 409, response.text
    assert response.json() == ALREADY_WON
    saved = _saved(db, opportunity)
    assert (saved.stage, saved.closed_date) == ("Won", COLLEAGUES_CLOSED_DATE)  # unchanged


def test_lost_sees_a_lost_committed_after_its_snapshot(
    client, db, headers, make_opportunity, TestSession, web_app
):
    opportunity = make_opportunity(stage="Negotiation")

    def colleague_marks_lost(row):
        row.stage = "Lost"
        row.closed_date = COLLEAGUES_CLOSED_DATE
        row.lost_reason = "Price"
        row.lost_note = "The colleague's note."

    held, response = _request_on_an_older_session(
        web_app, client, TestSession, opportunity, colleague_marks_lost,
        f"/api/opportunities/{opportunity.id}/lost",
        {"lost_reason": "Competitor", "lost_note": "My note."}, headers,
    )
    assert held == "Negotiation"
    assert response.status_code == 409, response.text
    assert response.json() == ALREADY_LOST
    saved = _saved(db, opportunity)
    assert (saved.stage, saved.closed_date, saved.lost_reason, saved.lost_note) == (
        "Lost",
        COLLEAGUES_CLOSED_DATE,
        "Price",
        "The colleague's note.",
    )


def test_reopen_sees_a_reopen_committed_after_its_snapshot(
    client, db, headers, make_opportunity, TestSession, web_app
):
    opportunity = make_opportunity(stage="Won", amount=100, closed_date=COLLEAGUES_CLOSED_DATE)

    def colleague_reopens(row):
        row.stage = "Discovery"
        row.closed_date = None

    held, response = _request_on_an_older_session(
        web_app, client, TestSession, opportunity, colleague_reopens,
        f"/api/opportunities/{opportunity.id}/reopen", {"stage": "Proposal"}, headers,
    )
    assert held == "Won"
    assert response.status_code == 409, response.text
    assert response.json() == ALREADY_OPEN
    saved = _saved(db, opportunity)
    assert (saved.stage, saved.closed_date) == ("Discovery", None)  # stage unchanged


# ===========================================================================
# Move (phase 4, T057; US2-13, SC-010; research.md §9): the same setup and cleanup, through
# _request_on_an_older_session. A board that still shows the card as open moves it after
# another user marked it Won: the move must see the Won and answer already_closed.


def test_move_sees_a_close_committed_after_its_snapshot(
    client, db, headers, make_opportunity, TestSession, web_app
):
    opportunity = make_opportunity(stage="Proposal", amount=100)

    def colleague_marks_won(row):
        row.stage = "Won"
        row.closed_date = COLLEAGUES_CLOSED_DATE

    held, response = _request_on_an_older_session(
        web_app, client, TestSession, opportunity, colleague_marks_won,
        f"/api/opportunities/{opportunity.id}/move", {"stage": "Discovery"}, headers,
    )
    assert held == "Proposal"
    assert response.status_code == 409, response.text
    assert response.json() == ALREADY_CLOSED
    saved = _saved(db, opportunity)
    assert (saved.stage, saved.closed_date) == ("Won", COLLEAGUES_CLOSED_DATE)  # still Won
