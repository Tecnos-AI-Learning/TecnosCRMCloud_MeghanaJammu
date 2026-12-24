"""Lead field rules in app/schemas/fields.py (specs/004-leads data-model.md leads.*,
"Messages"; research.md §2; T011). Unit part, no database; phase 2 adds the API part (T020).

Every check accepts any JSON value: a wrong type (a number, true / false, a list, an object)
raises ValueError with the field's message, never another error, so it can never be a 500.
"""

import pytest

from app.schemas import fields

WRONG_TYPES = [5, 5.5, True, False, ["x"], {"a": 1}]

COMPANY_REQUIRED = "Company is required."
COMPANY_TOO_LONG = "Company must be at most 255 characters."
SOURCE_MESSAGE = "Choose a source from the list."
OPEN_STAGE_MESSAGE = "Choose an open stage."
ANY_STAGE_MESSAGE = "Choose a stage from the list."
NOTE_TOO_LONG = "Note must be at most 1,000 characters."

SOURCES = ["Website", "Referral", "Exhibition", "Phone call", "Email", "Other"]
REASONS = ["No need", "No budget", "No reply", "Wrong contact", "Duplicate", "Other"]


def _message(check, value):
    with pytest.raises(ValueError) as info:
        check(value)
    return str(info.value)


# ---------------------------------------------------------------------------
# company (data-model.md leads.company)


def test_company_is_trimmed():
    assert fields.company("  Kobe Steel Works ") == "Kobe Steel Works"


def test_company_is_kept_as_typed():
    # Like an Account name: no NFKC, case kept.
    assert fields.company("ｋｏｂｅ Steel") == "ｋｏｂｅ Steel"


@pytest.mark.parametrize("value", [None, "", "   ", "\u3000"])
def test_company_is_required(value):
    assert _message(fields.company, value) == COMPANY_REQUIRED


def test_company_255_is_accepted_and_256_refused():
    assert fields.company("a" * 255) == "a" * 255
    assert fields.company("神" * 255) == "神" * 255  # a Japanese character counts as 1
    assert _message(fields.company, "a" * 256) == COMPANY_TOO_LONG


def test_company_length_is_counted_after_trimming():
    assert fields.company("  " + "a" * 255 + "  ") == "a" * 255


@pytest.mark.parametrize("value", WRONG_TYPES)
def test_company_of_a_wrong_type_is_required(value):
    assert _message(fields.company, value) == COMPANY_REQUIRED


# ---------------------------------------------------------------------------
# lead_source (data-model.md leads.source)


@pytest.mark.parametrize("value", SOURCES)
def test_every_source_is_accepted(value):
    assert fields.lead_source(value) == value


def test_source_is_trimmed():
    assert fields.lead_source("  Phone call ") == "Phone call"


@pytest.mark.parametrize("value", [None, "", "   "])
def test_empty_source_is_none(value):
    assert fields.lead_source(value) is None


@pytest.mark.parametrize("value", ["website", "Fax", "Phone  call", "Exhibition!"])
def test_other_text_is_refused(value):
    assert _message(fields.lead_source, value) == SOURCE_MESSAGE


@pytest.mark.parametrize("value", WRONG_TYPES)
def test_source_of_a_wrong_type_is_refused(value):
    assert _message(fields.lead_source, value) == SOURCE_MESSAGE


# ---------------------------------------------------------------------------
# Stage checks (data-model.md leads.stage)


@pytest.mark.parametrize("value", ["New", "Contacted", "Qualified"])
def test_open_stages_are_accepted(value):
    assert fields.lead_open_stage(value) == value


@pytest.mark.parametrize(
    "value",
    ["Converted", "Not a fit", "new", " New", "Discovery", "Won", "", None, *WRONG_TYPES],
)
def test_other_values_are_not_an_open_stage(value):
    assert _message(fields.lead_open_stage, value) == OPEN_STAGE_MESSAGE


@pytest.mark.parametrize("value", ["New", "Contacted", "Qualified", "Converted", "Not a fit"])
def test_every_lead_stage_is_accepted_as_any_stage(value):
    assert fields.lead_any_stage(value) == value


@pytest.mark.parametrize(
    "value", ["Won", "Lost", "Discovery", "not a fit", "", None, *WRONG_TYPES]
)
def test_other_values_are_not_a_lead_stage(value):
    assert _message(fields.lead_any_stage, value) == ANY_STAGE_MESSAGE


def test_the_opportunity_stage_checks_are_unchanged():
    # The Lead lists are imported under other names: Opportunity stages still work as before.
    assert fields.open_stage("Discovery") == "Discovery"
    assert fields.any_stage("Won") == "Won"
    assert _message(fields.open_stage, "Contacted") == OPEN_STAGE_MESSAGE
    assert _message(fields.any_stage, "Not a fit") == ANY_STAGE_MESSAGE


# ---------------------------------------------------------------------------
# Not a fit reason and note (data-model.md leads.not_a_fit_reason, leads.not_a_fit_note)


@pytest.mark.parametrize("value", REASONS)
def test_every_reason_is_a_reason(value):
    assert fields.is_not_a_fit_reason(value) is True


@pytest.mark.parametrize(
    "value", ["Price", "no need", " No need", "", None, "Not a good fit", *WRONG_TYPES]
)
def test_other_values_are_not_a_reason(value):
    assert fields.is_not_a_fit_reason(value) is False


def test_note_1000_is_accepted_and_1001_refused():
    assert fields.lost_note("n" * 1000) == "n" * 1000
    assert _message(fields.lost_note, "n" * 1001) == NOTE_TOO_LONG


@pytest.mark.parametrize("value", [None, "", "   "])
def test_empty_note_is_none(value):
    assert fields.lost_note(value) is None
