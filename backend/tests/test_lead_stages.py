"""Lead stages and the FR-019 edit rules (specs/004-leads US1-7, US1-8, US3-4, US3-5, US4-2,
FR-005, FR-019, FR-024; research.md §3; contracts/api.md "38 edit", "Errors").

Phase 2 (T021): the edit part (every edit row of the research.md §3 table, in the order of the
2026-12-24 note), the reason and note rules of a Not a fit Lead on the values after the edit,
and the delete rule "converted or not". Phase 3 (T034) adds Mark as Not a fit and Reopen.
Every time comes from the `clock` fixture.
"""

import pytest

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
LEAD_REOPENED = {
    "error": {
        "code": "lead_reopened_by_someone_else",
        "message": "This Lead was reopened by someone else. Open it again to edit it.",
    }
}
OPEN_STAGE_MESSAGE = "Choose an open stage."
REASON_MESSAGE = "Choose a reason."
NOTE_MESSAGE = "Write a note to explain the reason."


@pytest.fixture(autouse=True)
def _fixed_clock(clock):
    return clock


@pytest.fixture
def headers(make_user, auth_header):
    return auth_header(make_user())


def _patch(client, headers, lead_id, body):
    return client.patch(f"/api/leads/{lead_id}", json=body, headers=headers)


def _saved(db, lead_id):
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    return db.get(Lead, lead_id)


def _fields_of(response):
    assert response.status_code == 422, response.text
    return response.json()["error"]["fields"]


@pytest.fixture
def not_a_fit(make_lead):
    def _make(**fields):
        fields.setdefault("not_a_fit_reason", "No budget")
        return make_lead(stage="Not a fit", **fields)

    return _make


# ---------------------------------------------------------------------------
# Open Leads: stages between New, Contacted and Qualified (US1-7, US1-8, FR-005)


@pytest.mark.parametrize(("start", "target"), [("Qualified", "Contacted"), ("Qualified", "New"),
                                               ("New", "Qualified"), ("Contacted", "Contacted")])
def test_open_stage_changes_also_backwards(client, db, headers, make_lead, start, target):
    lead = make_lead(stage=start)
    response = _patch(client, headers, lead.id, {"opened_stage": start, "stage": target})
    assert response.status_code == 200, response.text
    assert (response.json()["stage"], response.json()["is_open"]) == (target, True)
    assert _saved(db, lead.id).stage == target


@pytest.mark.parametrize("stage", ["Converted", "Not a fit", "Won", "new", "", None])
def test_only_open_stages_can_be_set_by_editing(client, db, headers, make_lead, stage):
    lead = make_lead(stage="Qualified")
    response = _patch(client, headers, lead.id, {"opened_stage": "Qualified", "stage": stage})
    assert _fields_of(response) == {"stage": OPEN_STAGE_MESSAGE}
    assert _saved(db, lead.id).stage == "Qualified"


def test_between_open_stages_the_later_save_wins(client, db, headers, make_lead):
    """Opened in New, someone else moved it to Contacted: an edit form opened while it was
    open is accepted while it is still open (spec Edge Cases)."""
    lead = make_lead(stage="Contacted")
    response = _patch(client, headers, lead.id, {"opened_stage": "New", "stage": "Qualified"})
    assert response.status_code == 200, response.text
    assert _saved(db, lead.id).stage == "Qualified"


def test_stage_not_sent_keeps_someone_elses_stage(client, db, headers, make_lead):
    lead = make_lead(stage="Contacted")
    response = _patch(client, headers, lead.id, {"opened_stage": "New", "job_title": "Buyer"})
    assert response.status_code == 200, response.text
    saved = _saved(db, lead.id)
    assert (saved.stage, saved.job_title) == ("Contacted", "Buyer")


def test_reason_and_note_are_ignored_for_an_open_lead(client, db, headers, make_lead):
    lead = make_lead(stage="New")
    response = _patch(
        client,
        headers,
        lead.id,
        {"opened_stage": "New", "not_a_fit_reason": "Nonsense", "not_a_fit_note": "x"},
    )
    assert response.status_code == 200, response.text
    saved = _saved(db, lead.id)
    assert (saved.not_a_fit_reason, saved.not_a_fit_note) == (None, None)


# ---------------------------------------------------------------------------
# opened_stage (API only)


@pytest.mark.parametrize("opened", ["Won", "new", "", None, "Lost"])
def test_unknown_opened_stage_is_422(client, headers, make_lead, opened):
    lead = make_lead(stage="New")
    response = _patch(client, headers, lead.id, {"opened_stage": opened, "job_title": "x"})
    assert _fields_of(response) == {"opened_stage": "Choose a stage from the list."}


def test_missing_opened_stage_is_required(client, headers, make_lead):
    lead = make_lead(stage="New")
    response = _patch(client, headers, lead.id, {"job_title": "x"})
    assert _fields_of(response) == {"opened_stage": "This field is required."}


