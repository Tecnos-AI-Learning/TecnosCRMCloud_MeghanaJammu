"""Name search (spec FR-013, US4; research.md §6).

Phase 1 (T013): the name_contains helper. Phase 4 (T043) adds the API part.
"""

import pytest
from sqlalchemy import select

from app.models import Account
from app.services.search import name_contains


def _names_matching(db, text):
    condition = name_contains([Account.name], text)
    query = select(Account.name).order_by(Account.id)
    if condition is not None:
        query = query.where(condition)
    return list(db.scalars(query))


@pytest.mark.parametrize("text", [None, "", "   ", "\u3000"])
def test_empty_text_gives_no_condition(text):
    assert name_contains([Account.name], text) is None


@pytest.fixture
def accounts(make_account, make_user):
    owner = make_user()
    for name in [
        "100% Organic",
        "1000 Things",
        "a_b Trading",
        "axb Trading",
        "Path/One",
        "PathOne",
        "Kobe Steel Works",
        "kobe bakery",
    ]:
        make_account(owner=owner, name=name)


def test_percent_is_matched_literally(db, accounts):
    assert _names_matching(db, "100%") == ["100% Organic"]


def test_underscore_is_matched_literally(db, accounts):
    assert _names_matching(db, "a_b") == ["a_b Trading"]


def test_slash_is_matched_literally(db, accounts):
    assert _names_matching(db, "h/O") == ["Path/One"]
    assert _names_matching(db, "/") == ["Path/One"]


def test_case_is_ignored(db, accounts):
    assert _names_matching(db, "KOBE") == ["Kobe Steel Works", "kobe bakery"]
    assert _names_matching(db, "steel") == ["Kobe Steel Works"]


def test_text_is_trimmed(db, accounts):
    assert _names_matching(db, "  bakery  ") == ["kobe bakery"]


def test_no_match_gives_nothing(db, accounts):
    assert _names_matching(db, "Osaka") == []


def test_any_of_several_columns_matches(db, make_contact):
    from app.models import Contact

    make_contact(first_name="Aiko", last_name="Tanaka")
    make_contact(first_name="Ken", last_name="Tanabe")
    condition = name_contains([Contact.first_name, Contact.last_name], "ken")
    names = list(db.scalars(select(Contact.last_name).where(condition)))
    assert names == ["Tanabe"]
