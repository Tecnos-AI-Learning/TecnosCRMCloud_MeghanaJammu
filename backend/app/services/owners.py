"""Checking a newly chosen owner (research.md §1, §9; data-model.md accounts.owner_id,
contacts.owner_id). Shared by Accounts and Contacts now, and by 003 / 004 later.

Call it only when owner_id was sent, so a record whose current owner is inactive can still
be saved without touching the owner (spec Edge Cases, US6-7).
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import permissions
from app.errors import VALIDATION_ERROR, AppError
from app.models.user import User

OWNER_MESSAGE = "Choose an active user as owner."


def check_new_owner(db: Session, user: User, owner_id: int) -> User:
    """The chosen owner, if the user may see them and they are active; otherwise
    422 validation_error with field owner_id."""
    query = permissions.visible_records(user, "user", select(User).where(User.id == owner_id))
    owner = db.scalar(query)
    if owner is None or not owner.is_active:
        raise AppError(422, *VALIDATION_ERROR, fields={"owner_id": OWNER_MESSAGE})
    return owner
