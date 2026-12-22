"""Name search (spec FR-013, US4; research.md §6).

Phase 1 (T013): the name_contains helper. Phase 4 (T043) adds the API part and the SC-002
timing.
"""

import time
from urllib.parse import quote

import pytest
from sqlalchemy import false, select

from app import permissions
from app.models import Account, Contact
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
    make_contact(first_name="Aiko", last_name="Tanaka")
    make_contact(first_name="Ken", last_name="Tanabe")
    condition = name_contains([Contact.first_name, Contact.last_name], "ken")
    names = list(db.scalars(select(Contact.last_name).where(condition)))
    assert names == ["Tanabe"]


# ===========================================================================
# API part (phase 4, T043): ?q= on endpoints 10 and 15 (US4, contracts/api.md)


@pytest.fixture
def headers(make_user, auth_header):
    return auth_header(make_user(full_name="Aiko Tanaka"))


def _account_names(client, headers, q):
    response = client.get("/api/accounts", params={"q": q}, headers=headers)
    assert response.status_code == 200
    return [item["name"] for item in response.json()]


def _contact_names(client, headers, q):
    response = client.get("/api/contacts", params={"q": q}, headers=headers)
    assert response.status_code == 200
    return [f"{item['first_name']} {item['last_name']}" for item in response.json()]


@pytest.fixture
def three_accounts(make_account, make_user):
    owner = make_user()
    for name in ["Kobe Steel Works", "Osaka Foods", "kobe bakery"]:
        make_account(owner=owner, name=name)


@pytest.fixture
def two_contacts(make_contact, make_user):
    owner = make_user()
    make_contact(owner=owner, first_name="Aiko", last_name="Tanaka")
    make_contact(owner=owner, first_name="Ken", last_name="Tanabe")


def test_accounts_search_matches_part_of_the_name_any_case(client, headers, three_accounts):
    """US4-1: sorted by name as the full list is."""
    assert _account_names(client, headers, "kobe") == ["kobe bakery", "Kobe Steel Works"]


def test_contacts_search_matches_first_last_or_full_name(client, headers, two_contacts):
    """US4-2."""
    assert _contact_names(client, headers, "tana") == ["Ken Tanabe", "Aiko Tanaka"]
    assert _contact_names(client, headers, "aiko") == ["Aiko Tanaka"]
    assert _contact_names(client, headers, "Aiko Tan") == ["Aiko Tanaka"]
    assert _contact_names(client, headers, "ken tanabe") == ["Ken Tanabe"]


def test_contacts_full_name_without_first_name(client, headers, make_contact):
    """A Contact with no first name still matches on its last name."""
    make_contact(last_name="Tanaka")
    response = client.get("/api/contacts", params={"q": "tanaka"}, headers=headers)
    assert [item["last_name"] for item in response.json()] == ["Tanaka"]


def test_no_match_gives_empty_list(client, headers, three_accounts, two_contacts):
    """US4-3 (the "no matches" message is checked in M4)."""
    assert _account_names(client, headers, "Nagoya") == []
    assert _contact_names(client, headers, "Suzuki") == []


def test_spaces_around_the_text_are_ignored(client, headers, three_accounts, two_contacts):
    """US4-4."""
    assert _account_names(client, headers, "  kobe  ") == _account_names(client, headers, "kobe")
    assert _contact_names(client, headers, "  tana ") == _contact_names(client, headers, "tana")


@pytest.mark.parametrize("q", ["", "   "])
def test_empty_search_gives_the_full_list(client, headers, three_accounts, two_contacts, q):
    """US4-4: an empty or spaces-only search is no filter."""
    assert _account_names(client, headers, q) == [
        "kobe bakery", "Kobe Steel Works", "Osaka Foods"
    ]
    assert _contact_names(client, headers, q) == ["Ken Tanabe", "Aiko Tanaka"]


