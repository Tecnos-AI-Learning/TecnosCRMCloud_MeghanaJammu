"""Lead Convert: the Convert page's data (42), its Contact part (43) and the conversion (44)
(specs/004-leads: spec US2, US6-5, US6-7, FR-011..FR-018, FR-023, FR-028; contracts/api.md
endpoints 42-44, "Order of checks"; research.md §4, §5, §6). Phase 4 (T048).

Every decision about who may do what is asked of the central module (app/permissions.py)
through `permissions.<function>`, never decided here.

42 and 43 (research.md §6): the Lead through visible_records (404), then require(edit) on the
Lead (403, correction D), then its state (409). Nothing about Accounts or Contacts is read
before that. Every list goes through visible_records; a Contact's Account is shown only when
the user may see it. 43 with an unknown or hidden account_id gives exactly the same answer as
without it (correction E).

44 (research.md §4, §5): ONE transaction and ONE commit at the end.
- Order of checks: the simple field rules of the body (422, LeadConvert, before this code
  runs), the Lead (404), edit on the Lead (403), create for each new kind (403), the state
  (409), the chosen Account and Contact (422, both reported together; a chosen Contact is always
  refused when the Account is not found, research.md §4), then the writes. All
  permissions are checked before anything is written.
- Lock order (005 research.md §4): the Lead (FOR UPDATE) and its owner, the existing Account and
  its owner, the existing Contact and its owner. Only the Lead's own row is locked FOR UPDATE, the
  others are shared: Convert never changes them (FR-016), and the shared lock keeps the Account and
  the Contact from being deleted or moved until the commit. All come fresh from
  services/record_access.py, which first reads without a lock, so a hidden Lead, Account or
  Contact is never locked and never waited for (005 FR-036).
- The new records copy the Lead's values from the locked row as they are, with no second
  field check (correction G). They belong to the Lead's owner, or to the converting user when that
  owner may not create such records: inactive, or a CEO (FR-017, 005 FR-032).
- The answer is built before the commit, while everything is still locked (005 research.md §3).
- Any failure, also in the commit, rolls back: nothing is saved (FR-018). Only MySQL 1213
  (deadlock) and 1205 (lock wait timeout), at any statement or in the commit, become
  409 convert_try_again; every other database error stays a 500. No automatic retry.
"""

from sqlalchemy import select
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from app import clock, matching, permissions
from app.db_errors import is_lock_conflict
from app.errors import (
    CONVERT_TRY_AGAIN,
    LEAD_ALREADY_CONVERTED,
    LEAD_REOPEN_BEFORE_CONVERT,
    VALIDATION_ERROR,
    AppError,
)
from app.models.account import Account
from app.models.lead import CONVERTED, NOT_A_FIT, Lead
from app.models.user import User
from app.schemas import fields
from app.schemas.choices import AccountChoice
from app.schemas.lead import (
    CONTACT_FROM_LIST_MESSAGE,
    ContactOfAccount,
    ContactPart,
    ConvertData,
    LeadConvert,
    LeadOut,
)
from app.services import (
    account_service,
    contact_service,
    duplicates,
    lead_service,
    opportunity_service,
    record_access,
)

# The stage of an Opportunity made by Convert (FR-014).
NEW_OPPORTUNITY_STAGE = "New"


def _check_convertible(lead: Lead) -> None:
    """The state rules of Convert (research.md §3): converted -> lead_already_converted;
    Not a fit -> lead_reopen_before_convert."""
    if lead.stage == CONVERTED:
        raise AppError(409, *LEAD_ALREADY_CONVERTED)
    if lead.stage == NOT_A_FIT:
        raise AppError(409, *LEAD_REOPEN_BEFORE_CONVERT)


def _lead_for_the_page(db: Session, user: User, lead_id: int) -> Lead:
    """42 and 43: visible_records (404), require(edit) (403), the state (409)."""
    lead = lead_service.get_lead(db, user, lead_id, "edit")
    _check_convertible(lead)
    return lead


# ---------------------------------------------------------------------------
# 42 and 43: the Convert page's data


def convert_data(db: Session, user: User, lead_id: int) -> ConvertData:
    """42: the Lead; the visible Accounts whose name matches its company (name, city, owner);
    every visible Account by name (for "Use existing"); and whether a same-name Account exists
    that the user may not see (yes / no only, FR-028)."""
    lead = _lead_for_the_page(db, user, lead_id)
    matches = duplicates.account_matches(db, user, lead.company)
    query = permissions.visible_records(user, "account", select(Account.id, Account.name))
    accounts = [
        AccountChoice(id=row.id, name=row.name)
        for row in db.execute(query.order_by(Account.name, Account.id))
    ]
    hidden = permissions.hidden_account_named(db, user, lead.company)
    return ConvertData(
        lead=lead_service.to_out(db, user, lead),
        account_matches=matches,
        accounts=accounts,
        hidden_account=hidden,
    )


