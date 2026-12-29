"""Drop-down lists: GET /api/choices/owners, /accounts, /industries
(contracts/api.md endpoints 20-22; spec FR-012, US6-8 list part, FR-022 industry list),
and from 003: /stages and /lost-reasons (003 endpoints 33, 34; FR-007, FR-017)."""

import pytest

from app.models import ROLE_ADMINISTRATOR, ROLE_SALES_REP


@pytest.mark.parametrize("caller_role", [ROLE_SALES_REP, ROLE_ADMINISTRATOR])
def test_owners_lists_active_users_sorted_by_full_name(
    client, make_user, auth_header, caller_role
):
    """005 (FR-020 to FR-022): an Administrator may choose every active user, a Sales Rep only
    themselves. The other roles and the CEO are in test_new_owner.py."""
    caller = make_user(full_name="Mika Caller", role=caller_role)
    zed = make_user(full_name="Zed Yamada")
    aiko = make_user(full_name="aiko Tanaka")
    ken = make_user(full_name="Ken Sato")
    make_user(full_name="Inactive Person", is_active=False)

    response = client.get("/api/choices/owners", headers=auth_header(caller))

    assert response.status_code == 200
    if caller_role == ROLE_SALES_REP:
        assert response.json() == [{"id": caller.id, "full_name": "Mika Caller"}]
        return
    assert response.json() == [
        {"id": aiko.id, "full_name": "aiko Tanaka"},
        {"id": ken.id, "full_name": "Ken Sato"},
        {"id": caller.id, "full_name": "Mika Caller"},
        {"id": zed.id, "full_name": "Zed Yamada"},
    ]


def test_owners_items_have_only_id_and_full_name(client, make_user, auth_header):
    caller = make_user()
    response = client.get("/api/choices/owners", headers=auth_header(caller))
    for item in response.json():
        assert set(item) == {"id", "full_name"}  # no email or other user data


def test_owners_with_equal_names_keep_id_order(client, make_user, auth_header):
    caller = make_user(full_name="Caller")
    first = make_user(full_name="Same Name")
    second = make_user(full_name="same name")
    response = client.get("/api/choices/owners", headers=auth_header(caller))
    ids = [item["id"] for item in response.json()]
    assert ids == [caller.id, first.id, second.id]


def test_accounts_returns_id_and_name_sorted_by_name(
    client, make_user, make_account, auth_header
):
    caller = make_user()
    gamma = make_account(name="Gamma Foods", industry="Retail and Wholesale", city="Osaka")
    alpha_upper = make_account(name="Alpha")
    beta = make_account(name="beta works")
    alpha_lower = make_account(name="alpha")

    response = client.get("/api/choices/accounts", headers=auth_header(caller))

    assert response.status_code == 200
    assert response.json() == [
        {"id": alpha_upper.id, "name": "Alpha"},
        {"id": alpha_lower.id, "name": "alpha"},
        {"id": beta.id, "name": "beta works"},
        {"id": gamma.id, "name": "Gamma Foods"},
    ]


def test_accounts_includes_accounts_of_other_owners(client, make_user, make_account, auth_header):
    caller = make_user()
    mine = make_account(owner=caller, name="Mine")
    theirs = make_account(name="Theirs")
    response = client.get("/api/choices/accounts", headers=auth_header(caller))
    assert [item["id"] for item in response.json()] == [mine.id, theirs.id]


def test_accounts_empty(client, make_user, auth_header):
    response = client.get("/api/choices/accounts", headers=auth_header(make_user()))
    assert response.status_code == 200
    assert response.json() == []


def test_industries_in_the_spec_order(client, make_user, auth_header):
    response = client.get("/api/choices/industries", headers=auth_header(make_user()))
    assert response.status_code == 200
    assert response.json() == [
        "Manufacturing",
        "IT and Software",
        "Finance and Insurance",
        "Retail and Wholesale",
        "Healthcare",
        "Education",
        "Construction and Real Estate",
        "Transport and Logistics",
        "Government and Public",
        "Other",
    ]


# ---------------------------------------------------------------------------
# 003 endpoints 33 and 34 (T016)


def test_stages_in_stage_order_with_probability(client, make_user, auth_header):
    response = client.get("/api/choices/stages", headers=auth_header(make_user()))
    assert response.status_code == 200
    assert response.json() == [
        {"name": "New", "probability": 10, "is_closed": False},
        {"name": "Discovery", "probability": 25, "is_closed": False},
        {"name": "Proposal", "probability": 50, "is_closed": False},
        {"name": "Negotiation", "probability": 75, "is_closed": False},
        {"name": "Won", "probability": 100, "is_closed": True},
        {"name": "Lost", "probability": 0, "is_closed": True},
    ]


def test_lost_reasons_in_the_spec_order(client, make_user, auth_header):
    response = client.get("/api/choices/lost-reasons", headers=auth_header(make_user()))
    assert response.status_code == 200
    assert response.json() == [
        "Price",
        "Competitor",
        "No budget",
        "No decision",
        "Not a good fit",
        "Other",
    ]


# ---------------------------------------------------------------------------
# 004 endpoint 45 (T012)


def test_lead_lists_in_the_spec_order(client, make_user, auth_header):
    response = client.get("/api/choices/lead-lists", headers=auth_header(make_user()))
    assert response.status_code == 200
    assert response.json() == {
        "stages": [
            {"name": "New", "is_open": True},
            {"name": "Contacted", "is_open": True},
            {"name": "Qualified", "is_open": True},
            {"name": "Converted", "is_open": False},
            {"name": "Not a fit", "is_open": False},
        ],
        "sources": ["Website", "Referral", "Exhibition", "Phone call", "Email", "Other"],
        "not_a_fit_reasons": [
            "No need",
            "No budget",
            "No reply",
            "Wrong contact",
            "Duplicate",
            "Other",
        ],
    }


def test_lead_lists_leave_the_opportunity_stages_unchanged(client, make_user, auth_header):
    headers = auth_header(make_user())
    client.get("/api/choices/lead-lists", headers=headers)
    names = [item["name"] for item in client.get("/api/choices/stages", headers=headers).json()]
    assert names == ["New", "Discovery", "Proposal", "Negotiation", "Won", "Lost"]
