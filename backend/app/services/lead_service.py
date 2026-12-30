"""Leads: list in groups, search, one record, create, edit, delete (specs/004-leads: spec US1,
US2-13, US2-14, US3-4, US3-5, US4, US6; FR-001..FR-007, FR-019, FR-021, FR-022, FR-024,
FR-029, FR-030; contracts/api.md endpoints 35-39; research.md §2, §3, §10). Phase 2 (T016).

Every decision about who may do what is asked of the central module (app/permissions.py)
through `permissions.<function>`, never decided here:
- list: require(read) and visible_records BEFORE the group, the search and the sorting;
- one record: services/record_access.py. 404 not_found when it is hidden, then 403; for a change
  the record is locked and both are asked again with fresh data (005 FR-036);
- create: require(create); the owner is always the caller.

Every change of an existing Lead (edit and delete here; Not a fit and Reopen in
services/lead_stages.py; Convert in services/lead_convert.py) starts with get_locked()
(research.md §3). Since 005 (its research.md §3 to §5): a first read without a lock, so a hidden
Lead is never waited for; then the row FOR UPDATE and its owner, both fresh. For every save here
and in the two other files the answer is built after the flush and before the commit. MySQL 1213 or
1205 is 409 try_again (Convert: its own code convert_try_again).

The three links of a converted Lead come from visible_records, ONE query per kind, and only
for a converted Lead (research.md §10): null ("—"), {"available": false} ("Not available") or
{"available": true, "id", "name"} (a link).
"""

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app import permissions
from app.db_errors import try_again_on_lock_conflict
from app.errors import (
    LEAD_CONVERTED,
    LEAD_NOT_A_FIT,
    LEAD_REOPENED_BY_SOMEONE_ELSE,
    VALIDATION_ERROR,
    AppError,
)
from app.models.account import Account
from app.models.contact import Contact
from app.models.lead import CONVERTED, GROUPS, NEW, NOT_A_FIT, OPEN_STAGES, Lead
from app.models.opportunity import Opportunity
from app.models.user import User
from app.schemas import fields
from app.schemas.choices import OwnerChoice, RecordOwner
from app.schemas.lead import (
    LeadCreate,
    LeadOut,
    LeadSummary,
    LeadUpdate,
    LinkHidden,
    LinkShown,
)
from app.services import duplicates, owners, record_access
from app.services.search import person_name_contains

# The fields of a Lead that an edit copies as they were sent (the stage, owner, reason and
# note have their own rules below).
_PLAIN_FIELDS = (
    "first_name",
    "last_name",
    "company",
    "job_title",
    "email",
    "phone",
    "source",
    "description",
)


# ---------------------------------------------------------------------------
# Answers


def is_open(stage: str) -> bool:
    return stage in OPEN_STAGES


def _person_name(first_name: str | None, last_name: str) -> str:
    """"First Last", or only the last name without a first name (spec: a Lead's name follows
    the Contact rule of 002; frontend contactName.js)."""
    return f"{first_name} {last_name}" if first_name else last_name


def _link(db: Session, user: User, object_type: str, model, record_id: int | None, name_of):
    """One link of a converted Lead: None when the column is empty (never created, or deleted
    later), LinkHidden when visible_records does not return the record, else LinkShown with
    its name. ONE visible_records query, and none at all for an empty column."""
    if record_id is None:
        return None
    query = permissions.visible_records(
        user, object_type, select(model).where(model.id == record_id)
    )
    record = db.scalar(query)
    if record is None:
        return LinkHidden(available=False)
    return LinkShown(available=True, id=record.id, name=name_of(record))


def to_out(db: Session, user: User, lead: Lead) -> LeadOut:
    """The answer for one Lead (36 to 38, 40, 41, 44)."""
    converted = lead.stage == CONVERTED
    converted_by = None
    account = contact = opportunity = None
    if converted:
        if lead.converted_by_id is not None:
            # The user who converted it is shown by name only, as the owner (FR-004, FR-015).
            converted_by = OwnerChoice.model_validate(db.get(User, lead.converted_by_id))
        account = _link(
            db, user, "account", Account, lead.converted_account_id, lambda a: a.name
        )
        contact = _link(
            db,
            user,
            "contact",
            Contact,
            lead.converted_contact_id,
            lambda c: _person_name(c.first_name, c.last_name),
        )
        opportunity = _link(
            db, user, "opportunity", Opportunity, lead.converted_opportunity_id, lambda o: o.name
        )
    return LeadOut(
        id=lead.id,
        first_name=lead.first_name,
        last_name=lead.last_name,
        company=lead.company,
        job_title=lead.job_title,
        email=lead.email,
        phone=lead.phone,
        source=lead.source,
        description=lead.description,
        stage=lead.stage,
        is_open=is_open(lead.stage),
        not_a_fit_reason=lead.not_a_fit_reason,
        not_a_fit_note=lead.not_a_fit_note,
        owner=RecordOwner.model_validate(lead.owner),
        allowed=permissions.allowed(user, "lead", lead),
        created_at=lead.created_at,
        updated_at=lead.updated_at,
        converted_at=lead.converted_at if converted else None,
        converted_by=converted_by,
        converted_account=account,
        converted_contact=contact,
        converted_opportunity=opportunity,
    )


