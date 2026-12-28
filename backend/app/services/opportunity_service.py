"""Opportunities: list, search, an Account's section, one record, create, edit, delete
(specs/003-opportunities: spec US1, US4, US5, US6, FR-001..FR-006, FR-014, FR-019, FR-028;
contracts/api.md endpoints 23, 24, 26, 27, 28; research.md §1, §2, §8, §9, §11).

Every decision about who may do what is asked of the central module (app/permissions.py)
through `permissions.<function>`, never decided here:
- lists: require(read) and visible_records BEFORE the Account filter, search and sorting;
- one record: visible_records (no row -> 404), then require(action, record) -> 403;
- create: require(create); the owner is always the caller.

Every change (edit and delete here; move, Won, Lost and reopen in opportunity_stages.py) reads
the row with the LOCKED, FRESH read of get_locked(): SELECT ... FOR UPDATE
(only the opportunities row) with populate_existing, then checks the state and saves in the
same transaction (research.md §9).

An Opportunity's `account` in every answer comes from visible_records(user, "account", ...),
ONE query per list (visible_account_names); an Account the user may not see is null.
"""

from datetime import date

from sqlalchemy import case, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app import clock, permissions
from app.db_errors import try_again_on_lock_conflict
from app.errors import (
    ALREADY_CLOSED,
    NOT_FOUND,
    REOPENED_BY_SOMEONE_ELSE,
    VALIDATION_ERROR,
    AppError,
)
from app.models.account import Account
from app.models.opportunity import (
    ACCOUNT_FK_NAME,
    CLOSED_STAGES,
    DEFAULT_CURRENCY,
    PROBABILITY,
    Opportunity,
)
from app.models.user import User
from app.schemas import fields
from app.schemas.choices import AccountChoice, OwnerChoice
from app.schemas.opportunity import (
    OpportunityCreate,
    OpportunityOut,
    OpportunitySummary,
    OpportunityUpdate,
)
from app.services import owners
from app.services.search import name_contains

WON_AMOUNT_MESSAGE = "A Won Opportunity must have an amount."

# MySQL error numbers (research.md §10, §11).
MYSQL_CHILD_ROW_ERROR = 1452  # cannot add or update a child row (parent missing)


# ---------------------------------------------------------------------------
# Visible Accounts and answers


def visible_account_names(db: Session, user: User, account_ids: set[int]) -> dict[int, str]:
    """{id: name} of the given Accounts that the user may see, in ONE query (research.md §1).
    Shared by the list, one record and the board (board_service.py)."""
    if not account_ids:
        return {}
    query = permissions.visible_records(
        user, "account", select(Account.id, Account.name).where(Account.id.in_(account_ids))
    )
    return {row.id: row.name for row in db.execute(query)}


def is_closed(stage: str) -> bool:
    return stage in CLOSED_STAGES


def is_overdue(opportunity: Opportunity, today: date) -> bool:
    """Open and expected close date before today in Japan (FR-012); never when closed."""
    return not is_closed(opportunity.stage) and opportunity.expected_close_date < today


def _amount(opportunity: Opportunity) -> int | None:
    """Whole yen as a JSON number (DECIMAL(18,2) in the database; research.md §4)."""
    return None if opportunity.amount is None else int(opportunity.amount)


def _summary_values(
    user: User, opportunity: Opportunity, account_names: dict[int, str], today: date
) -> dict:
    account = None
    if opportunity.account_id in account_names:
        account = AccountChoice(
            id=opportunity.account_id, name=account_names[opportunity.account_id]
        )
    return {
        "id": opportunity.id,
        "name": opportunity.name,
        "account": account,
        "stage": opportunity.stage,
        "probability": PROBABILITY[opportunity.stage],
        "is_closed": is_closed(opportunity.stage),
        "amount": _amount(opportunity),
        "expected_close_date": opportunity.expected_close_date,
        "closed_date": opportunity.closed_date,
        "is_overdue": is_overdue(opportunity, today),
        "owner": OwnerChoice.model_validate(opportunity.owner),
        "allowed": permissions.allowed(user, "opportunity", opportunity),
    }


