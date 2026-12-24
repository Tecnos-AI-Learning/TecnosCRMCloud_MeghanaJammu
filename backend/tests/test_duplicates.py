"""The duplicate comparison of services/duplicates.py and permissions.hidden_account_named
(specs/004-leads research.md §7, §9; spec FR-012, FR-013, FR-026..FR-028, Edge Cases).

Phase 4 (T053): the Account and the Contact comparison used by the Convert page, called
directly (the endpoints are tested in test_lead_convert.py and test_lead_permissions.py).
Phase 5 (T060, below): the Lead comparison and the warning on the create forms 11, 16, 36,
through the API.
"""

from types import SimpleNamespace

import pytest
from sqlalchemy import func, select

from app import permissions
from app.models import Account, Contact, Lead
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


# ===========================================================================
# Phase 5 (T060): the Lead comparison and the warning on the three create forms
# (spec US5-1..US5-9, FR-026..FR-028, FR-033, Edge Cases; contracts/api.md "Errors",
# "Order of checks"; research.md §8, §14 correction C).


@pytest.fixture(autouse=True)
def _fixed_clock(clock):
    return clock


@pytest.fixture
def headers(me, auth_header):
    return auth_header(me)


@pytest.fixture
def ken(make_user):
    return make_user(full_name="Ken Mori")


@pytest.fixture
def dup_calls(monkeypatch):
    """Record every call of a duplicate function (and of hidden_account_named) by name; the
    real function still runs."""
    calls = []

    def wrap(module, name):
        real = getattr(module, name)

        def recorder(*args, **kwargs):
            calls.append(name)
            return real(*args, **kwargs)

        monkeypatch.setattr(module, name, recorder)

    for name in (
        "check_account", "check_contact", "check_lead",
        "account_matches", "contact_matches", "lead_matches",
    ):
        wrap(duplicates, name)
    wrap(permissions, "hidden_account_named")
    return calls


def _count(db, model):
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    return db.scalar(select(func.count()).select_from(model))


def _duplicate(response, message, records, hidden_account=False):
    """A 409 possible_duplicate with exactly these matches, and no `fields`."""
    assert response.status_code == 409, response.text
    assert response.json() == {
        "error": {
            "code": "possible_duplicate",
            "message": message,
            "matches": {"records": records, "hidden_account": hidden_account},
        }
    }


ACCOUNT_MESSAGE = "This Account may already exist:"
CONTACT_MESSAGE = "This Contact may already exist:"
LEAD_MESSAGE = "This Lead may already exist:"
FORBIDDEN = {"error": {"code": "forbidden", "message": "You do not have permission to do this."}}


def _lead_body(**changes):
    body = {"last_name": "Tanaka", "company": "Kobe Steel Works", "email": "aiko@example.com"}
    body.update(changes)
    return body


# ---------------------------------------------------------------------------
# Lead comparison (unit)


def _lead_row(first_name=None, last_name="Tanaka", company="Kobe Steel Works", email=None):
    return SimpleNamespace(
        first_name=first_name, last_name=last_name, company=company, email=email
    )


@pytest.mark.parametrize(
    ("row", "person", "match"),
    [
        # The same email (any name or company).
        (_lead_row(email="Aiko@Example.com", company="Other"), dict(email="aiko@example.com"), True),
        # The same first name, last name and company, any case, spaces, full-width.
        (_lead_row("Aiko"), dict(first_name="ＡＩＫＯ", company="  kobe  STEEL works "), True),
        (_lead_row("Aiko"), dict(first_name="Aiko", company="Kobe Steel"), False),
        (_lead_row("Aiko"), dict(first_name="Aiko", last_name="Tanabe"), False),
        # An empty first name matches only an empty one.
        (_lead_row(None), dict(first_name=None), True),
        (_lead_row(""), dict(first_name="  "), True),
        (_lead_row(None), dict(first_name="Aiko"), False),
        (_lead_row("Aiko"), dict(first_name=None), False),
        # No email: matched by name only; empty emails never match each other.
        (_lead_row("Aiko", last_name="Ito", email=None), dict(first_name="Aiko", email=None), False),
    ],
)
def test_lead_rule(row, person, match):
    person = {"first_name": None, "last_name": "Tanaka", "company": "Kobe Steel Works",
              "email": None, **person}
    assert duplicates.is_lead_match(row, **person) is match


