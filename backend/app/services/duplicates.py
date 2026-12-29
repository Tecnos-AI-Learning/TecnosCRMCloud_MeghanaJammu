"""The duplicate comparison (specs/004-leads research.md §7; spec FR-012, FR-013, FR-026, FR-027,
Edge Cases). Phase 4 (T045, correction H): the Account and the Contact comparison, used by the
Convert page (42, 43). Phase 5 (T058) adds the Lead comparison and the warning on the three
create forms (check_account, check_contact, check_lead).

How (research.md §7): read ONLY the needed columns of the records the user may see (through
permissions.visible_records), compare in Python with app/matching.py (one comparison for the
whole app, never the database collation), then load the shown details only for the matches,
in one query each. Records the user may not see are never read here; a Contact's Account is
shown only when the user may see it.

Rules:
- Account: the same name.
- Contact: the same email; or the same first and last name in the same Account (a new
  Contact without an Account: email only). An empty first name matches only an empty one.
- Lead: open Leads only; the same email, or the same first name, last name and company.
Empty values never match (matching.same).
"""

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app import matching, permissions
from app.errors import (
    POSSIBLE_DUPLICATE_ACCOUNT_MESSAGE,
    POSSIBLE_DUPLICATE_CODE,
    POSSIBLE_DUPLICATE_CONTACT_MESSAGE,
    POSSIBLE_DUPLICATE_LEAD_MESSAGE,
    AppError,
)
from app.models.account import Account
from app.models.contact import Contact
from app.models.lead import OPEN_STAGES, Lead
from app.models.user import User
from app.schemas.choices import AccountChoice, OwnerChoice
from app.schemas.fields import is_id
from app.schemas.lead import AccountMatch, ContactMatch, LeadMatch


# ---------------------------------------------------------------------------
# Accounts


def account_matches(db: Session, user: User, name) -> list[AccountMatch]:
    """The visible Accounts with the same name, by name then id, each with its city and owner
    (FR-012). Empty for an empty name."""
    if not matching.match_key(name):
        return []
    query = permissions.visible_records(user, "account", select(Account.id, Account.name))
    ids = {row.id for row in db.execute(query) if matching.same(row.name, name)}
    if not ids:
        return []
    details = permissions.visible_records(
        user, "account", select(Account).where(Account.id.in_(ids))
    )
    details = details.options(joinedload(Account.owner)).order_by(Account.name, Account.id)
    return [
        AccountMatch(
            id=account.id,
            name=account.name,
            city=account.city,
            owner=OwnerChoice.model_validate(account.owner),
        )
        for account in db.scalars(details)
    ]


# ---------------------------------------------------------------------------
# Contacts

# The columns the Contact comparison reads (research.md §7).
_CONTACT_COLUMNS = (
    Contact.id,
    Contact.first_name,
    Contact.last_name,
    Contact.email,
    Contact.account_id,
)


def _same_first_name(a, b) -> bool:
    """An empty first name matches only an empty one (spec Edge Cases)."""
    if not matching.match_key(a) and not matching.match_key(b):
        return True
    return matching.same(a, b)


def is_contact_match(row, *, first_name, last_name, email, account_id: int | None) -> bool:
    """Does this Contact (a row with first_name, last_name, email, account_id) match a person
    with these values who is (or will be) in `account_id` (None: no Account)?
    - the same email; or
    - with an Account: the same first and last name, and the row is in that same Account."""
    if matching.same(row.email, email):
        return True
    if account_id is None or row.account_id != account_id:
        return False
    return matching.same(row.last_name, last_name) and _same_first_name(
        row.first_name, first_name
    )


def visible_account_names(db: Session, user: User, account_ids: set[int]) -> dict[int, str]:
    """{id: name} of the given Accounts that the user may see, in ONE query. A number that cannot
    be an id is left out, as an unknown one (005 FR-038)."""
    account_ids = {id_ for id_ in account_ids if is_id(id_)}
    if not account_ids:
        return {}
    query = permissions.visible_records(
        user, "account", select(Account.id, Account.name).where(Account.id.in_(account_ids))
    )
    return {row.id: row.name for row in db.execute(query)}


def contact_rows(db: Session, user: User, account_id: int | None = None) -> list:
    """The comparison columns of the visible Contacts, by last name, first name, id; only
    those of one Account when `account_id` is given."""
    query = permissions.visible_records(user, "contact", select(*_CONTACT_COLUMNS))
    if account_id is not None:
        query = query.where(Contact.account_id == account_id)
    query = query.order_by(Contact.last_name, Contact.first_name, Contact.id)
    return list(db.execute(query))


