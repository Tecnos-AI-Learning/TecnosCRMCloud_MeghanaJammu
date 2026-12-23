"""Opportunities (003). Phase 1 (T017): the model's Account foreign key. Phase 2 (T018) adds
create, read, edit, list, search, delete and owner tests."""

from datetime import date
from decimal import Decimal

from app.models import Base, Opportunity
from app.models.opportunity import ACCOUNT_FK_NAME


def test_account_foreign_key_is_named_and_restricts_delete():
    """research.md §10, FR-015: the Account delete recognises the database's refusal by
    this name, so the model (used by create_all in the tests) and migration 0003 must give
    the foreign key exactly this name, with ON DELETE RESTRICT."""
    table = Base.metadata.tables["opportunities"]
    (fk,) = table.c.account_id.foreign_keys
    assert fk.constraint.name == ACCOUNT_FK_NAME == "fk_opportunities_account_id_accounts"
    assert fk.ondelete == "RESTRICT"
    assert fk.column.table.name == "accounts"
    assert table.c.account_id.nullable is False


def test_make_opportunity_saves_values_exactly_as_given(db, make_opportunity, make_account):
    """The T010 fixture: defaults, and a Won one with a closed date made directly."""
    plain = make_opportunity()
    assert plain.stage == "New"
    assert plain.expected_close_date == date(2027, 1, 20)
    assert plain.currency_code == "JPY"
    assert plain.amount is None
    assert plain.closed_date is None

    account = make_account()
    won = make_opportunity(
        account=account, stage="Won", amount=1200000, closed_date=date(2026, 12, 1)
    )
    db.rollback()  # new snapshot: MySQL REPEATABLE READ
    saved = db.get(Opportunity, won.id)
    assert saved.account_id == account.id
    assert (saved.stage, saved.amount, saved.closed_date) == (
        "Won",
        Decimal("1200000.00"),
        date(2026, 12, 1),
    )
