"""The amount rule of the server with the cases that the frontend reads too (011 FR-013, US3-1, US3-3;
specs/011-opportunity-filters/research.md §2).

The filters of the Opportunities pages read an amount in the browser (readAmount in
frontend/src/opportunityFilters.js), with the same rule as fields.amount. Both sides test the one
list frontend/tests/amount-cases.json: [text, result], where the result is a number, null (no limit)
or the message. When somebody changes one side, one of the two tests fails.
"""

import json
from pathlib import Path

import pytest

from app.schemas import fields

CASES_FILE = Path(__file__).parents[2] / "frontend" / "tests" / "amount-cases.json"
CASES = json.loads(CASES_FILE.read_text(encoding="utf-8"))


def _name(value):
    return ascii(value) if len(str(value)) <= 30 else f"{len(str(value))} characters"


def test_the_list_has_every_kind_of_result():
    results = [result for _, result in CASES]
    assert None in results
    assert any(type(result) is int for result in results)
    messages = {result for result in results if isinstance(result, str)}
    assert messages == {fields.AMOUNT_FORMAT_MESSAGE, fields.AMOUNT_MAX_MESSAGE}


@pytest.mark.parametrize(("text", "expected"), CASES, ids=[_name(text) for text, _ in CASES])
def test_amount(text, expected):
    if isinstance(expected, str):
        with pytest.raises(ValueError) as exc:
            fields.amount(text)
        assert str(exc.value) == expected
    else:
        result = fields.amount(text)
        assert result == expected
        assert type(result) is type(expected)