# ---------------------------------------------------------------------------
# Every edit row of research.md §3, in the order of the 2026-12-24 note


@pytest.mark.parametrize(
    "opened", ["New", "Contacted", "Qualified", "Converted", "Not a fit"]
)
@pytest.mark.parametrize("with_stage", [False, True], ids=["no-stage", "stage-sent"])
def test_1_converted_now_is_always_lead_converted(
    client, db, headers, make_lead, opened, with_stage
):
    lead = make_lead(stage="Converted", last_name="Kept")
    body = {"opened_stage": opened, "last_name": "Changed"}
    if with_stage:
        body["stage"] = "New"
    response = _patch(client, headers, lead.id, body)
    assert response.status_code == 409
    assert response.json() == LEAD_CONVERTED
    assert _saved(db, lead.id).last_name == "Kept"


def test_1_converted_comes_before_the_422_rules_of_the_service(
    client, db, headers, make_lead, make_user
):
    """State (409) before email-or-phone and the owner (422), contracts "Order of checks"."""
    lead = make_lead(stage="Converted")
    inactive = make_user(is_active=False)
    response = _patch(
        client,
        headers,
        lead.id,
        {"opened_stage": "Converted", "email": None, "phone": None, "owner_id": inactive.id},
    )
    assert response.json() == LEAD_CONVERTED


@pytest.mark.parametrize("opened", ["New", "Contacted", "Qualified", "Converted"])
def test_2_not_a_fit_now_opened_as_anything_else(client, db, headers, not_a_fit, opened):
    """US3-6, FR-019: an edit form opened while the Lead was open (or "Converted", API only)
    is refused when the Lead is Not a fit at the save, whether or not the stage changed."""
    lead = not_a_fit(last_name="Kept")
    response = _patch(client, headers, lead.id, {"opened_stage": opened, "last_name": "Changed"})
    assert response.status_code == 409
    assert response.json() == LEAD_NOT_A_FIT
    assert _saved(db, lead.id).last_name == "Kept"


@pytest.mark.parametrize("stage", ["New", "Qualified"])
def test_2_not_a_fit_with_stage_sent(client, db, headers, not_a_fit, stage):
    """US3-5: a stage change by editing a Not a fit Lead is refused, nothing changes."""
    lead = not_a_fit(last_name="Kept")
    response = _patch(
        client,
        headers,
        lead.id,
        {"opened_stage": "Not a fit", "stage": stage, "last_name": "Changed"},
    )
    assert response.status_code == 409
    assert response.json() == LEAD_NOT_A_FIT
    saved = _saved(db, lead.id)
    assert (saved.stage, saved.last_name) == ("Not a fit", "Kept")


def test_2_a_wrong_stage_on_a_not_a_fit_lead_is_422_first(client, headers, not_a_fit):
    """A stage that is not an open stage is a simple field rule (422) before the state."""
    lead = not_a_fit()
    response = _patch(client, headers, lead.id, {"opened_stage": "Not a fit", "stage": "Won"})
    assert _fields_of(response) == {"stage": OPEN_STAGE_MESSAGE}


@pytest.mark.parametrize("opened", ["Not a fit", "Converted"])
@pytest.mark.parametrize("now", ["New", "Contacted", "Qualified"])
def test_3_open_now_opened_as_closed(client, db, headers, make_lead, opened, now):
    """US3-6, FR-019: an edit form opened while the Lead was Not a fit (or "Converted", API
    only) is refused when the Lead is open at the save."""
    lead = make_lead(stage=now, last_name="Kept")
    response = _patch(client, headers, lead.id, {"opened_stage": opened, "last_name": "Changed"})
    assert response.status_code == 409
    assert response.json() == LEAD_REOPENED
    saved = _saved(db, lead.id)
    assert (saved.stage, saved.last_name) == (now, "Kept")


# ---------------------------------------------------------------------------
# Edit of a Not a fit Lead (US3-4): fields, owner, reason and note on the values after the edit


