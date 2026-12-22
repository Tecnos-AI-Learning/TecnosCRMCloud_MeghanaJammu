"""Accounts (spec US1, US6; contracts/api.md endpoints 10-13; research.md §1).

Every decision about who may do what is asked of the central module (app/permissions.py)
through `permissions.<function>`, never decided here:
- lists: require(read) and visible_records BEFORE sorting (and, in phase 4, search);
- one record: visible_records (no row -> 404 not_found), then require(action, record) -> 403;
- create: require(create); the owner is always the caller.
The owner is loaded together with the records (joinedload), so a list needs no query per row.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app import permissions
from app.errors import NOT_FOUND, AppError
from app.models.account import Account
from app.models.user import User
from app.schemas.account import AccountCreate, AccountUpdate
from app.services import owners


def list_accounts(db: Session, user: User) -> list[Account]:
    """Every Account the user may see, sorted by name (any case; collation), then id, so
    equal names keep their creation order (US1-4, FR-005)."""
    permissions.require(user, "read", "account")
    query = permissions.visible_records(user, "account", select(Account))
    query = query.options(joinedload(Account.owner)).order_by(Account.name, Account.id)
    return list(db.scalars(query))


def get_account(db: Session, user: User, account_id: int, action: str) -> Account:
    """One Account: 404 when the user may not see it (or it does not exist), then
    require(action) -> 403 (contracts/api.md "Order of checks")."""
    query = permissions.visible_records(
        user, "account", select(Account).where(Account.id == account_id)
    )
    account = db.scalar(query.options(joinedload(Account.owner)))
    if account is None:
        raise AppError(404, *NOT_FOUND)
    permissions.require(user, action, "account", account)
    return account


def create_account(db: Session, user: User, data: AccountCreate) -> Account:
    """A new Account owned by the caller (US1-1, US6-1). The fields are already checked."""
    permissions.require(user, "create", "account")
    account = Account(**data.model_dump(), owner_id=user.id)
    db.add(account)
    db.commit()
    db.refresh(account)
    return account


def update_account(db: Session, user: User, account_id: int, data: AccountUpdate) -> Account:
    """Change only the fields that were sent (US1-5). A sent owner_id is checked last
    (active and visible user, US6-2, US6-8); without it the owner is not touched (US6-7)."""
    account = get_account(db, user, account_id, "edit")
    changes = data.model_dump(exclude_unset=True)

    if "owner_id" in changes:
        new_owner = owners.check_new_owner(db, user, changes.pop("owner_id"))
        account.owner = new_owner

    for name, value in changes.items():
        setattr(account, name, value)

    db.commit()
    db.refresh(account)
    return account
