"""Activities: the list of a record, log, delete, Done and Not done (specs/009-activities: spec
US1, US2, US4, US6; FR-001..FR-010, FR-014, FR-016, FR-037..FR-040; contracts/api.md endpoints
46-50; research.md §1-§5, §7; 005 FR-037 and its research.md §3 to §5). The list of the Activities
page, endpoint 57: specs/013-activities-page (contracts/api.md, research.md §1 to §6).

Every decision about who may do what is asked of the central module (app/permissions.py)
through `permissions.<function>`, never decided here. The `record` argument of require() is
always the Activity's Account or Opportunity, never the Activity (research.md §2).

Changes at the same moment (research.md §3):
- One lock order: the record first (FOR SHARE), then its owner (FOR SHARE), then the Activity (FOR
  UPDATE), all fresh. A delete of the record takes the record and its Activities in the same order.
- The record comes from services/record_access.py: first without a lock, so a hidden record is
  never locked (404 at once, exactly as an unknown one) and a refused user never waits (403 at
  once); then locked, and both are asked again with the fresh owner (005 FR-037).
- A whole action is inside try_again_on_lock_conflict: MySQL 1213 or 1205 -> 409 try_again.
- An answer is built BEFORE the commit. Afterwards the locks are gone, and someone else may
  delete the record and its Activities before they are read again.
"""

from datetime import date

from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session, joinedload
from sqlalchemy.orm.attributes import set_committed_value

from app import permissions
from app.db_errors import try_again_on_lock_conflict
from app.errors import ACTIVITY_NO_NEXT_ACTION, NOT_FOUND, VALIDATION_ERROR, AppError
from app.models.account import Account
from app.models.activity import ACTIVITY_TYPES, Activity
from app.models.opportunity import Opportunity
from app.models.user import User
from app.schemas import fields
from app.schemas.activity import (
    ActivityCreate,
    ActivityOut,
    ActivityRecord,
    ActivityValues,
    RecentActivities,
    RecordActivities,
    one_record,
)
from app.schemas.choices import OwnerChoice, RecordOwner
from app.schemas.fields import is_id
from app.services import record_access
from app.services.activity_places import Place, place_of, read_place

# The two kinds of record, by the object type used in app/permissions.py.
RECORD_MODELS = {"account": Account, "opportunity": Opportunity}

# The Activities page (013 FR-010, FR-013).
RECENT_VIEWS = ("all", "mine")  # "all" is the default
RECENT_SIZE = 50

# The rules with two fields (data-model.md "Messages").
DUE_DATE_REQUIRED_MESSAGE = "Enter a due date for the next action."
NEXT_ACTION_REQUIRED_MESSAGE = "Enter the next action."
DUE_DATE_TOO_EARLY_MESSAGE = "Due date cannot be before the date of the Activity."


# ---------------------------------------------------------------------------
# Answers


def _record_out(record: Account | Opportunity) -> ActivityRecord:
    return ActivityRecord(
        type="account" if isinstance(record, Account) else "opportunity",
        id=record.id,
        name=record.name,
        owner=RecordOwner.model_validate(record.owner),
    )


def to_out(activity: Activity) -> ActivityValues:
    """One Activity, the same for every user. Its record may be shown: an Activity is visible
    exactly when its record is (FR-037)."""
    return ActivityValues(
        id=activity.id,
        type=activity.type,
        activity_date=activity.activity_date,
        text=activity.text,
        next_action=activity.next_action,
        due_date=activity.due_date,
        is_done=activity.is_done,
        logged_by=OwnerChoice.model_validate(activity.owner),
        record=_record_out(activity.account or activity.opportunity),
        created_at=activity.created_at,
        updated_at=activity.updated_at,
    )


def _answer(user: User, activity: Activity) -> ActivityOut:
    """The answer for one Activity (46, 47, 49, 50): to_out, and what this user may do with it,
    from the rights of its record (005 FR-027)."""
    record = activity.account or activity.opportunity
    return ActivityOut(
        **dict(to_out(activity)), allowed=permissions.allowed(user, "activity", record)
    )


# ---------------------------------------------------------------------------
# Reading


def _found(row):
    """The row, or 404: unknown, deleted and hidden all look the same (FR-039)."""
    if row is None:
        raise AppError(404, *NOT_FOUND)
    return row


def _check_id(value: int) -> None:
    """For the two reads here that do not go through record_access.find (46, and 48 to 50)."""
    if not is_id(value):
        raise AppError(404, *NOT_FOUND)