def test_lead_matches_only_open_and_visible_leads(db, me, make_lead, hide):
    new = make_lead(last_name="Abe", email="aiko@example.com", stage="New")
    contacted = make_lead(last_name="Baba", email="AIKO@example.com", stage="Contacted")
    qualified = make_lead(last_name="Chiba", email="aiko@example.com", stage="Qualified")
    make_lead(last_name="Doi", email="aiko@example.com", stage="Not a fit",
              not_a_fit_reason="No need")
    make_lead(last_name="Endo", email="aiko@example.com", stage="Converted")
    hidden = make_lead(last_name="Fujii", email="aiko@example.com")
    hide("lead", ids=[hidden.id])
    found = duplicates.lead_matches(
        db, me, first_name=None, last_name="X", company="Y", email="aiko@example.com"
    )
    assert [m.id for m in found] == [new.id, contacted.id, qualified.id]


def test_lead_matches_read_only_through_visible_records(db, me, make_lead, spy):
    make_lead(email="aiko@example.com")
    spy.clear()
    duplicates.lead_matches(db, me, first_name=None, last_name="X", company="Y",
                            email="aiko@example.com")
    assert spy == [("visible_records", None, "lead")]


# ---------------------------------------------------------------------------
# Account create (11): US5-1, US5-4, US5-6


@pytest.mark.parametrize("typed", ["  kobe  STEEL works ", "ｋｏｂｅ　ＳＴＥＥＬ　Ｗｏｒｋｓ"])
def test_account_match_warns_and_saves_nothing(client, db, headers, make_account, ken, typed):
    existing = make_account(owner=ken, name="Kobe Steel Works", city="Kobe")
    response = client.post("/api/accounts", json={"name": typed, "city": "Osaka"}, headers=headers)
    _duplicate(response, ACCOUNT_MESSAGE, [
        {"id": existing.id, "name": "Kobe Steel Works", "city": "Kobe",
         "owner": {"id": ken.id, "full_name": "Ken Mori"}},
    ])
    assert _count(db, Account) == 1


def test_account_save_anyway_saves(client, db, headers, make_account, me):
    make_account(name="Kobe Steel Works")
    response = client.post(
        "/api/accounts", json={"name": "Kobe Steel Works", "save_anyway": True}, headers=headers
    )
    assert response.status_code == 201, response.text
    assert response.json()["name"] == "Kobe Steel Works"
    assert response.json()["owner"]["id"] == me.id
    assert "save_anyway" not in response.json()
    assert _count(db, Account) == 2


def test_similar_account_name_gives_no_warning(client, db, headers, make_account):
    make_account(name="Kobe Steel")
    response = client.post("/api/accounts", json={"name": "Kobe Steel Works"}, headers=headers)
    assert response.status_code == 201, response.text
    assert _count(db, Account) == 2


def test_only_a_hidden_account_gives_the_sentence_and_no_records(
    client, db, headers, make_account, hide
):
    hidden = make_account(name="Kobe Steel Works", city="Kobe")
    hide("account", ids=[hidden.id])
    response = client.post("/api/accounts", json={"name": "kobe steel works"}, headers=headers)
    _duplicate(response, ACCOUNT_MESSAGE, [], hidden_account=True)
    assert "Kobe" not in response.text.replace(ACCOUNT_MESSAGE, "")  # no detail of it
    assert _count(db, Account) == 1


