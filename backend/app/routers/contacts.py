"""Contacts (contracts/api.md endpoints 15-19). Every route needs a login; the permission
checks are made in contact_service through app/permissions.py."""

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models.user import User
from app.schemas.contact import ContactCreate, ContactOut, ContactUpdate
from app.services import contact_service

router = APIRouter(prefix="/contacts", dependencies=[Depends(get_current_user)])


@router.get("", response_model=list[ContactOut])
def list_contacts(
    account_id: int | None = None,
    q: str | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ContactOut]:
    """15: the Contacts the user may see, sorted by last name, first name; with
    ?account_id= only that Account's Contacts (its Contacts section); with ?q= only those
    whose first name, last name or full name contains the text."""
    return contact_service.list_contacts(db, user, account_id, q)


@router.post("", response_model=ContactOut, status_code=status.HTTP_201_CREATED)
def create_contact(
    body: ContactCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> ContactOut:
    """16: a new Contact, owned by the caller."""
    contact = contact_service.create_contact(db, user, body)
    return contact_service.to_out(db, user, contact)


@router.get("/{contact_id}", response_model=ContactOut)
def get_contact(
    contact_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> ContactOut:
    """17: one Contact."""
    contact = contact_service.get_contact(db, user, contact_id, "read")
    return contact_service.to_out(db, user, contact)


@router.patch("/{contact_id}", response_model=ContactOut)
def update_contact(
    contact_id: int,
    body: ContactUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ContactOut:
    """18: change the fields sent, including the Account and the owner."""
    contact = contact_service.update_contact(db, user, contact_id, body)
    return contact_service.to_out(db, user, contact)


@router.delete("/{contact_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_contact(
    contact_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> Response:
    """19: delete the Contact. Empty answer."""
    contact_service.delete_contact(db, user, contact_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