def test_wildcards_are_matched_literally_through_the_api(
    client, headers, make_account, make_contact
):
    for name in ["100% Organic", "1000 Things", "a_b Trading", "axb Trading"]:
        make_account(name=name)
    make_contact(first_name="a_b", last_name="Smith")
    make_contact(first_name="axb", last_name="Jones")

    assert _account_names(client, headers, "100%") == ["100% Organic"]
    assert _account_names(client, headers, "a_b") == ["a_b Trading"]
    assert _account_names(client, headers, "%") == ["100% Organic"]
    assert _contact_names(client, headers, "a_b") == ["a_b Smith"]


def test_search_is_combined_with_the_account_filter(
    client, headers, make_account, make_contact
):
    kobe = make_account(name="Kobe")
    osaka = make_account(name="Osaka")
    make_contact(account=kobe, first_name="Aiko", last_name="Tanaka")
    make_contact(account=osaka, first_name="Ken", last_name="Tanabe")

    response = client.get(
        "/api/contacts", params={"q": "tana", "account_id": kobe.id}, headers=headers
    )
    assert [item["last_name"] for item in response.json()] == ["Tanaka"]


def test_search_text_is_sent_encoded(client, headers, make_account):
    """What the screen sends: encodeURIComponent of the trimmed text."""
    make_account(name="Tom & Jerry")
    make_account(name="Tom")
    response = client.get(f"/api/accounts?q={quote('Tom & J', safe='')}", headers=headers)
    assert [item["name"] for item in response.json()] == ["Tom & Jerry"]


def test_hidden_records_are_never_found(client, headers, monkeypatch, three_accounts, two_contacts):
    """US6-5, search part: the search is applied after visible_records, so hiding every
    record leaves nothing to find."""
    real = permissions.visible_records

    def hide_all(user, object_type, query):
        query = real(user, object_type, query)
        return query.where(false()) if object_type in ("account", "contact") else query

    monkeypatch.setattr(permissions, "visible_records", hide_all)
    assert _account_names(client, headers, "kobe") == []
    assert _contact_names(client, headers, "tana") == []


# ---------------------------------------------------------------------------
# SC-002: 500 Accounts and 1,000 Contacts, every request under 2 seconds

SC002_LIMIT_SECONDS = 2.0


def test_sc002_search_and_lists_are_fast(client, db, headers, make_user, bulk_insert):
    owners = [make_user() for _ in range(5)]
    bulk_insert(
        Account,
        [
            {
                "name": f"{'Kobe' if n % 10 == 0 else 'Osaka'} Company {n:04d}",
                "city": "Kobe",
                "phone": "078-123-4567",
                "owner_id": owners[n % 5].id,
            }
            for n in range(500)
        ],
    )
    account_ids = list(db.scalars(select(Account.id).order_by(Account.id)))
    assert len(account_ids) == 500

    bulk_insert(
        Contact,
        [
            {
                "first_name": f"Person{n:04d}",
                "last_name": "Tanaka" if n % 10 == 0 else "Sato",
                "email": f"person{n}@example.com",
                "account_id": account_ids[n % 500],
                "owner_id": owners[n % 5].id,
            }
            for n in range(1000)
        ],
    )

    timings = {}
    for label, path, params, expected in [
        ("accounts ?q=kobe", "/api/accounts", {"q": "kobe"}, 50),
        ("contacts ?q=tana", "/api/contacts", {"q": "tana"}, 100),
        ("accounts, full list", "/api/accounts", None, 500),
        ("contacts, full list", "/api/contacts", None, 1000),
    ]:
        start = time.perf_counter()
        response = client.get(path, params=params, headers=headers)
        timings[label] = time.perf_counter() - start
        assert response.status_code == 200
        assert len(response.json()) == expected

    print("\nSC-002 timings: " + ", ".join(f"{k} {v:.3f} s" for k, v in timings.items()))
    for label, seconds in timings.items():
        assert seconds < SC002_LIMIT_SECONDS, f"{label} took {seconds:.3f} s"