def test_visible_and_hidden_accounts_are_shown_together(
    client, headers, make_account, ken, hide
):
    shown = make_account(owner=ken, name="Kobe Steel Works")
    hidden = make_account(name="KOBE STEEL WORKS", city="Secret City")
    hide("account", ids=[hidden.id])
    response = client.post("/api/accounts", json={"name": "Kobe Steel Works"}, headers=headers)
    _duplicate(response, ACCOUNT_MESSAGE, [
        {"id": shown.id, "name": "Kobe Steel Works", "city": None,
         "owner": {"id": ken.id, "full_name": "Ken Mori"}},
    ], hidden_account=True)
    assert "Secret City" not in response.text


def test_hidden_account_save_anyway_saves(client, db, headers, make_account, hide):
    hidden = make_account(name="Kobe Steel Works")
    hide("account", ids=[hidden.id])
    response = client.post(
        "/api/accounts", json={"name": "Kobe Steel Works", "save_anyway": True}, headers=headers
    )
    assert response.status_code == 201, response.text
    assert _count(db, Account) == 2


# ---------------------------------------------------------------------------
# Contact create (16): US5-2, US5-7


def test_contact_with_a_known_email_warns_in_any_account(
    client, db, headers, make_account, make_contact
):
    kobe = make_account(name="Kobe Steel Works")
    other = make_account(name="Akashi Foods")
    existing = make_contact(account=kobe, first_name="Aiko", last_name="Tanaka",
                            email="aiko@example.com")
    for account_id in (other.id, None):
        response = client.post(
            "/api/contacts",
            json={"last_name": "Ito", "email": "ＡＩＫＯ@example.com", "account_id": account_id},
            headers=headers,
        )
        _duplicate(response, CONTACT_MESSAGE, [
            {"id": existing.id, "first_name": "Aiko", "last_name": "Tanaka",
             "email": "aiko@example.com", "account": {"id": kobe.id, "name": "Kobe Steel Works"}},
        ])
    assert _count(db, Contact) == 1


def test_contact_same_name_only_in_the_same_account(
    client, db, headers, make_account, make_contact
):
    kobe = make_account(name="Kobe Steel Works")
    other = make_account(name="Akashi Foods")
    existing = make_contact(account=kobe, first_name="Aiko", last_name="Tanaka")
    body = {"first_name": " aiko ", "last_name": "TANAKA", "email": "new@example.com"}

    same = client.post("/api/contacts", json={**body, "account_id": kobe.id}, headers=headers)
    _duplicate(same, CONTACT_MESSAGE, [
        {"id": existing.id, "first_name": "Aiko", "last_name": "Tanaka", "email": None,
         "account": {"id": kobe.id, "name": "Kobe Steel Works"}},
    ])
    elsewhere = client.post("/api/contacts", json={**body, "account_id": other.id},
                            headers=headers)
    assert elsewhere.status_code == 201, elsewhere.text
    no_account = client.post("/api/contacts", json={**body, "email": "x@example.com"},
                             headers=headers)
    assert no_account.status_code == 201, no_account.text
    assert _count(db, Contact) == 3


def test_contact_empty_first_name_matches_only_an_empty_one(
    client, headers, make_account, make_contact
):
    kobe = make_account()
    existing = make_contact(account=kobe, last_name="Tanaka")  # no first name
    with_first = client.post("/api/contacts", json={"first_name": "Aiko", "last_name": "Tanaka",
                                                     "account_id": kobe.id}, headers=headers)
    assert with_first.status_code == 201, with_first.text
    without = client.post("/api/contacts", json={"first_name": "  ", "last_name": "Tanaka",
                                                  "account_id": kobe.id}, headers=headers)
    assert without.status_code == 409
    assert [r["id"] for r in without.json()["error"]["matches"]["records"]] == [existing.id]


def test_contact_match_whose_account_is_hidden_has_no_account(
    client, headers, make_account, make_contact, hide
):
    secret = make_account(name="Secret Works")
    existing = make_contact(account=secret, last_name="Tanaka", email="aiko@example.com")
    hide("account", ids=[secret.id])
    response = client.post("/api/contacts", json={"last_name": "Ito", "email": "aiko@example.com"},
                           headers=headers)
    _duplicate(response, CONTACT_MESSAGE, [
        {"id": existing.id, "first_name": None, "last_name": "Tanaka",
         "email": "aiko@example.com", "account": None},
    ])
    assert "Secret" not in response.text


