"""Another owner in an edit (13 Account, 18 Contact, 27 Opportunity, 38 Lead): specs/005-roles-access
FR-020 to FR-024; research.md §3 and §7; contracts/api.md "owner_id in an edit".

Two functions, because their answers come at two places of the "Order of checks". Every edit calls
both, after record_access.get_locked and before it changes the record:
1. require_change_owner -> 403, before the state rules;
2. check_new_owner -> 422, together with the other field errors.

Both do nothing when the owner is not changed: owner_id was not sent (None; the request models
refuse null), or it is the owner of the LOCKED record. So the present owner may always stay, also
when inactive, a CEO or outside the choice (FR-024).

Who may be chosen is decided only in app/permissions.py, by the same rule as the choice 21.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import permissions
from app.errors import VALIDATION_ERROR, AppError
from app.models.user import User
from app.schemas.fields import is_id

OWNER_MESSAGE = "Choose an owner from the list."


def _is_changed(record, owner_id: int | None) -> bool:
    return owner_id is not None and owner_id != record.owner_id


def require_change_owner(user: User, kind: str, record, owner_id: int | None) -> None:
    """403 when another owner was sent and the user may not change owners, whoever was sent: the
    sent user is not read, so the answer shows nothing about them (FR-020)."""
    if _is_changed(record, owner_id):
        permissions.require(user, "change_owner", kind, record)


def check_new_owner(db: Session, user: User, record, owner_id: int | None) -> User | None:
    """The new owner, or None when the owner is not changed. 422 with field owner_id for every user
    outside the choice, also an unknown one or a number too large for an id (FR-023, FR-038).

    Two reads with the same conditions. The first has no lock: a locked read waits for the row also
    when the conditions then refuse it, and waiting would show that the user exists. The second one
    decides: it is locked and fresh, so the new owner keeps their role, manager and status until
    the commit."""
    if not _is_changed(record, owner_id):
        return None
    query = permissions.visible_records(user, "user", select(User).where(User.id == owner_id))
    owner = db.scalar(query) if is_id(owner_id) else None
    if owner is not None:
        query = query.with_for_update(read=True).execution_options(populate_existing=True)
        owner = db.scalar(query)
    if owner is None:
        raise AppError(422, *VALIDATION_ERROR, fields={"owner_id": OWNER_MESSAGE})
    return owner
