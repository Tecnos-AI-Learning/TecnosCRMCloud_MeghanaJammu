"""Leads (specs/004-leads). Phase 1 (T014): the model's foreign keys and indexes, checked on
Base.metadata (migration 0005 is compared with the model by `alembic check`). Phase 2 (T019):
the list with its groups and search, a Lead's page with the three links of a converted Lead,
create, delete, and deletes of records linked from a converted Lead.

Every time comes from the `clock` fixture (autouse below), never from the PC's real date.
Field rules are in test_lead_fields.py, the edit rules in test_lead_stages.py, the permission
checks in test_lead_permissions.py.
"""

from datetime import datetime, timezone

import pytest
from sqlalchemy import event

from app import permissions
from app.models import Base, Lead
from app.models.lead import (
    CONVERTED_ACCOUNT_FK_NAME,
    CONVERTED_CONTACT_FK_NAME,
    CONVERTED_OPPORTUNITY_FK_NAME,
)
from tests.conftest import ID_COLUMNS, REAL_VISIBLE_RECORDS

LEADS =Base.metadata.tables["leads"]


def _foreign_key(column_name):
    (fk,) = LEADS.c[column_name].foreign_keys
    return fk


def test_the_three_links_are_named_set_null_foreign_keys():
    expected = {
        "converted_account_id": ("fk_leads_converted_account_id_accounts", "accounts.id"),
        "converted_contact_id": ("fk_leads_converted_contact_id_contacts", "contacts.id"),
        "converted_opportunity_id": (
            "fk_leads_converted_opportunity_id_opportunities",
            "opportunities.id",
        ),
    }
    for column_name, (name, target) in expected.items():
        fk = _foreign_key(column_name)
        assert fk.constraint.name == name
        assert fk.target_fullname == target
        assert fk.ondelete == "SET NULL"


def test_the_fk_name_constants_match_data_model():
    assert CONVERTED_ACCOUNT_FK_NAME == "fk_leads_converted_account_id_accounts"
    assert CONVERTED_CONTACT_FK_NAME == "fk_leads_converted_contact_id_contacts"
    assert CONVERTED_OPPORTUNITY_FK_NAME == "fk_leads_converted_opportunity_id_opportunities"


def test_user_links_have_no_on_delete_rule():
    for column_name in ("converted_by_id", "owner_id"):
        fk = _foreign_key(column_name)
        assert fk.target_fullname == "users.id"
        assert fk.ondelete is None


def test_every_foreign_key_column_has_an_index():
    indexed = {tuple(c.name for c in index.columns) for index in LEADS.indexes}
    for column_name in (
        "owner_id",
        "converted_by_id",
        "converted_account_id",
        "converted_contact_id",
        "converted_opportunity_id",
    ):
        assert (column_name,) in indexed, column_name


def test_list_indexes_of_data_model():
    names = {index.name: tuple(c.name for c in index.columns) for index in LEADS.indexes}
    assert names["ix_leads_stage_created_at"] == ("stage", "created_at")
    assert names["ix_leads_last_name_first_name"] == ("last_name", "first_name")
    assert names["ix_leads_converted_at"] == ("converted_at",)


def test_owner_relationship_uses_owner_id(make_lead, make_user, db):
    owner = make_user(full_name="Ken Mori")
    converter = make_user(full_name="Aiko Sato")
    lead = make_lead(owner=owner, converted_by_id=converter.id)
    assert lead.owner.full_name == "Ken Mori"


# ===========================================================================
# Phase 2 (T019): endpoints 35-39 through the API

NOT_FOUND = {"error": {"code": "not_found", "message": "The requested item was not found."}}
LEAD_CONVERTED = {
    "error": {
        "code": "lead_converted",
        "message": "This Lead has been converted and can no longer be changed.",
    }
}
ACCOUNT_HAS_OPPORTUNITIES = {
    "error": {
        "code": "account_has_opportunities",
        "message": "This Account has Opportunities. Delete them or move them to another "
        "Account first.",
    }
}
NOT_CONVERTED_PARTS = {
    "converted_at": None,
    "converted_by": None,
    "converted_account": None,
    "converted_contact": None,
    "converted_opportunity": None,
}


@pytest.fixture(autouse=True)
def _fixed_clock(clock):
    """Every test of this file runs on the fake clock (created, updated, converted times)."""
    return clock


@pytest.fixture
def me(make_user):
    return make_user(full_name="Aiko Sato")