def test_hidden_contact_is_never_mentioned_and_the_contact_is_saved(
    client, db, headers, make_contact, hide
):
    hidden = make_contact(last_name="Tanaka", email="aiko@example.com")
    hide("contact", ids=[hidden.id])
    response = client.post("/api/contacts", json={"last_name": "Tanaka",
                                                   "email": "aiko@example.com"}, headers=headers)
    assert response.status_code == 201, response.text
    assert _count(db, Contact) == 2


def test_contact_save_anyway_saves(client, db, headers, make_contact, me):
    make_contact(email="aiko@example.com")
    response = client.post(
        "/api/contacts",
        json={"last_name": "Tanaka", "email": "aiko@example.com", "save_anyway": True},
        headers=headers,
    )
    assert response.status_code == 201, response.text
    assert response.json()["owner"]["id"] == me.id
    assert _count(db, Contact) == 2


# ---------------------------------------------------------------------------
# Lead create (36): US5-3, US5-7


def test_lead_with_the_email_of_an_open_lead_warns(client, db, headers, make_lead):
    existing = make_lead(first_name="Aiko", last_name="Tanaka", company="Kobe Steel Works",
                         email="aiko@example.com", stage="Contacted")
    response = client.post(
        "/api/leads", json=_lead_body(last_name="Ito", company="Other", email="ＡＩＫＯ@example.com"),
        headers=headers,
    )
    _duplicate(response, LEAD_MESSAGE, [
        {"id": existing.id, "first_name": "Aiko", "last_name": "Tanaka",
         "company": "Kobe Steel Works", "email": "aiko@example.com"},
    ])
    assert _count(db, Lead) == 1


def test_lead_with_the_full_name_and_company_of_an_open_lead_warns(
    client, db, headers, make_lead
):
    existing = make_lead(first_name="Aiko", last_name="Tanaka", company="Kobe Steel Works",
                         email=None, phone="078-123-4567")
    response = client.post(
        "/api/leads",
        json=_lead_body(first_name="aiko", last_name=" TANAKA ", company="ｋｏｂｅ steel  works",
                        email=None, phone="06-000-0000"),
        headers=headers,
    )
    _duplicate(response, LEAD_MESSAGE, [
        {"id": existing.id, "first_name": "Aiko", "last_name": "Tanaka",
         "company": "Kobe Steel Works", "email": None},
    ])
    # The same name in another company: no warning.
    other = client.post("/api/leads", json=_lead_body(first_name="Aiko", company="Kobe Steel",
                                                      email="x@example.com"), headers=headers)
    assert other.status_code == 201, other.text
    assert _count(db, Lead) == 2


@pytest.mark.parametrize(
    "fields_",
    [
        dict(stage="Not a fit", not_a_fit_reason="No need"),
        dict(stage="Converted"),
    ],
)
def test_not_a_fit_and_converted_leads_are_not_matched(client, db, headers, make_lead, fields_):
    make_lead(first_name="Aiko", last_name="Tanaka", company="Kobe Steel Works",
              email="aiko@example.com", **fields_)
    response = client.post("/api/leads", json=_lead_body(first_name="Aiko"), headers=headers)
    assert response.status_code == 201, response.text
    assert _count(db, Lead) == 2


def test_hidden_lead_is_never_mentioned_and_the_lead_is_saved(
    client, db, headers, make_lead, hide
):
    hidden = make_lead(email="aiko@example.com")
    hide("lead", ids=[hidden.id])
    response = client.post("/api/leads", json=_lead_body(), headers=headers)
    assert response.status_code == 201, response.text
    assert _count(db, Lead) == 2


def test_lead_save_anyway_saves(client, db, headers, make_lead, me):
    make_lead(email="aiko@example.com")
    response = client.post("/api/leads", json=_lead_body(save_anyway=True), headers=headers)
    assert response.status_code == 201, response.text
    assert response.json()["stage"] == "New"
    assert response.json()["owner"]["id"] == me.id
    assert _count(db, Lead) == 2