def to_summary(
    user: User, opportunity: Opportunity, account_names: dict[int, str], today: date
) -> OpportunitySummary:
    """One list row, or one board card (board_service.py)."""
    return OpportunitySummary(**_summary_values(user, opportunity, account_names, today))


def to_out(db: Session, user: User, opportunity: Opportunity) -> OpportunityOut:
    """The answer for one Opportunity (24, 26, 27, 29-32)."""
    account_names = visible_account_names(db, user, {opportunity.account_id})
    return OpportunityOut(
        **_summary_values(user, opportunity, account_names, clock.today_jst()),
        currency_code=opportunity.currency_code,
        lost_reason=opportunity.lost_reason,
        lost_note=opportunity.lost_note,
        description=opportunity.description,
        created_at=opportunity.created_at,
        updated_at=opportunity.updated_at,
    )


# ---------------------------------------------------------------------------
# Errors


def _field_error(fields_: dict[str, str]) -> AppError:
    return AppError(422, *VALIDATION_ERROR, fields=fields_)


def _account_error() -> AppError:
    return _field_error({"account_id": fields.ACCOUNT_CHOICE_MESSAGE})


def _check_account(db: Session, user: User, account_id: int) -> None:
    """A chosen Account must be one the user may see; otherwise 422 field account_id."""
    if not visible_account_names(db, user, {account_id}):
        raise _account_error()


def is_account_missing_error(exc: IntegrityError) -> bool:
    """True when saving an Opportunity failed because its Account no longer exists: MySQL
    error 1452 ("cannot add or update a child row") naming ACCOUNT_FK_NAME (research.md
    §11). 1451 (the Account delete's error) and other constraints are not ours."""
    args = getattr(exc.orig, "args", ())
    code = args[0] if args else None
    message = str(args[1]) if len(args) > 1 else str(exc.orig)
    return code == MYSQL_CHILD_ROW_ERROR and ACCOUNT_FK_NAME in message


def _account_gone_or_raise(db: Session, exc: IntegrityError, account_id_sent: bool):
    """Roll back; then 422 account_id when the chosen Account was deleted in between (1452
    naming ACCOUNT_FK_NAME while account_id was sent), otherwise raise `exc` unchanged.
    Shared by _commit and create_opportunity, whose INSERT runs at the flush (004
    research.md §4, correction B)."""
    db.rollback()
    if account_id_sent and is_account_missing_error(exc):
        raise _account_error() from None
    raise exc


def _commit(db: Session, account_id_sent: bool) -> None:
    """Commit. If the chosen Account was deleted between _check_account and this commit, the
    foreign key refuses the save (1452): answer 422 account_id, as for any gone Account.
    Any other IntegrityError, or one while account_id was not sent, is raised unchanged."""
    try:
        db.commit()
    except IntegrityError as exc:
        _account_gone_or_raise(db, exc, account_id_sent)


# ---------------------------------------------------------------------------
# Reading


def list_opportunities(
    db: Session, user: User, q: str | None = None, account_id: int | None = None
) -> list[OpportunitySummary]:
    """Every Opportunity the user may see: open first, then closed, each by expected close
    date, name (any case; collation), id (US1-12, FR-005). ?q= keeps only names containing
    the text (FR-006); ?account_id= only that Account's (its section, US5-1, FR-027). An
    unknown Account, or one the user may not see, gives [] (research.md §1)."""
    permissions.require(user, "read", "opportunity")
    query = permissions.visible_records(user, "opportunity", select(Opportunity))
    account_names = None
    if account_id is not None:
        # The one visible_records(..., "account", ...) call of this list: it decides whether
        # the Account may be seen and gives its name for every Opportunity of the result.
        account_names = visible_account_names(db, user, {account_id})
        if not account_names:
            return []
        query = query.where(Opportunity.account_id == account_id)
    condition = name_contains([Opportunity.name], q)
    if condition is not None:
        query = query.where(condition)
    closed_last = case((Opportunity.stage.in_(CLOSED_STAGES), 1), else_=0)
    query = query.options(joinedload(Opportunity.owner)).order_by(
        closed_last, Opportunity.expected_close_date, Opportunity.name, Opportunity.id
    )
    opportunities = list(db.scalars(query))
    if account_names is None:
        account_names = visible_account_names(
            db, user, {o.account_id for o in opportunities}
        )
    today = clock.today_jst()
    return [to_summary(user, o, account_names, today) for o in opportunities]