@pytest.fixture
def headers(me, auth_header):
    return auth_header(me)


def _body(**changes):
    body = {"last_name": "Tanaka", "company": "Kobe Steel Works", "email": "aiko@example.com"}
    body.update(changes)
    return body


def _ids(response):
    assert response.status_code == 200, response.text
    return [item["id"] for item in response.json()]


def _saved(db, lead_id):
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    return db.get(Lead, lead_id)


# ---------------------------------------------------------------------------
# Create (US1-1, US1-2, US6-1)


def test_create_with_required_fields_only(client, headers, me, clock):
    response = client.post("/api/leads", json=_body(), headers=headers)
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["stage"] == "New"
    assert body["is_open"] is True
    assert body["owner"] == {"id": me.id, "full_name": "Aiko Sato", "is_active": True}
    assert (body["last_name"], body["company"], body["email"]) == (
        "Tanaka",
        "Kobe Steel Works",
        "aiko@example.com",
    )
    assert body["first_name"] is None and body["phone"] is None and body["source"] is None
    assert body["not_a_fit_reason"] is None and body["not_a_fit_note"] is None
    assert body["created_at"] == body["updated_at"] == "2026-12-21T09:00:00Z"
    for name, value in NOT_CONVERTED_PARTS.items():
        assert body[name] == value
    # The page shows the same Lead.
    page = client.get(f"/api/leads/{body['id']}", headers=headers)
    assert page.status_code == 200
    assert page.json() == body


def test_create_with_every_field(client, headers):
    values = {
        "first_name": "Aiko",
        "last_name": "Tanaka",
        "company": "Kobe Steel Works",
        "job_title": "Buyer",
        "email": "aiko@example.com",
        "phone": "078-123-4567",
        "source": "Exhibition",
        "description": "Met at the Osaka fair.",
    }
    response = client.post("/api/leads", json=values, headers=headers)
    assert response.status_code == 201, response.text
    body = client.get(f"/api/leads/{response.json()['id']}", headers=headers).json()
    for name, value in values.items():
        assert body[name] == value