def to_summary(lead: Lead) -> LeadSummary:
    return LeadSummary(
        id=lead.id,
        first_name=lead.first_name,
        last_name=lead.last_name,
        company=lead.company,
        stage=lead.stage,
        email=lead.email,
        phone=lead.phone,
        owner=OwnerChoice.model_validate(lead.owner),
        not_a_fit_reason=lead.not_a_fit_reason,
        created_at=lead.created_at,
        converted_at=lead.converted_at,
    )


# ---------------------------------------------------------------------------
# Errors


def _field_error(fields_: dict[str, str]) -> AppError:
    return AppError(422, *VALIDATION_ERROR, fields=fields_)


def _email_or_phone_errors(email: str | None, phone: str | None) -> dict[str, str]:
    """"Enter an email or a phone number." next to BOTH fields when both are empty (FR-001;
    research.md §2). The values are already trimmed by the field rules (empty -> None)."""
    if email is None and phone is None:
        return {
            "email": fields.EMAIL_OR_PHONE_MESSAGE,
            "phone": fields.EMAIL_OR_PHONE_MESSAGE,
        }
    return {}


# ---------------------------------------------------------------------------
# Reading


def list_leads(
    db: Session, user: User, group: str = "open", q: str | None = None
) -> list[LeadSummary]:
    """The Leads of one group that the user may see (US1-10, US1-11, FR-006, FR-007):
    - open: New, Contacted, Qualified, oldest first by created time;
    - not_a_fit: newest first by created time; converted: newest first by converted time;
    - all: newest first by created time.
    Ties: last name, first name, then id (data-model.md "GROUPS"). ?q= keeps only Leads whose
    first name, last name, "First Last", "Last First" or company contains the text, inside the
    group and in its order; the names also with a full-width space between them, the company only
    with the text as typed (015 FR-014a). An unknown group -> 422 field `group` (a simple field
    rule, checked first, as 003's board view; API only, research.md §2)."""
    if group not in GROUPS:
        raise _field_error({"group": fields.LEAD_GROUP_MESSAGE})
    permissions.require(user, "read", "lead")
    query = permissions.visible_records(user, "lead", select(Lead))

    ties = (Lead.last_name, Lead.first_name, Lead.id)
    if group == "open":
        query = query.where(Lead.stage.in_(OPEN_STAGES)).order_by(Lead.created_at, *ties)
    elif group == "not_a_fit":
        query = query.where(Lead.stage == NOT_A_FIT).order_by(Lead.created_at.desc(), *ties)
    elif group == "converted":
        query = query.where(Lead.stage == CONVERTED).order_by(Lead.converted_at.desc(), *ties)
    else:  # all
        query = query.order_by(Lead.created_at.desc(), *ties)

    condition = person_name_contains(
        Lead.first_name, Lead.last_name, q, other_columns=[Lead.company]
    )
    if condition is not None:
        query = query.where(condition)
    # The owner comes with the list: no query per row.
    leads = db.scalars(query.options(joinedload(Lead.owner))).all()
    return [to_summary(lead) for lead in leads]


def get_lead(db: Session, user: User, lead_id: int, action: str) -> Lead:
    """One Lead, for reading: 404 when the user may not see it (or it does not exist), then
    require(action) -> 403 (contracts/api.md "Order of checks")."""
    return record_access.find(db, user, "lead", lead_id, action)


def get_locked(db: Session, user: User, lead_id: int, action: str) -> Lead:
    """One Lead, for a change (38 to 41, and Convert): locked and fresh, never waiting for a
    hidden one."""
    return record_access.get_locked(db, user, "lead", lead_id, action)


# ---------------------------------------------------------------------------
# Changes