def test_not_a_fit_lead_fields_and_owner_can_be_edited(
    client, db, headers, not_a_fit, make_user
):
    lead = not_a_fit(not_a_fit_reason="No reply", not_a_fit_note="Old note")
    new_owner = make_user(full_name="Ken Mori")
    response = _patch(
        client,
        headers,
        lead.id,
        {"opened_stage": "Not a fit", "company": "Osaka Foods", "owner_id": new_owner.id},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert (body["stage"], body["company"]) == ("Not a fit", "Osaka Foods")
    assert body["owner"] == {"id": new_owner.id, "full_name": "Ken Mori"}
    # Reason and note not sent: kept.
    assert (body["not_a_fit_reason"], body["not_a_fit_note"]) == ("No reply", "Old note")


def test_not_a_fit_reason_and_note_can_be_changed(client, db, headers, not_a_fit):
    lead = not_a_fit(not_a_fit_reason="No reply", not_a_fit_note="Old note")
    response = _patch(
        client,
        headers,
        lead.id,
        {"opened_stage": "Not a fit", "not_a_fit_reason": "Other", "not_a_fit_note": " Moved "},
    )
    assert response.status_code == 200, response.text
    saved = _saved(db, lead.id)
    assert (saved.not_a_fit_reason, saved.not_a_fit_note) == ("Other", "Moved")


def test_note_may_be_cleared_for_a_reason_other_than_other(client, db, headers, not_a_fit):
    lead = not_a_fit(not_a_fit_reason="Duplicate", not_a_fit_note="Old note")
    response = _patch(client, headers, lead.id, {"opened_stage": "Not a fit", "not_a_fit_note": ""})
    assert response.status_code == 200, response.text
    assert _saved(db, lead.id).not_a_fit_note is None


@pytest.mark.parametrize("reason", [None, "", "Price", "no need"])
def test_a_missing_or_unknown_reason_is_refused(client, db, headers, not_a_fit, reason):
    lead = not_a_fit(not_a_fit_reason="No reply")
    response = _patch(
        client, headers, lead.id, {"opened_stage": "Not a fit", "not_a_fit_reason": reason}
    )
    assert _fields_of(response) == {"not_a_fit_reason": REASON_MESSAGE}
    assert _saved(db, lead.id).not_a_fit_reason == "No reply"


def test_other_without_a_note_is_refused_when_the_reason_changes(client, db, headers, not_a_fit):
    lead = not_a_fit(not_a_fit_reason="No reply", not_a_fit_note=None)
    response = _patch(
        client, headers, lead.id, {"opened_stage": "Not a fit", "not_a_fit_reason": "Other"}
    )
    assert _fields_of(response) == {"not_a_fit_note": NOTE_MESSAGE}


@pytest.mark.parametrize("note", ["", "   ", None])
def test_clearing_the_note_of_other_is_refused(client, db, headers, not_a_fit, note):
    """Values AFTER the edit: the saved reason "Other" and the note sent empty."""
    lead = not_a_fit(not_a_fit_reason="Other", not_a_fit_note="Moved away.")
    response = _patch(
        client, headers, lead.id, {"opened_stage": "Not a fit", "not_a_fit_note": note}
    )
    assert _fields_of(response) == {"not_a_fit_note": NOTE_MESSAGE}
    assert _saved(db, lead.id).not_a_fit_note == "Moved away."


def test_reason_errors_are_reported_with_the_other_service_errors(client, headers, not_a_fit):
    lead = not_a_fit(email="a@example.com", phone=None)
    response = _patch(
        client,
        headers,
        lead.id,
        {"opened_stage": "Not a fit", "not_a_fit_reason": "Price", "email": None},
    )
    assert _fields_of(response) == {
        "email": "Enter an email or a phone number.",
        "phone": "Enter an email or a phone number.",
        "not_a_fit_reason": REASON_MESSAGE,
    }


def test_note_too_long_is_refused(client, headers, not_a_fit):
    lead = not_a_fit()
    response = _patch(
        client, headers, lead.id, {"opened_stage": "Not a fit", "not_a_fit_note": "n" * 1001}
    )
    assert _fields_of(response) == {"not_a_fit_note": "Note must be at most 1,000 characters."}


def test_not_a_fit_edit_last_save_wins(client, db, headers, not_a_fit):
    """Opened as Not a fit and still Not a fit at the save: accepted (spec Edge Cases)."""
    lead = not_a_fit(job_title="Old")
    first = _patch(client, headers, lead.id, {"opened_stage": "Not a fit", "job_title": "A"})
    second = _patch(client, headers, lead.id, {"opened_stage": "Not a fit", "job_title": "B"})
    assert first.status_code == second.status_code == 200
    assert _saved(db, lead.id).job_title == "B"


# ---------------------------------------------------------------------------
# Delete checks only "converted or not" (US4-2, spec Edge Cases)


def test_delete_of_a_converted_lead_is_refused(client, db, headers, make_lead):
    lead = make_lead(stage="Converted")
    response = client.delete(f"/api/leads/{lead.id}", headers=headers)
    assert response.status_code == 409
    assert response.json() == LEAD_CONVERTED
    assert _saved(db, lead.id) is not None


@pytest.mark.parametrize(
    "fields",
    [
        {"stage": "Not a fit", "not_a_fit_reason": "No need"},  # shown open, marked meanwhile
        {"stage": "Contacted"},  # shown Not a fit, reopened meanwhile
    ],
)
def test_delete_does_not_care_about_open_or_not_a_fit(client, db, headers, make_lead, fields):
    lead_id = make_lead(**fields).id
    assert client.delete(f"/api/leads/{lead_id}", headers=headers).status_code == 204
    assert _saved(db, lead_id) is None
