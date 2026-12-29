"""Contacts (spec US2, US3, US4, US5, US6; contracts/api.md endpoints 15-19; research.md §1).

Every decision about who may do what is asked of the central module (app/permissions.py)
through `permissions.<function>`, never decided here:
- lists: require(read) and visible_records BEFORE the account_id filter, search and sorting;
- one record: services/record_access.py. 404 not_found when it is hidden, then 403; for a change
  the record is locked and both are asked again with fresh data (005 FR-035, FR-036); then the
  chosen account_id / owner_id -> 422 (contracts/api.md "Order of checks");
- create: require(create); the owner is always the caller.

A Contact's `account` in every answer comes from visible_records(user, "account", ...), never
straight from the Contact.account relationship: an Account the user may not see is shown as
null, with `account_hidden` true (research.md §1; 005 research.md §6). For a list that check is
ONE query for all the Accounts of the result.
The owner is loaded together with the records (joinedload), so a list needs no query per row.
"""

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app import permissions
from app.db_errors import try_again_on_lock_conflict
from app.errors import VALIDATION_ERROR, AppError
from app.models.account import Account
from app.models.contact import Contact
from app.models.user import User
from app.schemas.choices import AccountChoice, RecordOwner
from app.schemas.contact import ContactCreate, ContactOut, ContactUpdate
from app.schemas.fields import is_id
from app.services import duplicates, owners, record_access
from app.services.search import name_contains

ACCOUNT_MESSAGE = "Choose an Account from the list."


# ---------------------------------------------------------------------------
# Visible Accounts for the `account` object


def _visible_account_names(db: Session, user: User, account_ids: set[int]) -> dict[int, str]:
    """{id: name} of the given Accounts that the user may see, in ONE query. A number that cannot
    be an id is left out, as an unknown one (005 FR-038)."""
    account_ids = {id_ for id_ in account_ids if is_id(id_)}
    if not account_ids:
        return {}
    query = permissions.visible_records(
        user, "account", select(Account.id, Account.name).where(Account.id.in_(account_ids))
    )
    return {row.id: row.name for row in db.execute(query)}


def _to_out(user: User, contact: Contact, account_names: dict[int, str]) -> ContactOut:
    """The Contact object, with `account` set only for a visible Account. account_names: the
    visible ones, so an account_id that is not in it is a hidden Account (005 FR-017 no. 6)."""
    account = None
    if contact.account_id is not None and contact.account_id in account_names:
        account = AccountChoice(id=contact.account_id, name=account_names[contact.account_id])
    return ContactOut(
        id=contact.id,
        first_name=contact.first_name,
        last_name=contact.last_name,
        email=contact.email,
        phone=contact.phone,
        job_title=contact.job_title,
        account=account,
        account_hidden=contact.account_id is not None and account is None,
        owner=RecordOwner.model_validate(contact.owner),
        allowed=permissions.allowed(user, "contact", contact),
        created_at=contact.created_at,
        updated_at=contact.updated_at,
    )


def to_out(db: Session, user: User, contact: Contact) -> ContactOut:
    """The answer for one Contact (endpoints 16, 17, 18)."""
    ids = {contact.account_id} if contact.account_id is not None else set()
    return _to_out(user, contact, _visible_account_names(db, user, ids))


def _account_error() -> AppError:
    return AppError(422, *VALIDATION_ERROR, fields={"account_id": ACCOUNT_MESSAGE})


def _check_account(db: Session, user: User, account_id: int) -> None:
    """A chosen Account must be one the user may see; otherwise 422 field account_id."""
    if not _visible_account_names(db, user, {account_id}):
        raise _account_error()


def _account_gone_or_raise(db: Session, exc: IntegrityError, account_id_sent: bool):
    """Roll back; then 422 account_id when an Account was sent (it was deleted between
    _check_account and the save, US2-6, research.md §9), otherwise raise `exc` unchanged.
    Shared by _commit, and by create_contact and update_contact, which write at the flush (004
    research.md §4, correction B; 005 research.md §3)."""
    db.rollback()
    if account_id_sent:
        raise _account_error() from None
    raise exc


def _commit(db: Session, account_id_sent: bool) -> None:
    """Commit. If a chosen Account was deleted between _check_account and this commit, the
    foreign key fails: answer 422 account_id as for any gone Account (US2-6, research.md §9).
    Any other IntegrityError is raised unchanged."""
    try:
        db.commit()
    except IntegrityError as exc:
        _account_gone_or_raise(db, exc, account_id_sent)


def add_contact(db: Session, values: dict, owner_id: int) -> Contact:
    """Build a new Contact, add it and flush it; never commits and never checks permissions
    (004 research.md §4). Used by create_contact and by Lead Convert (lead_convert.py)."""
    contact = Contact(**values, owner_id=owner_id)
    db.add(contact)
    db.flush()
    return contact


# ---------------------------------------------------------------------------
# Endpoints