def get_opportunity(db: Session, user: User, opportunity_id: int, action: str) -> Opportunity:
    """One Opportunity, for reading: 404 when the user may not see it (or it does not
    exist), then require(action) -> 403 (contracts/api.md "Order of checks")."""
    query = permissions.visible_records(
        user, "opportunity", select(Opportunity).where(Opportunity.id == opportunity_id)
    )
    opportunity = db.scalar(query.options(joinedload(Opportunity.owner)))
    if opportunity is None:
        raise AppError(404, *NOT_FOUND)
    permissions.require(user, action, "opportunity", opportunity)
    return opportunity


def get_locked(db: Session, user: User, opportunity_id: int, action: str) -> Opportunity:
    """One Opportunity, for a change: the locked, fresh read (research.md §9).

    - with_for_update(of=Opportunity): SELECT ... FOR UPDATE locks only the opportunities
      row and reads the latest committed row (not the transaction's older snapshot, which
      the login check already fixed); a second request on the same row waits for this one.
    - populate_existing: the ORM object really gets those values, not an older copy that
      the session may already hold.
    404 when not visible (also when deleted by someone else), then require(action) -> 403.
    The owner is loaded afterwards with a normal query (not locked)."""
    query = permissions.visible_records(
        user, "opportunity", select(Opportunity).where(Opportunity.id == opportunity_id)
    )
    query = query.with_for_update(of=Opportunity).execution_options(populate_existing=True)
    opportunity = db.scalar(query)
    if opportunity is None:
        raise AppError(404, *NOT_FOUND)
    permissions.require(user, action, "opportunity", opportunity)
    return opportunity


# ---------------------------------------------------------------------------
# Changes


def create_opportunity(db: Session, user: User, data: OpportunityCreate) -> Opportunity:
    """A new Opportunity owned by the caller (US1-1, US1-2, US6-1). The simple field rules
    are already checked by the request model; here: the currency (field amount) and the
    chosen Account (visible, research.md §1)."""
    permissions.require(user, "create", "opportunity")
    errors: dict[str, str] = {}
    if "currency_code" in data.model_fields_set and not fields.check_currency(
        data.currency_code
    ):
        errors["amount"] = fields.CURRENCY_MESSAGE
    try:
        _check_account(db, user, data.account_id)
    except AppError as exc:
        errors.update(exc.fields)
    if errors:
        raise _field_error(errors)

    try:
        opportunity = add_opportunity(
            db,
            name=data.name,
            account_id=data.account_id,
            stage=data.stage,
            amount=data.amount,
            expected_close_date=data.expected_close_date,
            description=data.description,
            owner_id=user.id,
        )
        db.commit()
    except IntegrityError as exc:
        _account_gone_or_raise(db, exc, account_id_sent=True)
    db.refresh(opportunity)
    return opportunity


def add_opportunity(
    db: Session,
    *,
    name: str,
    account_id: int,
    stage: str,
    amount,
    expected_close_date: date,
    description: str | None,
    owner_id: int,
) -> Opportunity:
    """Build a new Opportunity (currency JPY), add it and flush it; never commits and never
    checks permissions (004 research.md §4). The stage is an argument: create_opportunity
    passes the stage sent (any open stage, correction A), Lead Convert passes "New"."""
    opportunity = Opportunity(
        name=name,
        account_id=account_id,
        stage=stage,
        amount=amount,
        currency_code=DEFAULT_CURRENCY,
        expected_close_date=expected_close_date,
        description=description,
        owner_id=owner_id,
    )
    db.add(opportunity)
    db.flush()
    return opportunity


