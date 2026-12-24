"""Leads (specs/004-leads). Phase 1 (T014): the model's foreign keys and indexes, checked on
Base.metadata (migration 0005 is compared with the model by `alembic check`). Phase 2 adds
the list, page, create, edit and delete tests (T019).
"""

from app.models import Base
from app.models.lead import (
    CONVERTED_ACCOUNT_FK_NAME,
    CONVERTED_CONTACT_FK_NAME,
    CONVERTED_OPPORTUNITY_FK_NAME,
)

LEADS = Base.metadata.tables["leads"]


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