def test_owner_stage_and_converted_fields_sent_on_create_are_ignored(
    client, db, headers, me, make_user, make_account
):
    """US6-1, contracts "36 create": stage, owner_id and converted_* are ignored."""
    other = make_user()
    account = make_account()
    response = client.post(
        "/api/leads",
        json=_body(
            owner_id=other.id,
            stage="Converted",
            converted_at="2026-12-01T00:00:00Z",
            converted_by_id=other.id,
            converted_account_id=account.id,
            not_a_fit_reason="No need",
        ),
        headers=headers,
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["owner"]["id"] == me.id
    assert body["stage"] == "New"
    assert body["not_a_fit_reason"] is None
    for name, value in NOT_CONVERTED_PARTS.items():
        assert body[name] == value
    saved = _saved(db, body["id"])
    assert (saved.owner_id, saved.converted_account_id, saved.converted_by_id) == (
        me.id,
        None,
        None,
    )


# ---------------------------------------------------------------------------
# One Lead (US1-9), unknown Leads (US4-4)


def test_page_of_a_not_a_fit_lead_shows_reason_and_note(client, headers, make_lead):
    lead = make_lead(stage="Not a fit", not_a_fit_reason="Other", not_a_fit_note="Moved away.")
    body = client.get(f"/api/leads/{lead.id}", headers=headers).json()
    assert (body["stage"], body["is_open"]) == ("Not a fit", False)
    assert (body["not_a_fit_reason"], body["not_a_fit_note"]) == ("Other", "Moved away.")
    for name, value in NOT_CONVERTED_PARTS.items():
        assert body[name] == value


@pytest.mark.parametrize(
    ("method", "body"),
    [("GET", None), ("PATCH", {"opened_stage": "New", "last_name": "X"}), ("DELETE", None)],
)
def test_unknown_lead_is_not_found(client, headers, method, body):
    response = client.request(method, "/api/leads/999999", json=body, headers=headers)
    assert response.status_code == 404
    assert response.json() == NOT_FOUND


# ---------------------------------------------------------------------------
# List: groups and order (US1-10, FR-006)


def _make_at(make_lead, clock, when, **fields):
    """A Lead whose created_at is `when` (the clock is set, then the Lead is saved)."""
    clock.now = when
    return make_lead(**fields)


def _at(day, hour=9):
    return datetime(2026, 12, day, hour, 0, 0, tzinfo=timezone.utc)


def test_groups_and_their_order(client, headers, make_lead, clock):
    old_new = _make_at(make_lead, clock, _at(1), stage="New", last_name="A")
    young_qualified = _make_at(make_lead, clock, _at(5), stage="Qualified", last_name="B")
    mid_contacted = _make_at(make_lead, clock, _at(3), stage="Contacted", last_name="C")
    old_naf = _make_at(
        make_lead, clock, _at(2), stage="Not a fit", not_a_fit_reason="No need", last_name="D"
    )
    young_naf = _make_at(
        make_lead, clock, _at(6), stage="Not a fit", not_a_fit_reason="No budget", last_name="E"
    )
    # Converted: the newest CONVERTED first, whatever the created time.
    conv_early = _make_at(
        make_lead, clock, _at(7), stage="Converted", converted_at=_at(8), last_name="F"
    )
    conv_late = _make_at(
        make_lead, clock, _at(4), stage="Converted", converted_at=_at(9), last_name="G"
    )

    assert _ids(client.get("/api/leads", headers=headers)) == [
        old_new.id,
        mid_contacted.id,
        young_qualified.id,
    ]
    assert _ids(client.get("/api/leads?group=open", headers=headers)) == [
        old_new.id,
        mid_contacted.id,
        young_qualified.id,
    ]
    assert _ids(client.get("/api/leads?group=not_a_fit", headers=headers)) == [
        young_naf.id,
        old_naf.id,
    ]
    assert _ids(client.get("/api/leads?group=converted", headers=headers)) == [
        conv_late.id,
        conv_early.id,
    ]
    assert _ids(client.get("/api/leads?group=all", headers=headers)) == [
        conv_early.id,  # created Dec 7
        young_naf.id,  # Dec 6
        young_qualified.id,  # Dec 5
        conv_late.id,  # Dec 4
        mid_contacted.id,  # Dec 3
        old_naf.id,  # Dec 2
        old_new.id,  # Dec 1
    ]


def test_ties_by_last_name_first_name_then_id(client, headers, make_lead, clock):
    when = _at(10)
    b = _make_at(make_lead, clock, when, last_name="Mori", first_name="Ken")
    a2 = _make_at(make_lead, clock, when, last_name="Abe", first_name="Yui")
    a1 = _make_at(make_lead, clock, when, last_name="Abe", first_name="Aya")
    a1_again = _make_at(make_lead, clock, when, last_name="Abe", first_name="Aya")
    expected = [a1.id, a1_again.id, a2.id, b.id]
    assert _ids(client.get("/api/leads?group=open", headers=headers)) == expected
    assert _ids(client.get("/api/leads?group=all", headers=headers)) == expected


def test_summary_fields(client, headers, make_lead, make_user, clock):
    owner = make_user(full_name="Ken Mori")
    _make_at(
        make_lead,
        clock,
        _at(2),
        owner=owner,
        first_name="Aiko",
        last_name="Tanaka",
        company="Kobe Steel Works",
        stage="Not a fit",
        not_a_fit_reason="No reply",
        not_a_fit_note="Hidden in the list",
        email="aiko@example.com",
        phone="078-1",
        job_title="Buyer",
    )
    (row,) = client.get("/api/leads?group=not_a_fit", headers=headers).json()
    assert set(row) == {
        "id",
        "first_name",
        "last_name",
        "company",
        "stage",
        "email",
        "phone",
        "owner",
        "not_a_fit_reason",
        "created_at",
        "converted_at",
    }
    assert row["owner"] == {"id": owner.id, "full_name": "Ken Mori"}
    assert row["not_a_fit_reason"] == "No reply"
    assert row["created_at"] == "2026-12-02T09:00:00Z"
    assert row["converted_at"] is None


def test_converted_row_has_its_converted_time(client, headers, make_lead, clock):
    _make_at(make_lead, clock, _at(2), stage="Converted", converted_at=_at(3, hour=1))
    (row,) = client.get("/api/leads?group=converted", headers=headers).json()
    assert row["converted_at"] == "2026-12-03T01:00:00Z"


def test_empty_groups_are_empty_lists(client, headers):
    for group in ("open", "not_a_fit", "converted", "all"):
        assert client.get(f"/api/leads?group={group}", headers=headers).json() == []


def test_list_loads_owners_with_the_leads(client, headers, make_lead, make_user, test_engine):
    """The owner comes with the list (joinedload): the number of database statements does
    not grow with the number of Leads (no query per row)."""
    statements = []

    def _count(conn, cursor, statement, parameters, context, executemany):
        statements.append(statement)

    def _statements_for_list():
        statements.clear()
        event.listen(test_engine, "before_cursor_execute", _count)
        try:
            assert client.get("/api/leads?group=all", headers=headers).status_code == 200
        finally:
            event.remove(test_engine, "before_cursor_execute", _count)
        return len(statements)

    make_lead(owner=make_user())
    with_one = _statements_for_list()
    for _ in range(5):
        make_lead(owner=make_user())
    with_six = _statements_for_list()
    assert with_six == with_one


# ---------------------------------------------------------------------------
# Search inside the group (US1-11, FR-007)


def test_search_inside_the_group_in_its_order(client, headers, make_lead, clock):
    aiko = _make_at(
        make_lead, clock, _at(1), first_name="Aiko", last_name="Tanaka", company="Kobe Steel Works"
    )
    _make_at(make_lead, clock, _at(2), first_name="Ken", last_name="Mori", company="Osaka Foods")
    kobe_later = _make_at(
        make_lead, clock, _at(3), first_name="Yui", last_name="Abe", company="KOBE Port"
    )
    kobe_naf = _make_at(
        make_lead,
        clock,
        _at(4),
        last_name="Kato",
        company="Kobe Bank",
        stage="Not a fit",
        not_a_fit_reason="No need",
    )

    assert _ids(client.get("/api/leads?q=kobe", headers=headers)) == [aiko.id, kobe_later.id]
    assert _ids(client.get("/api/leads?q=tana", headers=headers)) == [aiko.id]
    assert _ids(client.get("/api/leads?q=  Aiko%20Tanaka ", headers=headers)) == [aiko.id]
    assert _ids(client.get("/api/leads?group=not_a_fit&q=kobe", headers=headers)) == [kobe_naf.id]
    assert _ids(client.get("/api/leads?group=all&q=KOBE", headers=headers)) == [
        kobe_naf.id,
        kobe_later.id,
        aiko.id,
    ]
    assert _ids(client.get("/api/leads?q=nothing-like-this", headers=headers)) == []
    # An empty or spaces-only search shows the whole group.
    whole_group = _ids(client.get("/api/leads", headers=headers))
    assert len(whole_group) == 3
    assert _ids(client.get("/api/leads?q=%20%20", headers=headers)) == whole_group


def test_search_by_last_name_without_first_name(client, headers, make_lead):
    lead = make_lead(first_name=None, last_name="Tanaka", company="X")
    assert _ids(client.get("/api/leads?q=tanaka", headers=headers)) == [lead.id]


def test_search_treats_percent_and_underscore_literally(client, headers, make_lead):
    make_lead(last_name="Plain", company="Kobe")
    special = make_lead(last_name="Mori", company="100% Foods_Co")
    assert _ids(client.get("/api/leads?q=%25", headers=headers)) == [special.id]
    assert _ids(client.get("/api/leads?q=_", headers=headers)) == [special.id]


# ---------------------------------------------------------------------------
# Delete (US4-1, US4-4)


@pytest.mark.parametrize(
    "fields", [{"stage": "Qualified"}, {"stage": "Not a fit", "not_a_fit_reason": "No need"}]
)
def test_delete_open_and_not_a_fit_leads(client, db, headers, make_lead, fields):
    lead_id = make_lead(**fields).id
    response = client.delete(f"/api/leads/{lead_id}", headers=headers)
    assert response.status_code == 204
    assert response.content == b""
    assert _saved(db, lead_id) is None
    assert client.get(f"/api/leads/{lead_id}", headers=headers).json() == NOT_FOUND
    assert client.get("/api/leads?group=all", headers=headers).json() == []
    # A second delete finds nothing.
    assert client.delete(f"/api/leads/{lead_id}", headers=headers).json() == NOT_FOUND


def test_delete_of_a_converted_lead_is_refused(client, db, headers, make_lead):
    lead = make_lead(stage="Converted", converted_at=_at(3))
    response = client.delete(f"/api/leads/{lead.id}", headers=headers)
    assert response.status_code == 409
    assert response.json() == LEAD_CONVERTED
    assert _saved(db, lead.id) is not None


# ---------------------------------------------------------------------------
# A converted Lead's page: who, when, and the three links (US2-13, US2-14, FR-022)


@pytest.fixture
def converted(make_user, make_account, make_contact, make_opportunity, make_lead):
    """A converted Lead with an Account, a Contact and an Opportunity, converted by Ken."""
    ken = make_user(full_name="Ken Mori")
    account = make_account(name="Kobe Steel Works")
    contact = make_contact(account=account, first_name="Aiko", last_name="Tanaka")
    opportunity = make_opportunity(account=account, name="Kobe renewal")
    lead = make_lead(
        stage="Converted",
        converted_at=_at(20, hour=2),
        converted_by_id=ken.id,
        converted_account_id=account.id,
        converted_contact_id=contact.id,
        converted_opportunity_id=opportunity.id,
    )
    return {
        "lead": lead,
        "ken": ken,
        "account": account,
        "contact": contact,
        "opportunity": opportunity,
    }


def test_converted_lead_shows_who_when_and_three_links(client, headers, converted):
    body = client.get(f"/api/leads/{converted['lead'].id}", headers=headers).json()
    assert (body["stage"], body["is_open"]) == ("Converted", False)
    assert body["converted_at"] == "2026-12-20T02:00:00Z"
    assert body["converted_by"] == {"id": converted["ken"].id, "full_name": "Ken Mori"}
    assert body["converted_account"] == {
        "available": True,
        "id": converted["account"].id,
        "name": "Kobe Steel Works",
    }
    assert body["converted_contact"] == {
        "available": True,
        "id": converted["contact"].id,
        "name": "Aiko Tanaka",
    }
    assert body["converted_opportunity"] == {
        "available": True,
        "id": converted["opportunity"].id,
        "name": "Kobe renewal",
    }


def test_contact_link_without_first_name_shows_last_name(
    client, headers, make_contact, make_lead
):
    contact = make_contact(first_name=None, last_name="Tanaka")
    lead = make_lead(stage="Converted", converted_at=_at(3), converted_contact_id=contact.id)
    body = client.get(f"/api/leads/{lead.id}", headers=headers).json()
    assert body["converted_contact"] == {"available": True, "id": contact.id, "name": "Tanaka"}


def test_empty_links_are_null(client, headers, make_account, make_lead):
    """Never created (or deleted later): the column is empty -> null ("—"). A converted Lead
    without converted_by shows null too."""
    account = make_account()
    lead = make_lead(stage="Converted", converted_at=_at(3), converted_account_id=account.id)
    body = client.get(f"/api/leads/{lead.id}", headers=headers).json()
    assert body["converted_account"]["available"] is True
    assert body["converted_contact"] is None
    assert body["converted_opportunity"] is None
    assert body["converted_by"] is None


@pytest.mark.parametrize(
    ("kind", "key"),
    [
        ("account", "converted_account"),
        ("contact", "converted_contact"),
        ("opportunity", "converted_opportunity"),
    ],
)
def test_hidden_link_is_exactly_available_false(client, headers, converted, hide, kind, key):
    """A linked record the user may not see: exactly {"available": false}: no id and no name
    key, not even as null (research.md §10). The raw JSON text is checked too."""
    hide(kind, ids=[converted[kind].id])
    response = client.get(f"/api/leads/{converted['lead'].id}", headers=headers)
    body = response.json()
    assert body[key] == {"available": False}
    assert set(body[key]) == {"available"}
    assert f'"{key}":{{"available":false}}' in response.text
    # The other two links are still shown.
    for other in {"converted_account", "converted_contact", "converted_opportunity"} - {key}:
        assert body[other]["available"] is True


def test_all_links_hidden(client, headers, converted, monkeypatch):
    """hide() hides one object type; here all three linked records are hidden at once."""
    hidden = {kind: converted[kind].id for kind in ("account", "contact", "opportunity")}

    def visible_records(user, obj_type, query):
        query = REAL_VISIBLE_RECORDS(user, obj_type, query)
        if obj_type in hidden:
            return query.where(ID_COLUMNS[obj_type].not_in([hidden[obj_type]]))
        return query

    monkeypatch.setattr(permissions, "visible_records", visible_records)
    body = client.get(f"/api/leads/{converted['lead'].id}", headers=headers).json()
    for key in ("converted_account", "converted_contact", "converted_opportunity"):
        assert body[key] == {"available": False}


def test_one_visible_records_query_per_link_kind(client, headers, converted, spy):
    spy.clear()
    assert client.get(f"/api/leads/{converted['lead'].id}", headers=headers).status_code == 200
    for kind in ("account", "contact", "opportunity"):
        assert spy.count(("visible_records", None, kind)) == 1, spy


def test_lead_not_converted_has_null_links_and_no_link_query(
    client, headers, make_account, make_lead, spy
):
    """Not converted -> the four converted_* are null and no link is looked up, even if a
    column holds a value (only Convert sets them; the fixture can write anything)."""
    account = make_account()
    lead = make_lead(stage="Qualified", converted_account_id=account.id)
    spy.clear()
    body = client.get(f"/api/leads/{lead.id}", headers=headers).json()
    for name, value in NOT_CONVERTED_PARTS.items():
        assert body[name] == value
    for kind in ("account", "contact", "opportunity"):
        assert ("visible_records", None, kind) not in spy


# ---------------------------------------------------------------------------
# Deletes of linked records are never blocked by a converted Lead (US2-15, research.md §1)


@pytest.mark.parametrize("hide_lead", [False, True], ids=["lead-visible", "lead-hidden"])
@pytest.mark.parametrize(
    ("kind", "path", "column"),
    [
        ("contact", "/api/contacts/{id}", "converted_contact_id"),
        ("opportunity", "/api/opportunities/{id}", "converted_opportunity_id"),
    ],
)
def test_linked_contact_or_opportunity_can_be_deleted(
    client, db, headers, converted, hide, hide_lead, kind, path, column
):
    if hide_lead:
        hide("lead")
    record = converted[kind]
    response = client.delete(path.format(id=record.id), headers=headers)
    assert response.status_code == 204, response.text
    lead = _saved(db, converted["lead"].id)
    assert getattr(lead, column) is None
    assert lead.stage == "Converted"


@pytest.mark.parametrize("hide_lead", [False, True], ids=["lead-visible", "lead-hidden"])
def test_linked_account_can_be_deleted(
    client, db, headers, make_account, make_lead, hide, hide_lead
):
    account = make_account()
    lead = make_lead(stage="Converted", converted_at=_at(3), converted_account_id=account.id)
    if hide_lead:
        hide("lead")
    response = client.delete(f"/api/accounts/{account.id}", headers=headers)
    assert response.status_code == 204, response.text
    saved = _saved(db, lead.id)
    assert saved.converted_account_id is None
    assert saved.stage == "Converted"


def test_page_shows_dash_after_the_linked_records_are_deleted(client, headers, converted):
    assert client.delete(
        f"/api/opportunities/{converted['opportunity'].id}", headers=headers
    ).status_code == 204
    assert client.delete(
        f"/api/contacts/{converted['contact'].id}", headers=headers
    ).status_code == 204
    assert client.delete(
        f"/api/accounts/{converted['account'].id}", headers=headers
    ).status_code == 204
    body = client.get(f"/api/leads/{converted['lead'].id}", headers=headers).json()
    assert body["converted_account"] is None
    assert body["converted_contact"] is None
    assert body["converted_opportunity"] is None
    assert body["stage"] == "Converted"
    # Still in the Converted group.
    assert _ids(client.get("/api/leads?group=converted", headers=headers)) == [
        converted["lead"].id
    ]


def test_account_with_an_opportunity_is_still_refused_and_the_link_stays(
    client, db, headers, converted
):
    account_id = converted["account"].id
    response = client.delete(f"/api/accounts/{account_id}", headers=headers)
    assert response.status_code == 409
    assert response.json() == ACCOUNT_HAS_OPPORTUNITIES
    assert _saved(db, converted["lead"].id).converted_account_id == account_id
    body = client.get(f"/api/leads/{converted['lead'].id}", headers=headers).json()
    assert body["converted_account"]["id"] == account_id


def test_contact_moved_to_another_account_still_shows_as_a_link(
    client, headers, converted, make_account
):
    other = make_account(name="Osaka Foods")
    response = client.patch(
        f"/api/contacts/{converted['contact'].id}",
        json={"account_id": other.id},
        headers=headers,
    )
    assert response.status_code == 200
    body = client.get(f"/api/leads/{converted['lead'].id}", headers=headers).json()
    assert body["converted_contact"] == {
        "available": True,
        "id": converted["contact"].id,
        "name": "Aiko Tanaka",
    }