def _check_state(opportunity: Opportunity, data: OpportunityUpdate, sent: set[str]) -> None:
    """The FR-019 rules for an edit (research.md §8), against the row read under the lock:
    only the stage the form was opened with and the stage now are compared."""
    opened, now = data.opened_stage, opportunity.stage
    if is_closed(opened):
        if now != opened:  # reopened, or now in the other closed stage
            raise AppError(409, *REOPENED_BY_SOMEONE_ELSE)
    elif is_closed(now):  # opened open, closed at the save
        raise AppError(409, *ALREADY_CLOSED)
    if "stage" in sent and is_closed(now):  # a closed stage changes only by reopening
        raise AppError(409, *ALREADY_CLOSED)


def update_opportunity(
    db: Session, user: User, opportunity_id: int, data: OpportunityUpdate
) -> Opportunity:
    """Change only the fields sent (US1-9, US3-9..US3-13, US3-17, US3-18, US6-2, FR-003,
    FR-019). Order: locked read (404, 403), state (409), then the rules that depend on the
    record or on another field and the chosen values (422, all reported together)."""
    opportunity = get_locked(db, user, opportunity_id, "edit")
    sent = set(data.model_fields_set)
    _check_state(opportunity, data, sent)

    errors: dict[str, str] = {}
    if "currency_code" in sent and not fields.check_currency(data.currency_code):
        errors["amount"] = fields.CURRENCY_MESSAGE
    elif opportunity.stage == "Won" and "amount" in sent and data.amount is None:
        errors["amount"] = WON_AMOUNT_MESSAGE

    is_lost = opportunity.stage == "Lost"
    if is_lost:
        # The reason and note rules use the values AFTER the edit: the value sent, or the
        # saved one when the field was not sent (research.md §8, FR-017).
        reason = data.lost_reason if "lost_reason" in sent else opportunity.lost_reason
        note = data.lost_note if "lost_note" in sent else opportunity.lost_note
        if not fields.is_lost_reason(reason):
            errors["lost_reason"] = fields.LOST_REASON_MESSAGE
        elif reason == "Other" and not note:
            errors["lost_note"] = fields.LOST_NOTE_REQUIRED_MESSAGE

    if "account_id" in sent:
        try:
            _check_account(db, user, data.account_id)
        except AppError as exc:
            errors.update(exc.fields)
    new_owner = None
    if "owner_id" in sent:
        try:
            new_owner = owners.check_new_owner(db, user, data.owner_id)
        except AppError as exc:
            errors.update(exc.fields)
    if errors:
        raise _field_error(errors)

    for name in ("name", "account_id", "amount", "expected_close_date", "description"):
        if name in sent:
            setattr(opportunity, name, getattr(data, name))
    if "stage" in sent:  # open at both moments (checked above)
        opportunity.stage = data.stage
    if new_owner is not None:
        opportunity.owner = new_owner
    if is_lost:
        if "lost_reason" in sent:
            opportunity.lost_reason = data.lost_reason
        if "lost_note" in sent:
            opportunity.lost_note = data.lost_note
    # currency_code stays JPY; closed_date is never changed by an edit (FR-003, FR-013).

    _commit(db, account_id_sent="account_id" in sent)
    db.refresh(opportunity)
    return opportunity


def delete_opportunity(db: Session, user: User, opportunity_id: int) -> None:
    """Delete one Opportunity for good (US4-1, FR-004). The locked read makes a row deleted
    by someone else in the meantime a 404 (research.md §9). Its Account is not changed.

    009 (FR-012, FR-039, FR-040; 009 research.md §3): the database deletes its Activities in the
    same statement (ON DELETE CASCADE). The first read has no lock, so a hidden Opportunity gives
    404 at once and is never locked. 1213 or 1205 -> 409 try_again."""
    with try_again_on_lock_conflict(db):
        get_opportunity(db, user, opportunity_id, "delete")
        opportunity = get_locked(db, user, opportunity_id, "delete")
        db.delete(opportunity)
        db.commit()