# ---------------------------------------------------------------------------
# save_anyway: a real boolean, default false, never stored (correction C)

CREATES = [
    ("/api/accounts", {"name": "Kobe Steel Works"}, Account),
    ("/api/contacts", {"last_name": "Tanaka"}, Contact),
    ("/api/leads", _lead_body(), Lead),
]


@pytest.mark.parametrize(("path", "body", "model"), CREATES)
@pytest.mark.parametrize("save_anyway", [True, False])
def test_create_without_a_match_saves_with_save_anyway_true_or_false(
    client, db, headers, path, body, model, save_anyway
):
    response = client.post(path, json={**body, "save_anyway": save_anyway}, headers=headers)
    assert response.status_code == 201, response.text
    assert "save_anyway" not in response.json()
    assert _count(db, model) == 1


@pytest.mark.parametrize(("path", "body", "model"), CREATES)
@pytest.mark.parametrize("value", ["yes", "true", 1, 0, None, [], {}])
def test_save_anyway_must_be_a_real_boolean(client, db, headers, path, body, model, value):
    response = client.post(path, json={**body, "save_anyway": value}, headers=headers)
    assert response.status_code == 422, response.text
    error = response.json()["error"]
    assert error["code"] == "validation_error"
    assert set(error["fields"]) == {"save_anyway"}
    assert _count(db, model) == 0


# ---------------------------------------------------------------------------
# Order of checks: 403 and 422 before the duplicate check (US5-5, US5-9)


@pytest.mark.parametrize(
    ("kind", "path", "body"),
    [
        ("account", "/api/accounts", {"name": "Kobe Steel Works"}),
        ("contact", "/api/contacts", {"last_name": "Tanaka", "email": "aiko@example.com"}),
        ("lead", "/api/leads", _lead_body()),
    ],
)
def test_refused_create_reveals_no_matches(
    client, db, headers, make_account, make_contact, make_lead, refuse, dup_calls, hide,
    kind, path, body,
):
    hidden = make_account(name="Kobe Steel Works")
    make_account(name="Kobe Steel Works")
    make_contact(last_name="Tanaka", email="aiko@example.com")
    make_lead(email="aiko@example.com")
    hide("account", ids=[hidden.id])
    refuse(kind, "create")
    response = client.post(path, json=body, headers=headers)
    assert response.status_code == 403
    assert response.json() == FORBIDDEN
    assert dup_calls == []  # no duplicate function, no hidden_account_named


def test_account_field_problem_comes_before_the_match(
    client, headers, make_account, dup_calls
):
    make_account(name="Kobe Steel Works")
    response = client.post("/api/accounts", json={"name": "Kobe Steel Works",
                                                   "phone": "1" * 41}, headers=headers)
    assert response.status_code == 422
    assert set(response.json()["error"]["fields"]) == {"phone"}
    assert "matches" not in response.json()["error"]
    assert dup_calls == []


def test_contact_field_problems_come_before_the_match(
    client, headers, make_account, make_contact, hide, dup_calls
):
    make_contact(email="aiko@example.com")
    too_long = client.post("/api/contacts", json={"last_name": "Ito", "email": "aiko@example.com",
                                                   "phone": "1" * 41}, headers=headers)
    assert too_long.status_code == 422
    assert set(too_long.json()["error"]["fields"]) == {"phone"}
    # The chosen Account (a rule of the service) is checked before the duplicate check too.
    secret = make_account()
    hide("account", ids=[secret.id])
    hidden_account = client.post(
        "/api/contacts",
        json={"last_name": "Ito", "email": "aiko@example.com", "account_id": secret.id},
        headers=headers,
    )
    assert hidden_account.status_code == 422
    assert set(hidden_account.json()["error"]["fields"]) == {"account_id"}
    assert dup_calls == []


