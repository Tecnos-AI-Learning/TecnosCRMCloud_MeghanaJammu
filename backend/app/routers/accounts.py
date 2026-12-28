"""Accounts (contracts/api.md endpoints 10-14). Every route needs a login; the permission
checks are made in account_service through app/permissions.py."""

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models.user import User
from app.schemas.account import AccountCreate, AccountOut, AccountUpdate
from app.services import account_service

router = APIRouter(prefix="/accounts", dependencies=[Depends(get_current_user)])


@router.get("", response_model=list[AccountOut])
def list_accounts(
    q: str | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[AccountOut]:
    """10: the Accounts the user may see, sorted by name; with ?q= only names containing
    the text."""
    return account_service.list_accounts(db, user, q)


@router.post("", response_model=AccountOut, status_code=status.HTTP_201_CREATED)
def create_account(
    body: AccountCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> AccountOut:
    """11: a new Account, owned by the caller."""
    return account_service.to_out(user, account_service.create_account(db, user, body))


@router.get("/{account_id}", response_model=AccountOut)
def get_account(
    account_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> AccountOut:
    """12: one Account."""
    return account_service.to_out(user, account_service.get_account(db, user, account_id, "read"))


@router.patch("/{account_id}", response_model=AccountOut)
def update_account(
    account_id: int,
    body: AccountUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AccountOut:
    """13: change the fields sent, including the owner."""
    account = account_service.update_account(db, user, account_id, body)
    return account_service.to_out(user, account)


@router.delete("/{account_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_account(
    account_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> Response:
    """14: delete the Account; its Contacts are kept without an Account. Empty answer."""
    account_service.delete_account(db, user, account_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
