"""One record, for reading, for a change, or to be used by a change of another record
(specs/005-roles-access: FR-035 to FR-037; research.md §3 to §5; contracts/api.md "Order of checks").

It has no rule of its own: every decision is asked of app/permissions.py through
`permissions.<function>`.

- find: no lock. 404 when the number cannot be an id (FR-038) or the user may not see the record,
  then 403.
- get_locked: find, then the record locked and fresh, then its owner fresh, then 404 and 403 again.
  find comes first, so a request about a hidden record takes no lock and never waits: waiting would
  show that the record exists. A refused request does not wait either.

A record that is only used and not changed gets a shared lock (`shared`): the Account and Contact
chosen in Convert, and the record of an Activity. Nobody can change or delete it until the commit,
but others can use it at the same moment.

The rights of an Activity follow its Account or Opportunity. For 47 to 50 the record is that Account
or Opportunity, and `ask_as="activity"` asks permissions.py about the Activity.

Lock order (research.md §4): the record, then the row of its owner. Put the whole action into
db_errors.try_again_on_lock_conflict, and build the answer after the flush and before the commit.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload
from sqlalchemy.orm.attributes import set_committed_value

from app import permissions
from app.errors import NOT_FOUND, AppError
from app.models.account import Account
from app.models.contact import Contact
from app.models.lead import Lead
from app.models.opportunity import Opportunity
from app.models.user import User
from app.schemas.fields import is_id

# The kinds of record that use the helper, by the object type used in app/permissions.py.
_MODELS = {"account": Account, "contact": Contact, "opportunity": Opportunity, "lead": Lead}


def _visible(user: User, kind: str, record_id: int):
    model = _MODELS[kind]
    return permissions.visible_records(user, kind, select(model).where(model.id == record_id))


def find(
    db: Session, user: User, kind: str, record_id: int, action: str, *, ask_as: str | None = None
):
    """The record without a lock: 404 when the user may not see it (or it does not exist, or the
    number is too large for an id), then require(action) -> 403. Its owner is loaded together with
    it. `ask_as`: see the module text."""
    if not is_id(record_id):
        raise AppError(404, *NOT_FOUND)
    query = _visible(user, kind, record_id).options(joinedload(_MODELS[kind].owner))
    record = db.scalar(query)
    if record is None:
        raise AppError(404, *NOT_FOUND)
    permissions.require(user, action, ask_as or kind, record)
    return record


def get_locked(
    db: Session,
    user: User,
    kind: str,
    record_id: int,
    action: str,
    *,
    shared: bool = False,
    ask_as: str | None = None,
):
    """The record for a change: nobody else can change or delete it, or change its owner's role or
    manager, until the commit. FOR UPDATE, or FOR SHARE with `shared` (see the module text).

    The login check has already fixed the transaction's snapshot, and the session may hold old
    objects. A locked read gets the latest committed row, and populate_existing puts it into the
    object. The condition of visible_records about the team is not a locked read: it still sees
    the old snapshot. So the right is asked again in Python, with the fresh owner."""
    find(db, user, kind, record_id, action, ask_as=ask_as)

    query = _visible(user, kind, record_id).with_for_update(read=shared, of=_MODELS[kind])
    record = db.scalar(query.execution_options(populate_existing=True))
    if record is None:  # deleted or hidden since the first read
        raise AppError(404, *NOT_FOUND)

    # Not through visible_records: "user" there means who may be CHOSEN as an owner (FR-019).
    owner = db.scalars(
        select(User).where(User.id == record.owner_id).with_for_update(read=True),
        execution_options={"populate_existing": True},
    ).one()
    set_committed_value(record, "owner", owner)

    if not permissions.can(user, "read", kind, record):
        raise AppError(404, *NOT_FOUND)
    permissions.require(user, action, ask_as or kind, record)
    return record