def test_lead_field_problems_come_before_the_match(client, headers, make_lead, dup_calls):
    make_lead(first_name="Aiko", last_name="Tanaka", company="Kobe Steel Works",
              email="aiko@example.com")
    too_long = client.post("/api/leads", json=_lead_body(job_title="x" * 101), headers=headers)
    assert too_long.status_code == 422
    assert set(too_long.json()["error"]["fields"]) == {"job_title"}
    # "Enter an email or a phone number." (a rule of the service) comes first too.
    no_contact = client.post("/api/leads", json=_lead_body(first_name="Aiko", email=None),
                             headers=headers)
    assert no_contact.status_code == 422
    assert set(no_contact.json()["error"]["fields"]) == {"email", "phone"}
    assert dup_calls == []


def test_save_anyway_runs_no_duplicate_check_at_all(
    client, headers, make_account, make_contact, make_lead, dup_calls
):
    make_account(name="Kobe Steel Works")
    make_contact(email="aiko@example.com")
    make_lead(email="aiko@example.com")
    for path, body, _model in CREATES:
        body = {**body, "email": "aiko@example.com"} if path != "/api/accounts" else body
        response = client.post(path, json={**body, "save_anyway": True}, headers=headers)
        assert response.status_code == 201, response.text
    assert dup_calls == []


def test_hidden_account_named_is_asked_only_by_the_account_create(
    client, headers, dup_calls
):
    client.post("/api/contacts", json={"last_name": "Tanaka"}, headers=headers)
    client.post("/api/leads", json=_lead_body(), headers=headers)
    assert "hidden_account_named" not in dup_calls
    client.post("/api/accounts", json={"name": "Kobe"}, headers=headers)
    assert "hidden_account_named" in dup_calls


def test_the_cleaned_values_are_compared(client, headers, monkeypatch):
    """The check gets the request model's cleaned values (trimmed, full-width email
    half-width), not the raw body."""
    seen = {}

    def record(db_, user, **values):
        seen.update(values)

    monkeypatch.setattr(duplicates, "check_lead", record)
    response = client.post(
        "/api/leads",
        json={"first_name": "  Aiko ", "last_name": " Tanaka ", "company": "  Kobe Steel Works ",
              "email": " ａｉｋｏ＠example.com "},
        headers=headers,
    )
    assert response.status_code == 201, response.text
    assert seen == {"first_name": "Aiko", "last_name": "Tanaka", "company": "Kobe Steel Works",
                    "email": "aiko@example.com"}


# ---------------------------------------------------------------------------
# Edits and Convert never warn (US5-8, FR-018)


def test_edits_never_warn(client, headers, make_account, make_contact, make_lead, dup_calls):
    make_account(name="Kobe Steel Works")
    account = make_account(name="Akashi")
    make_contact(email="aiko@example.com")
    contact = make_contact(email="other@example.com")
    make_lead(email="aiko@example.com")
    lead = make_lead(email="lead@example.com")

    assert client.patch(f"/api/accounts/{account.id}", json={"name": "Kobe Steel Works"},
                        headers=headers).status_code == 200
    assert client.patch(f"/api/contacts/{contact.id}", json={"email": "aiko@example.com"},
                        headers=headers).status_code == 200
    # save_anyway on an edit body is simply not a field (ignored like any unknown field).
    assert client.patch(f"/api/leads/{lead.id}", json={"opened_stage": "New",
                                                       "email": "aiko@example.com",
                                                       "save_anyway": "yes"},
                        headers=headers).status_code == 200
    assert dup_calls == []


def test_convert_never_warns(client, db, headers, make_account, make_contact, make_lead):
    make_account(name="Kobe Steel Works")
    make_contact(email="aiko@example.com")
    make_lead(email="aiko@example.com")
    lead = make_lead(first_name="Aiko", last_name="Tanaka", company="Kobe Steel Works",
                     email="aiko@example.com", stage="Qualified")
    response = client.post(
        f"/api/leads/{lead.id}/convert",
        json={"account_choice": "new", "contact_choice": "new", "opportunity": None},
        headers=headers,
    )
    assert response.status_code == 200, response.text
    assert response.json()["stage"] == "Converted"
    assert _count(db, Account) == 2
