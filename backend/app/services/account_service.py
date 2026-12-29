"""Accounts (spec US1, US4, US5, US6; contracts/api.md endpoints 10-14; research.md §1).

Every decision about who may do what is asked of the central module (app/permissions.py)
through `permissions.<function>`, never decided here:
- lists: require(read) and visible_records BEFORE search and sorting;
- one record: services/record_access.py. 404 not_found when it is hidden, then 403; for a change
  the record is locked and both are asked again with fresh data (005 FR-035, FR-036);
- create: require(create); the owner is always the caller.
The owner is loaded together with the records (joinedload), so a list needs no query per row.
"""

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app import permissions
from app.db_errors import try_again_on_lock_conflict
from app.errors import ACCOUNT_HAS_OPPORTUNITIES, AppError
from app.models.account import Account
from app.models.opportunity import ACCOUNT_FK_NAME
from app.models.user import User
from app.schemas.account import AccountCreate, AccountOut, AccountUpdate
from app.schemas.choices import RecordOwner
from app.services import duplicates, owners, record_access
from app.services.search import name_contains


def to_out(user: User, account: Account) -> AccountOut:
    """The answer for one Account (10-13), with what this user may do with it. No query of its
    own: a list loads the owners together with the Accounts."""
    return AccountOut(
        id=account.id,
        name=account.name,
        industry=account.industry,
        phone=account.phone,
        website=account.website,
        street=account.street,
        city=account.city,
        prefecture_state=account.prefecture_state,
        postal_code=account.postal_code,
        country=account.country,
        description=account.description,
        owner=RecordOwner.model_validate(account.owner),
        allowed=permissions.allowed(user, "account", account),
        created_at=account.created_at,
        updated_at=account.updated_at,
    )


def list_accounts(db: Session, user: User, q: str | None = None) -> list[AccountOut]:
    """Every Account the user may see, sorted by name (any case; collation), then id, so
    equal names keep their creation order (US1-4, FR-005). With a search text, only names
    containing it (US4, FR-013); an empty or spaces-only text means no filter."""
    permissions.require(user, "read", "account")
    query = permissions.visible_records(user, "account", select(Account))
    condition = name_contains([Account.name], q)
    if condition is not None:
        query = query.where(condition)
    query = query.options(joinedload(Account.owner)).order_by(Account.name, Account.id)
    return [to_out(user, account) for account in db.scalars(query)]


def get_account(db: Session, user: User, account_id: int, action: str) -> Account:
    """One Account, for reading: 404 when the user may not see it (or it does not exist), then
    require(action) -> 403 (contracts/api.md "Order of checks")."""
    return record_access.find(db, user, "account", account_id, action)


def get_locked(db: Session, user: User, account_id: int, action: str) -> Account:
    """One Account, for a change (13, 14): locked and fresh, never waiting for a hidden one."""
    return record_access.get_locked(db, user, "account", account_id, action)


def add_account(db: Session, values: dict, owner_id: int) -> Account:
    """Build a new Account, add it and flush it; never commits and never checks permissions
    (004 research.md §4). Used by create_account and by Lead Convert (lead_convert.py),
    which check permissions and commit themselves."""
    account = Account(**values, owner_id=owner_id)
    db.add(account)
    db.flush()
    return account


def create_account(db: Session, user: User, data: AccountCreate) -> AccountOut:
    """A new Account owned by the caller (US1-1, US6-1). The fields are already checked.
    004 (T059): after require(create), the duplicate check (409 possible_duplicate), skipped
    with save_anyway. save_anyway never reaches the model (correction C).
    005 (FR-049): the answer is built before the commit, as for an edit; 409 try_again."""
    with try_again_on_lock_conflict(db):
        permissions.require(user, "create", "account")
        if not data.save_anyway:
            duplicates.check_account(db, user, data.name)
        account = add_account(db, data.model_dump(exclude={"save_anyway"}), user.id)
        answer = to_out(user, account)
        db.commit()
    return answer


def update_account(
    db: Session, user: User, account_id: int, data: AccountUpdate
) -> AccountOut:
    """Change only the fields that were sent (US1-5). Another owner: services/owners.py (005
    FR-020 to FR-024); all checks come before the first change of the Account.

    005 (FR-035, FR-049): the locked, fresh read; the answer is built after the flush, so it has
    the owner that is saved, and before the commit, while nobody else can change the Account."""
    with try_again_on_lock_conflict(db):
        account = get_locked(db, user, account_id, "edit")
        owners.require_change_owner(user, "account", account, data.owner_id)
        new_owner = owners.check_new_owner(db, user, account, data.owner_id)

        for name, value in data.model_dump(exclude_unset=True, exclude={"owner_id"}).items():
            setattr(account, name, value)
        if new_owner is not None:
            account.owner = new_owner

        db.flush()
        answer = to_out(user, account)
        db.commit()
    return answer


# MySQL error 1451: "cannot delete or update a parent row" (003 research.md §10).
MYSQL_PARENT_ROW_ERROR = 1451


def is_opportunity_account_fk_error(exc: IntegrityError) -> bool:
    """True only when the database refused an Account delete because an Opportunity uses
    the Account: MySQL error 1451 naming fk_opportunities_account_id_accounts (003 research.md
    §10). Other constraints (004 and 009 may add their own links to Accounts) and other
    error numbers are not ours."""
    args = getattr(exc.orig, "args", ())
    code = args[0] if args else None
    message = str(args[1]) if len(args) > 1 else str(exc.orig)
    return code == MYSQL_PARENT_ROW_ERROR and ACCOUNT_FK_NAME in message


def delete_account(db: Session, user: User, account_id: int) -> None:
    """Delete one Account (US5-3, US5-4, FR-004): 404 when not visible, 403 when refused.
    Its Contacts are kept: the database's ON DELETE SET NULL clears their account_id in the
    same statement, including Contacts the user may not see (research.md §5).

    003 (FR-015): an Account that any Opportunity uses, visible to the user or not, is not
    deleted. The foreign key (ON DELETE RESTRICT) refuses the delete, which becomes
    409 account_has_opportunities; nothing changes (the whole statement is refused, so the
    Contacts stay linked). No Opportunity is read here (research.md §10). Any other
    IntegrityError is raised unchanged (500).

    009 (FR-012, FR-040): the database deletes its Activities in the same statement (ON DELETE
    CASCADE). A deadlock or lock wait timeout (1213, 1205) -> 409 try_again. The refusal above
    is decided first, inside.

    005 (FR-035): the locked, fresh read."""
    with try_again_on_lock_conflict(db):
        account = get_locked(db, user, account_id, "delete")
        db.delete(account)
        try:
            db.commit()
        except IntegrityError as exc:
            db.rollback()
            if is_opportunity_account_fk_error(exc):
                raise AppError(409, *ACCOUNT_HAS_OPPORTUNITIES) from None
            raise
