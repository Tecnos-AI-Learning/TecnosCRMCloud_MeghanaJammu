"""The duplicate comparison of services/duplicates.py and permissions.hidden_account_named
(specs/004-leads research.md §7, §9; spec FR-012, FR-013, FR-026..FR-028, Edge Cases).

Phase 4 (T053): the Account and the Contact comparison used by the Convert page, called
directly (the endpoints are tested in test_lead_convert.py and test_lead_permissions.py).
Phase 5 adds the Lead comparison and the warning on the create forms (T060).
"""

from types import SimpleNamespace

import pytest

from app import permissions
from app.services import duplicates


@pytest.fixture
def me(make_user):
    return make_user(full_name="Aiko Sato")


# ---------------------------------------------------------------------------
# Accounts


@pytest.mark.parametrize(
    ("saved", "asked", "match"),
    [
        ("Kobe Steel Works", "Kobe Steel Works", True),
        ("Kobe Steel Works", "ｋｏｂｅ steel  WORKS", True),  # full-width, case, spaces
        ("  Kobe Steel Works ", "Kobe Steel Works", True),  # spaces around
        ("Kobe Steel", "Kobe Steel Works", False),  # part of the name is not the same
        ("ハマ商事", "パマ商事", False),  # ハ / パ stay different
        ("Café Kobe", "Cafe Kobe", False),  # é / e stay different
    ],
)
def test_account_matches_use_the_one_comparison(db, me, make_account, saved, asked, match):
    account = make_account(name=saved)
    found = duplicates.account_matches(db, me, asked)
    assert [m.id for m in found] == ([account.id] if match else [])


@pytest.mark.parametrize("name", [None, "", "   "])
def test_empty_name_never_matches(db, me, make_account, name):
    make_account(name="   ")
    assert duplicates.account_matches(db, me, name) == []


def test_account_match_details(db, me, make_account, make_user):
    owner = make_user(full_name="Ken Mori")
    account = make_account(owner=owner, name="Kobe Steel Works", city="Kobe")
    [match] = duplicates.account_matches(db, me, "kobe steel works")
    assert match.model_dump() == {
        "id": account.id, "name": "Kobe Steel Works", "city": "Kobe",
        "owner": {"id": owner.id, "full_name": "Ken Mori"},
    }


def test_hidden_accounts_are_left_out(db, me, make_account, hide):
    shown = make_account(name="Kobe")
    hidden = make_account(name="KOBE")
    hide("account", ids=[hidden.id])
    assert [m.id for m in duplicates.account_matches(db, me, "kobe")] == [shown.id]


def test_account_matches_read_only_through_visible_records(db, me, make_account, spy):
    make_account(name="Kobe")
    spy.clear()
    duplicates.account_matches(db, me, "Kobe")
    assert spy and all(call == ("visible_records", None, "account") for call in spy)


# hidden_account_named (the one written exception, FR-028)


def test_hidden_account_named_answers_yes_or_no(db, me, make_account, hide):
    make_account(name="Kobe Steel Works")  # visible
    hidden = make_account(name="ＫＯＢＥ steel works")
    make_account(name="Akashi")
    hide("account", ids=[hidden.id])
    assert permissions.hidden_account_named(db, me, "Kobe Steel Works") is True
    assert permissions.hidden_account_named(db, me, "Akashi") is False  # visible only
    assert permissions.hidden_account_named(db, me, "Osaka") is False  # no such name
    assert permissions.hidden_account_named(db, me, "") is False
    assert permissions.hidden_account_named(db, me, None) is False
    hide("account", ids=[])  # nothing hidden any more
    assert permissions.hidden_account_named(db, me, "Kobe Steel Works") is False


def test_hidden_account_named_for_an_inactive_user(db, make_user, make_account):
    """visible_records shows nothing to an inactive user, so every same-name Account is
    hidden for them."""
    make_account(name="Kobe")
    assert permissions.hidden_account_named(db, make_user(is_active=False), "Kobe") is True


# ---------------------------------------------------------------------------
# Contacts


def _row(first_name=None, last_name="Tanaka", email=None, account_id=None):
    return SimpleNamespace(
        first_name=first_name, last_name=last_name, email=email, account_id=account_id
    )


@pytest.mark.parametrize(
    ("row", "person", "match"),
    [
        # The same email, in any Account or none.
        (_row(email="Aiko@Example.com", account_id=5), dict(email="aiko@example.com"), True),
        (_row(email="aiko@example.com"), dict(email="aiko@example.com", account_id=7), True),
        # The same full name in the same Account.
        (_row("Aiko", "Tanaka", account_id=7), dict(first_name="aiko", account_id=7), True),
        (_row("Aiko", "Tanaka", account_id=5), dict(first_name="Aiko", account_id=7), False),
        # Without an Account: email only.
        (_row("Aiko", "Tanaka"), dict(first_name="Aiko"), False),
        (_row("Aiko", "Tanaka", account_id=7), dict(first_name="Aiko"), False),
        # An empty first name matches only an empty one.
        (_row(None, "Tanaka", account_id=7), dict(first_name=None, account_id=7), True),
        (_row("", "Tanaka", account_id=7), dict(first_name="  ", account_id=7), True),
        (_row(None, "Tanaka", account_id=7), dict(first_name="Aiko", account_id=7), False),
        (_row("Aiko", "Tanaka", account_id=7), dict(first_name=None, account_id=7), False),
        # Empty values never match.
        (_row(email=None, last_name="Tanaka"), dict(email=None), False),
        (_row(email="", account_id=7), dict(email="", last_name="Mori", account_id=7), False),
    ],
)
def test_contact_rule(row, person, match):
    person = {"first_name": None, "last_name": "Tanaka", "email": None, "account_id": None,
              **person}
    assert duplicates.is_contact_match(row, **person) is match


def test_contact_matches_show_a_visible_account_only(
    db, me, make_account, make_contact, hide
):
    shown = make_account(name="Shown")
    hidden = make_account(name="Hidden")
    in_shown = make_contact(account=shown, last_name="Abe", email="aiko@example.com")
    in_hidden = make_contact(account=hidden, last_name="Ito", email="aiko@example.com")
    no_account = make_contact(last_name="Ota", email="AIKO@example.com")
    make_contact(last_name="Ueda", email="other@example.com")
    hide("account", ids=[hidden.id])

    found = duplicates.contact_matches(
        db, me, first_name=None, last_name="Tanaka", email="aiko@example.com", account_id=None
    )
    assert [(m.id, m.account) for m in found] == [
        (in_shown.id, duplicates.AccountChoice(id=shown.id, name="Shown")),
        (in_hidden.id, None),
        (no_account.id, None),
    ]


def test_contact_matches_by_name_in_the_same_account(db, me, make_account, make_contact):
    account = make_account()
    other = make_account()
    same = make_contact(account=account, first_name="Aiko", last_name="Tanaka")
    make_contact(account=other, first_name="Aiko", last_name="Tanaka")
    found = duplicates.contact_matches(
        db, me, first_name="AIKO", last_name="tanaka", email=None, account_id=account.id
    )
    assert [m.id for m in found] == [same.id]


def test_hidden_contacts_are_never_mentioned(db, me, make_contact, hide):
    hidden = make_contact(email="aiko@example.com")
    hide("contact", ids=[hidden.id])
    assert duplicates.contact_matches(
        db, me, first_name=None, last_name="Tanaka", email="aiko@example.com", account_id=None
    ) == []