def contact_matches(
    db: Session, user: User, *, first_name, last_name, email, account_id: int | None
) -> list[ContactMatch]:
    """The visible Contacts that match (is_contact_match), by last name, first name, id. Each
    match carries its Account only when the user may see it (FR-013, FR-027): the Account
    names come from visible_records in ONE query."""
    rows = [
        row
        for row in contact_rows(db, user)
        if is_contact_match(
            row,
            first_name=first_name,
            last_name=last_name,
            email=email,
            account_id=account_id,
        )
    ]
    names = visible_account_names(
        db, user, {row.account_id for row in rows if row.account_id is not None}
    )
    return [
        ContactMatch(
            id=row.id,
            first_name=row.first_name,
            last_name=row.last_name,
            email=row.email,
            account=(
                AccountChoice(id=row.account_id, name=names[row.account_id])
                if row.account_id in names
                else None
            ),
        )
        for row in rows
    ]


# ---------------------------------------------------------------------------
# Leads (phase 5, T058)

# The columns the Lead comparison reads (research.md §7); they are also all it shows.
_LEAD_COLUMNS = (Lead.id, Lead.first_name, Lead.last_name, Lead.company, Lead.email)


def is_lead_match(row, *, first_name, last_name, company, email) -> bool:
    """Does this open Lead match a new Lead with these values?
    - the same email; or
    - the same first name, last name and company (an empty first name matches only an
      empty one)."""
    if matching.same(row.email, email):
        return True
    return (
        matching.same(row.last_name, last_name)
        and matching.same(row.company, company)
        and _same_first_name(row.first_name, first_name)
    )


def lead_matches(db: Session, user: User, *, first_name, last_name, company, email) -> list[LeadMatch]:
    """The visible OPEN Leads that match (is_lead_match), by last name, first name, id. Not a
    fit and converted Leads are never matched; hidden Leads are never read."""
    query = permissions.visible_records(user, "lead", select(*_LEAD_COLUMNS))
    query = query.where(Lead.stage.in_(OPEN_STAGES)).order_by(
        Lead.last_name, Lead.first_name, Lead.id
    )
    return [
        LeadMatch(
            id=row.id,
            first_name=row.first_name,
            last_name=row.last_name,
            company=row.company,
            email=row.email,
        )
        for row in db.execute(query)
        if is_lead_match(
            row, first_name=first_name, last_name=last_name, company=company, email=email
        )
    ]


# ---------------------------------------------------------------------------
# The warning on the create forms (11, 16, 36; research.md §8; phase 5, T058, T059)
#
# Each check_* is called by its create service only AFTER require(create) and the other 422
# rules, and only without save_anyway (contracts/api.md "Order of checks" step 7). The values
# are the cleaned ones of the request model (trimmed, half-width), never the raw body.


def possible_duplicate(message: str, records: list, hidden_account: bool = False) -> AppError:
    """409 possible_duplicate with the `matches` part: only visible matches in `records`;
    `hidden_account` true only for an Account create (FR-027, FR-028)."""
    return AppError(
        409,
        POSSIBLE_DUPLICATE_CODE,
        message,
        matches={
            "records": [record.model_dump(mode="json") for record in records],
            "hidden_account": hidden_account,
        },
    )


def check_account(db: Session, user: User, name) -> None:
    """Account create (11): visible same-name Accounts, and the yes / no of
    permissions.hidden_account_named. Only a hidden one: `records` empty, hidden_account
    true."""
    records = account_matches(db, user, name)
    hidden = permissions.hidden_account_named(db, user, name)
    if records or hidden:
        raise possible_duplicate(POSSIBLE_DUPLICATE_ACCOUNT_MESSAGE, records, hidden)


def check_contact(db: Session, user: User, *, first_name, last_name, email, account_id) -> None:
    """Contact create (16): visible matching Contacts; hidden Contacts are never mentioned."""
    records = contact_matches(
        db, user, first_name=first_name, last_name=last_name, email=email, account_id=account_id
    )
    if records:
        raise possible_duplicate(POSSIBLE_DUPLICATE_CONTACT_MESSAGE, records)


def check_lead(db: Session, user: User, *, first_name, last_name, company, email) -> None:
    """Lead create (36): visible matching open Leads; hidden Leads are never mentioned."""
    records = lead_matches(
        db, user, first_name=first_name, last_name=last_name, company=company, email=email
    )
    if records:
        raise possible_duplicate(POSSIBLE_DUPLICATE_LEAD_MESSAGE, records)