def _newest_first(query):
    """The order of every list of Activities (009 FR-009, 013 FR-002), and what an answer needs: the
    people who logged, the records and their owners come with the same query (research.md §7)."""
    return query.options(
        joinedload(Activity.owner),
        joinedload(Activity.account).joinedload(Account.owner),
        joinedload(Activity.opportunity).joinedload(Opportunity.owner),
    ).order_by(Activity.activity_date.desc(), Activity.created_at.desc(), Activity.id.desc())


def list_for_record(db: Session, user: User, record: Account | Opportunity) -> list[Activity]:
    """The Activities of a record that the user may see, newest first (FR-009, FR-010): for an
    Account its own and those of its visible Opportunities, for an Opportunity only its own.
    ONE query for any number of rows: the people who logged, the records and their owners come
    with it (research.md §7). Also for 008 (FR-045)."""
    permissions.require(user, "read", "activity", record)
    if isinstance(record, Account):
        opportunities = permissions.visible_records(
            user,
            "opportunity",
            select(Opportunity.id).where(Opportunity.account_id == record.id),
        )
        belongs = or_(
            Activity.account_id == record.id, Activity.opportunity_id.in_(opportunities)
        )
    else:
        belongs = Activity.opportunity_id == record.id
    query = permissions.visible_records(user, "activity", select(Activity).where(belongs))
    return list(db.scalars(_newest_first(query)))


def record_activities(
    db: Session, user: User, account_id: int | None, opportunity_id: int | None
) -> RecordActivities:
    """46: the record with its owner, and its Activities. 422 field `record` unless exactly one
    id is given, then 404, then 403."""
    try:
        kind, record_id = one_record(account_id, opportunity_id)
    except ValueError as exc:
        raise _field_error({"record": str(exc)}) from None
    _check_id(record_id)
    model = RECORD_MODELS[kind]
    query = permissions.visible_records(user, kind, select(model).where(model.id == record_id))
    record = _found(db.scalar(query.options(joinedload(model.owner))))
    activities = list_for_record(db, user, record)
    return RecordActivities(
        record=_record_out(record), activities=[_answer(user, activity) for activity in activities]
    )


def _after(place: Place):
    """The condition "comes after this place" in the order of _newest_first. Only values are compared, so
    the entry of the place may be deleted or hidden by now (013 research.md §2)."""
    return or_(
        Activity.activity_date < place.activity_date,
        and_(
            Activity.activity_date == place.activity_date,
            or_(
                Activity.created_at < place.created_at,
                and_(Activity.created_at == place.created_at, Activity.id < place.id),
            ),
        ),
    )


def recent_activities(
    db: Session, user: User, view: str = "all", type: str | None = None, after: str | None = None
) -> RecentActivities:
    """57: the next 50 of all Activities the user may see (specs/013-activities-page). The three values
    are checked first, all wrong ones together (422), then the right (403). The view and the type only make
    the visible list shorter; they are never a right. Without `after` also the number of all that match
    (D17); "Show more" does not count again (D18)."""
    errors: dict[str, str] = {}
    place = None
    if view not in RECENT_VIEWS:
        errors["view"] = fields.LEAD_GROUP_MESSAGE
    if type is not None and type not in ACTIVITY_TYPES:
        errors["type"] = fields.ACTIVITY_TYPE_MESSAGE
    if after is not None:
        try:
            place = read_place(after)
        except ValueError as exc:
            errors["after"] = str(exc)
    if errors:
        raise _field_error(errors)

    permissions.require(user, "read", "activity")
    query = permissions.visible_records(user, "activity", select(Activity))
    if view == "mine":
        query = query.where(Activity.owner_id == user.id)
    if type is not None:
        query = query.where(Activity.type == type)
    total = None
    if place is None:
        # From the same query as the list, so hidden ones are never counted (013 FR-008, research.md §3).
        total = db.scalar(query.with_only_columns(func.count(Activity.id)))
    else:
        query = query.where(_after(place))
    # One more than is sent: only a visible one can say that more follow (013 FR-008).
    found = list(db.scalars(_newest_first(query).limit(RECENT_SIZE + 1)))
    sent = found[:RECENT_SIZE]
    return RecentActivities(
        activities=[to_out(activity) for activity in sent],
        next=place_of(sent[-1]) if len(found) > RECENT_SIZE else None,
        total=total,
    )


def _locked_record(
    db: Session, user: User, kind: str, record_id: int, action: str
) -> Account | Opportunity:
    """The record, and the right to do this with an Activity on it: 404, 403, before the lock and
    again after it. Shared, so two users can log on it at once; nobody can delete or change it
    until the commit."""
    return record_access.get_locked(
        db, user, kind, record_id, action, shared=True, ask_as="activity"
    )