def list_contacts(
    db: Session, user: User, account_id: int | None = None, q: str | None = None
) -> list[ContactOut]:
    """Every Contact the user may see, optionally only those of one Account, sorted by last
    name, first name (any case; collation), then id (US2-4, US3-1, FR-010, FR-011). An
    unknown account_id simply matches nothing. With a search text, only Contacts whose
    first name, last name or "First Last" contains it (US4, FR-013); an empty or
    spaces-only text means no filter. An account_id of an Account the user may not see
    gives [] too, so it looks like an unknown one (FR-016)."""
    permissions.require(user, "read", "contact")
    query = permissions.visible_records(user, "contact", select(Contact))
    account_names = None
    if account_id is not None:
        # The one visible_records(..., "account", ...) call of this list: it decides whether
        # the Account may be seen and gives its name for every Contact of the result.
        account_names = _visible_account_names(db, user, {account_id})
        if not account_names:
            return []
        query = query.where(Contact.account_id == account_id)
    condition = name_contains(
        [
            Contact.first_name,
            Contact.last_name,
            func.concat(func.coalesce(Contact.first_name, ""), " ", Contact.last_name),
        ],
        q,
    )
    if condition is not None:
        query = query.where(condition)
    query = query.options(joinedload(Contact.owner)).order_by(
        Contact.last_name, Contact.first_name, Contact.id
    )
    contacts = list(db.scalars(query))
    if account_names is None:
        ids = {c.account_id for c in contacts if c.account_id is not None}
        account_names = _visible_account_names(db, user, ids)
    return [_to_out(user, contact, account_names) for contact in contacts]


def get_contact(db: Session, user: User, contact_id: int, action: str) -> Contact:
    """One Contact, for reading: 404 when the user may not see it (or it does not exist), then
    require(action) -> 403 (contracts/api.md "Order of checks")."""
    return record_access.find(db, user, "contact", contact_id, action)


def get_locked(db: Session, user: User, contact_id: int, action: str) -> Contact:
    """One Contact, for a change (18, 19): locked and fresh, never waiting for a hidden one."""
    return record_access.get_locked(db, user, "contact", contact_id, action)


def create_contact(db: Session, user: User, data: ContactCreate) -> ContactOut:
    """A new Contact owned by the caller (US2-1, US6-1). The fields are already checked; a
    chosen Account must be visible (US2-6).
    004 (T059): after require(create) and the Account check, the duplicate check (409
    possible_duplicate), skipped with save_anyway. save_anyway never reaches the model
    (correction C).
    005 (FR-049): the answer is built before the commit, as for an edit; 409 try_again."""
    with try_again_on_lock_conflict(db):
        permissions.require(user, "create", "contact")
        if data.account_id is not None:
            _check_account(db, user, data.account_id)
        if not data.save_anyway:
            duplicates.check_contact(
                db,
                user,
                first_name=data.first_name,
                last_name=data.last_name,
                email=data.email,
                account_id=data.account_id,
            )
        account_id_sent = data.account_id is not None
        try:
            contact = add_contact(db, data.model_dump(exclude={"save_anyway"}), user.id)
            answer = to_out(db, user, contact)
            db.commit()
        except IntegrityError as exc:
            _account_gone_or_raise(db, exc, account_id_sent)
    return answer


def update_contact(
    db: Session, user: User, contact_id: int, data: ContactUpdate
) -> ContactOut:
    """Change only the fields that were sent (FR-008). account_id is checked only when it
    is sent and not null; null removes the Account; without it the link stays, even to an
    Account the user may not see (US2-5). Another owner is checked as for Accounts; a wrong
    Account and a wrong owner are reported together (005 contracts "Order of checks", 7).

    005 (FR-035, FR-049): the locked, fresh read; the answer is built after the flush and before
    the commit, as for Accounts. The foreign key now refuses an Account deleted since
    _check_account at the flush."""
    with try_again_on_lock_conflict(db):
        contact = get_locked(db, user, contact_id, "edit")
        owners.require_change_owner(user, "contact", contact, data.owner_id)
        account_id_sent = data.account_id is not None

        errors: dict[str, str] = {}
        if account_id_sent:
            try:
                _check_account(db, user, data.account_id)
            except AppError as exc:
                errors.update(exc.fields)
        new_owner = None
        try:
            new_owner = owners.check_new_owner(db, user, contact, data.owner_id)
        except AppError as exc:
            errors.update(exc.fields)
        if errors:
            raise AppError(422, *VALIDATION_ERROR, fields=errors)

        for name, value in data.model_dump(exclude_unset=True, exclude={"owner_id"}).items():
            setattr(contact, name, value)
        if new_owner is not None:
            contact.owner = new_owner

        try:
            db.flush()
        except IntegrityError as exc:
            _account_gone_or_raise(db, exc, account_id_sent)
        answer = to_out(db, user, contact)
        _commit(db, account_id_sent)
    return answer


def delete_contact(db: Session, user: User, contact_id: int) -> None:
    """Delete one Contact (US5-1, FR-009): 404 when not visible, 403 when refused. Its
    Account is not changed. 005 (FR-035, FR-049): the locked, fresh read; 409 try_again."""
    with try_again_on_lock_conflict(db):
        contact = get_locked(db, user, contact_id, "delete")
        db.delete(contact)
        db.commit()