def create_lead(db: Session, user: User, data: LeadCreate) -> LeadOut:
    """A new Lead in stage New, owned by the caller (US1-1, US1-2, US6-1, FR-001). The simple
    field rules are already checked by the request model; here, after require(create): an
    email or a phone number (contracts/api.md "Order of checks" step 6); then, phase 5 (T059),
    the duplicate check (step 7, 409 possible_duplicate), skipped with save_anyway. The row is
    built field by field, so save_anyway is never stored.
    005 (FR-049): the answer is built before the commit, as for an edit; 409 try_again."""
    with try_again_on_lock_conflict(db):
        permissions.require(user, "create", "lead")
        errors = _email_or_phone_errors(data.email, data.phone)
        if errors:
            raise _field_error(errors)
        if not data.save_anyway:
            duplicates.check_lead(
                db,
                user,
                first_name=data.first_name,
                last_name=data.last_name,
                company=data.company,
                email=data.email,
            )

        lead = Lead(
            first_name=data.first_name,
            last_name=data.last_name,
            company=data.company,
            job_title=data.job_title,
            email=data.email,
            phone=data.phone,
            source=data.source,
            description=data.description,
            stage=NEW,
            owner_id=user.id,
        )
        db.add(lead)
        db.flush()
        answer = to_out(db, user, lead)
        db.commit()
    return answer


def _check_state(lead: Lead, data: LeadUpdate, sent: set[str]) -> None:
    """The FR-019 rules for an edit, against the row read under the lock: only the stage the
    form was opened with and the stage now are compared, in this order (research.md §3,
    2026-12-24):
    1. now Converted -> lead_converted;
    2. now Not a fit and opened_stage is not "Not a fit", or stage was sent -> lead_not_a_fit;
    3. now open and opened_stage is not an open stage -> lead_reopened_by_someone_else.
    opened_stage "Converted" (API only) is covered by 2 and 3."""
    opened, now = data.opened_stage, lead.stage
    if now == CONVERTED:
        raise AppError(409, *LEAD_CONVERTED)
    if now == NOT_A_FIT:
        if opened != NOT_A_FIT or "stage" in sent:
            raise AppError(409, *LEAD_NOT_A_FIT)
    elif opened not in OPEN_STAGES:
        raise AppError(409, *LEAD_REOPENED_BY_SOMEONE_ELSE)


def update_lead(db: Session, user: User, lead_id: int, data: LeadUpdate) -> LeadOut:
    """Change only the fields sent (US1-3..US1-8, US3-4, US3-5, US6-2, FR-005, FR-019).
    Order: locked read (404, 403), the right to change the owner (403, 005), state (409), then
    the rules on the values AFTER the edit (the value sent, or the saved one when the field was
    not sent), all 422 reported together: email or phone; for a Not a fit Lead its reason and
    note; the new owner.
    For any other Lead, not_a_fit_reason and not_a_fit_note are ignored.

    005 (FR-036, FR-049): the answer is built after the flush and before the commit."""
    with try_again_on_lock_conflict(db):
        lead = get_locked(db, user, lead_id, "edit")
        sent = set(data.model_fields_set)
        owners.require_change_owner(user, "lead", lead, data.owner_id)
        _check_state(lead, data, sent)

        def after(name):
            return getattr(data, name) if name in sent else getattr(lead, name)

        errors = _email_or_phone_errors(after("email"), after("phone"))

        is_not_a_fit = lead.stage == NOT_A_FIT
        if is_not_a_fit:
            reason = after("not_a_fit_reason")
            note = after("not_a_fit_note")
            if not fields.is_not_a_fit_reason(reason):
                errors["not_a_fit_reason"] = fields.NOT_A_FIT_REASON_MESSAGE
            elif reason == "Other" and not note:
                errors["not_a_fit_note"] = fields.NOT_A_FIT_NOTE_REQUIRED_MESSAGE

        new_owner = None
        try:
            new_owner = owners.check_new_owner(db, user, lead, data.owner_id)
        except AppError as exc:
            errors.update(exc.fields)
        if errors:
            raise _field_error(errors)

        for name in _PLAIN_FIELDS:
            if name in sent:
                setattr(lead, name, getattr(data, name))
        if "stage" in sent:  # open at both moments (checked above)
            lead.stage = data.stage
        if new_owner is not None:
            lead.owner = new_owner
        if is_not_a_fit:
            if "not_a_fit_reason" in sent:
                lead.not_a_fit_reason = data.not_a_fit_reason
            if "not_a_fit_note" in sent:
                lead.not_a_fit_note = data.not_a_fit_note

        db.flush()
        answer = to_out(db, user, lead)
        db.commit()
    return answer


def delete_lead(db: Session, user: User, lead_id: int) -> None:
    """Delete an open or Not a fit Lead for good (US4-1, FR-024). The locked read makes a Lead
    deleted by someone else a 404; a converted Lead -> 409 lead_converted (US4-2). Only
    "converted or not" is checked (spec Edge Cases). 005 (FR-049): 1213 or 1205 -> 409
    try_again."""
    with try_again_on_lock_conflict(db):
        lead = get_locked(db, user, lead_id, "delete")
        if lead.stage == CONVERTED:
            raise AppError(409, *LEAD_CONVERTED)
        db.delete(lead)
        db.commit()