def get_locked(db: Session, user: User, activity_id: int, action: str) -> Activity:
    """One Activity, for a change (48, 49, 50; later 53): the locked, fresh read (FR-040).

    1. Its link, without a lock: hidden or unknown -> 404 here, nothing locked. Only the two
       link columns, not the Activity object. Safe, because the link never changes (FR-002).
    2. Its record (_locked_record): 404 and 403 without waiting, then FOR SHARE with its owner, and
       both again.
    3. The Activity FOR UPDATE; 404 when it is gone."""
    _check_id(activity_id)
    query = permissions.visible_records(
        user,
        "activity",
        select(Activity.account_id, Activity.opportunity_id).where(Activity.id == activity_id),
    )
    kind, record_id = one_record(*_found(db.execute(query).one_or_none()))
    record = _locked_record(db, user, kind, record_id, action)

    query = permissions.visible_records(
        user, "activity", select(Activity).where(Activity.id == activity_id)
    )
    query = query.with_for_update(of=Activity).execution_options(populate_existing=True)
    activity = _found(db.scalar(query))
    # An answer shows the record just locked. Without this line SQLAlchemy may read it again
    # without a lock, from the older snapshot (for example its old name).
    set_committed_value(activity, kind, record)
    return activity


# ---------------------------------------------------------------------------
# Changes


def _field_error(fields_: dict[str, str]) -> AppError:
    return AppError(422, *VALIDATION_ERROR, fields=fields_)


def _check_next_action(
    activity_date: date, next_action: str | None, due_date: date | None
) -> None:
    """The rules with two fields (FR-005, FR-006), each next to the field to correct."""
    errors: dict[str, str] = {}
    if next_action is not None and due_date is None:
        errors["due_date"] = DUE_DATE_REQUIRED_MESSAGE
    if due_date is not None and next_action is None:
        errors["next_action"] = NEXT_ACTION_REQUIRED_MESSAGE
    if due_date is not None and due_date < activity_date:
        errors["due_date"] = DUE_DATE_TOO_EARLY_MESSAGE
    if errors:
        raise _field_error(errors)


def add_activity(
    db: Session,
    record: Account | Opportunity,
    owner: User,
    *,
    type: str,
    activity_date: date,
    text: str,
    next_action: str | None,
    due_date: date | None,
) -> Activity:
    """Build a new Activity, add it and flush it; never commits and never checks permissions.

    The guard for "exactly one record" (research.md §1): it gets ONE record, never two ids, and
    the database has no CHECK for it."""
    if isinstance(record, Account):
        link = {"account": record}
    elif isinstance(record, Opportunity):
        link = {"opportunity": record}
    else:
        raise ValueError(f"Not the record of an Activity: {record!r}")
    activity = Activity(
        **link,
        owner=owner,
        type=type,
        activity_date=activity_date,
        text=text,
        next_action=next_action,
        due_date=due_date,
        is_done=False,
    )
    db.add(activity)
    db.flush()
    return activity


def log(db: Session, user: User, data: ActivityCreate) -> ActivityOut:
    """47: a new Activity on one record, owned by the caller. The record itself is not changed
    ("Last changed" stays, FR-027)."""
    kind, record_id = data.record
    with try_again_on_lock_conflict(db):
        record = _locked_record(db, user, kind, record_id, "create")
        _check_next_action(data.activity_date, data.next_action, data.due_date)
        activity = add_activity(
            db,
            record,
            user,
            type=data.type,
            activity_date=data.activity_date,
            text=data.text,
            next_action=data.next_action,
            due_date=data.due_date,
        )
        answer = _answer(user, activity)  # before the commit, while the record is still locked
        db.commit()
    return answer


def delete(db: Session, user: User, activity_id: int) -> None:
    """48: delete one Activity for good, whoever logged it (FR-014)."""
    with try_again_on_lock_conflict(db):
        activity = get_locked(db, user, activity_id, "delete")
        db.delete(activity)
        db.commit()


def set_done(db: Session, user: User, activity_id: int, is_done: bool) -> ActivityOut:
    """49 (True) and 50 (False): mark a follow-up as Done, or take it back (FR-016). 404, 403,
    then 409 without a next action. The same state again saves nothing, also not updated_at, and
    gives no error. The record is not changed ("Last changed" stays, FR-027)."""
    with try_again_on_lock_conflict(db):
        activity = get_locked(db, user, activity_id, "edit")
        if activity.next_action is None:
            raise AppError(409, *ACTIVITY_NO_NEXT_ACTION)
        if activity.is_done != is_done:
            activity.is_done = is_done
            db.flush()
        answer = _answer(user, activity)  # before the commit, while both are still locked
        db.commit()
    return answer