def contact_part(db: Session, user: User, lead_id: int, account_id: int | None) -> ContactPart:
    """43: for a chosen existing Account that the user may see, all its visible Contacts,
    matches first (same email, or same full name), then by last name, first name, id; and
    `email_elsewhere`: the visible Contacts with the Lead's email that are not in that
    Account, each with its Account only when visible. Without account_id, or with an unknown
    or hidden one (exactly the same answer): `contacts` empty and `email_elsewhere` with every
    visible Contact with the Lead's email (research.md §6, correction E)."""
    lead = _lead_for_the_page(db, user, lead_id)
    chosen = None
    if account_id is not None and duplicates.visible_account_names(db, user, {account_id}):
        chosen = account_id

    contacts: list[ContactOfAccount] = []
    if chosen is not None:
        for row in duplicates.contact_rows(db, user, chosen):
            is_match = duplicates.is_contact_match(
                row,
                first_name=lead.first_name,
                last_name=lead.last_name,
                email=lead.email,
                account_id=chosen,
            )
            contacts.append(
                ContactOfAccount(
                    id=row.id,
                    first_name=row.first_name,
                    last_name=row.last_name,
                    email=row.email,
                    is_match=is_match,
                )
            )
        contacts.sort(key=lambda c: not c.is_match)  # stable: matches first, order kept

    elsewhere = []
    if matching.match_key(lead.email):
        in_chosen = {c.id for c in contacts}
        elsewhere = [
            match
            for match in duplicates.contact_matches(
                db,
                user,
                first_name=lead.first_name,
                last_name=lead.last_name,
                email=lead.email,
                account_id=None,  # email only
            )
            if match.id not in in_chosen
        ]
    return ContactPart(contacts=contacts, email_elsewhere=elsewhere)


# ---------------------------------------------------------------------------
# 44: the conversion


def _chosen(db: Session, user: User, kind: str, record_id: int):
    """An existing Account or Contact: the latest committed row, with a shared lock, so it cannot be
    deleted or moved until the commit. None when it is gone or hidden; a hidden one is never locked
    (005 FR-036). The caller makes a 422 of it, so the 404 of the helper is not the answer here."""
    try:
        return record_access.get_locked(db, user, kind, record_id, "read", shared=True)
    except AppError:
        return None


def _mark_converted(db: Session, lead: Lead, user: User, account, contact, opportunity) -> None:
    """The Lead's update (FR-015): stage Converted, who and when, the three links. Its other
    fields, also the source and the description, do not change."""
    lead.stage = CONVERTED
    lead.converted_at = clock.utcnow()
    lead.converted_by_id = user.id
    lead.converted_account_id = account.id
    lead.converted_contact_id = contact.id
    lead.converted_opportunity_id = opportunity.id if opportunity is not None else None
    db.flush()


def _convert(db: Session, user: User, lead_id: int, data: LeadConvert) -> Lead:
    """Every check and every write of 44, without the commit (see the module text)."""
    lead = lead_service.get_locked(db, user, lead_id, "edit")  # 404, 403 (edit); also its owner

    new_account = data.account_choice == "new"
    new_contact = data.contact_choice == "new"
    new_kinds = [
        kind
        for kind, is_new in (
            ("account", new_account),
            ("contact", new_contact),
            ("opportunity", data.opportunity is not None),
        )
        if is_new
    ]
    for kind in new_kinds:
        permissions.require(user, "create", kind)

    _check_convertible(lead)  # 409

    errors: dict[str, str] = {}
    account = contact = None
    if not new_account:
        account = _chosen(db, user, "account", data.account_id)
        if account is None:
            errors["account_id"] = fields.ACCOUNT_CHOICE_MESSAGE
    if not new_contact:  # only with an existing Account (LeadConvert)
        # Always refused when the Account was not found, and then not even read: the answer for a
        # hidden Account is the same as for an unknown one, and neither the answer nor a wait
        # shows which Contacts belong to it (S1).
        if account is not None:
            contact = _chosen(db, user, "contact", data.contact_id)
        if contact is None or contact.account_id != data.account_id:
            errors["contact_id"] = CONTACT_FROM_LIST_MESSAGE
    if errors:
        raise AppError(422, *VALIDATION_ERROR, fields=errors)

    # get_locked has locked the Lead's owner and read them fresh: their role and "active" are the
    # latest values, and cannot change before the commit.
    owner_id = lead.owner_id if permissions.may_own_new(lead.owner, new_kinds) else user.id

    if new_account:
        account = account_service.add_account(db, {"name": lead.company}, owner_id)
    if new_contact:
        contact = contact_service.add_contact(
            db,
            {
                "first_name": lead.first_name,
                "last_name": lead.last_name,
                "job_title": lead.job_title,
                "email": lead.email,
                "phone": lead.phone,
                "account_id": account.id,
            },
            owner_id,
        )
    opportunity = None
    if data.opportunity is not None:
        opportunity = opportunity_service.add_opportunity(
            db,
            name=data.opportunity.name,
            account_id=account.id,
            stage=NEW_OPPORTUNITY_STAGE,
            amount=data.opportunity.amount,
            expected_close_date=data.opportunity.expected_close_date,
            description=lead.description,
            owner_id=owner_id,
        )
    _mark_converted(db, lead, user, account, contact, opportunity)
    return lead


def convert(db: Session, user: User, lead_id: int, data: LeadConvert) -> LeadOut:
    """44: all or nothing (FR-018). Any exception, also from the answer or the commit, rolls back."""
    try:
        answer = lead_service.to_out(db, user, _convert(db, user, lead_id, data))
        db.commit()
    except DBAPIError as exc:
        db.rollback()
        if is_lock_conflict(exc):
            raise AppError(409, *CONVERT_TRY_AGAIN) from None
        raise
    except BaseException:
        db.rollback()
        raise
    return answer
