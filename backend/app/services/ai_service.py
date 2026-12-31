"""The visit summary of an Opportunity or an Account, endpoint 58, and the rough note, endpoint 59
(specs/008-ai-assistant US1 to US5; contracts/api.md "Errors, in this order"; contracts/functions.md, section E;
research.md §5, §8, §11).

The one order: right (404, 403) -> key (503) -> read -> copy into plain values -> db.close() -> build the data and
its JSON -> count (429) -> ask -> our answer and its JSON.

- Rights: every decision is asked of app/permissions.py. A summary needs the action "read", a rough note the right to
  log an Activity on the record. No rule for a role.
- For a rough note the record is only used for the right: nothing of it is sent.
- After db.close() no database object is used, also not the user: while the AI works, this request holds no
  connection and no lock.
- Every step in which an error could have a text of a record or of the AI in its message runs in
  ai_client.guarded. The log gets one line with a short code, and the 503 has no cause and no context.
"""

import json
import logging
from datetime import date
from pathlib import Path
from typing import NamedTuple

from sqlalchemy import case, select
from sqlalchemy.orm import Session

from app import clock, permissions
from app.errors import AI_FAILED, AI_LIMIT_REACHED, AppError
from app.models.account import Account
from app.models.activity import Activity
from app.models.contact import Contact
from app.models.opportunity import CLOSED_STAGES, PROBABILITY, Opportunity
from app.models.user import User
from app.schemas.ai import (
    RoughNoteRequest,
    RoughNoteValues,
    VisitSummary,
    VisitSummaryNoActivityParts,
    VisitSummaryParts,
    VisitSummaryRequest,
)
from app.services import activity_service, ai_client, ai_data, ai_limit, record_access
from app.services.opportunity_service import is_closed, is_overdue

logger = logging.getLogger(__name__)

# Read once. With the encoding: Windows would use another one for the Japanese words.
_PROMPTS = Path(__file__).resolve().parents[1] / "prompts"
VISIT_SUMMARY_PROMPT = (_PROMPTS / "visit_summary.txt").read_text(encoding="utf-8")
ROUGH_NOTE_PROMPT = (_PROMPTS / "rough_note.txt").read_text(encoding="utf-8")


# ---------------------------------------------------------------------------
# What both have in common


def _failed() -> AppError:
    return AppError(503, *AI_FAILED)


def _data_as_json(data: dict) -> str:
    return json.dumps(data, ensure_ascii=False)


def _count_and_ask(user_id: int, instructions: str, data: str, answer_model):
    """429 when no call is left, and then nothing is sent."""
    if not ai_limit.reserve(user_id):
        raise AppError(429, *AI_LIMIT_REACHED)
    return ai_client.ask(instructions, data, answer_model)


def _or_failed(make) -> bytes:
    """The answer that make() gives. For a failure of the AI one line in the log with its short code, and the 503."""
    try:
        return make()
    except ai_client.AiFailed as error:
        code = error.code
    logger.warning("ai_failed=%s", code)
    raise _failed()  # after the except block, so it has no cause and no context


# ---------------------------------------------------------------------------
# Reading. Only the columns that are sent, so an email or a phone number is not even read here.


class Read(NamedTuple):
    """What was read for a summary, all of it visible to the user."""

    record: Account | Opportunity
    account: object  # of an Opportunity: its Account, or None when the user may not see it
    contacts: list
    opportunities: list  # only for an Account
    activities: list[Activity]


def _visible_account(db: Session, user: User, account_id: int):
    """The Account of the Opportunity, or None when the user may not see it."""
    query = select(Account.name, Account.industry, Account.description).where(Account.id == account_id)
    return db.execute(permissions.visible_records(user, "account", query)).one_or_none()


def _visible_contacts(db: Session, user: User, account_id: int) -> list:
    """The Contacts of the Account that the user may see, in the order of the Account page."""
    query = select(Contact.first_name, Contact.last_name, Contact.job_title).where(
        Contact.account_id == account_id
    )
    query = permissions.visible_records(user, "contact", query)
    return list(db.execute(query.order_by(Contact.last_name, Contact.first_name, Contact.id)))


def _visible_opportunities(db: Session, user: User, account_id: int) -> list:
    """The Opportunities of the Account that the user may see (data-model.md §2). First the open ones in the order
    of the Account page: expected close date, name, id. Then the closed ones, which that page sorts in another
    way: closed date from new to old, id from high to low."""
    query = select(
        Opportunity.name,
        Opportunity.stage,
        Opportunity.amount,
        Opportunity.currency_code,
        Opportunity.expected_close_date,
        Opportunity.closed_date,
        Opportunity.lost_reason,
    ).where(Opportunity.account_id == account_id)
    query = permissions.visible_records(user, "opportunity", query)
    closed = Opportunity.stage.in_(CLOSED_STAGES)
    return list(
        db.execute(
            query.order_by(
                case((closed, 1), else_=0),
                # Empty for every open one, so these two sort only the closed ones.
                case((closed, Opportunity.closed_date)).desc(),
                case((closed, Opportunity.id)).desc(),
                Opportunity.expected_close_date,
                Opportunity.name,
                Opportunity.id,
            )
        )
    )


def _read(db: Session, user: User, record: Account | Opportunity) -> Read:
    activities = activity_service.list_for_record(db, user, record)
    if isinstance(record, Account):
        contacts = _visible_contacts(db, user, record.id)
        return Read(record, record, contacts, _visible_opportunities(db, user, record.id), activities)
    account = _visible_account(db, user, record.account_id)
    # Of a hidden Account no Contact, also not one that the user may see (FR-010).
    contacts = [] if account is None else _visible_contacts(db, user, record.account_id)
    return Read(record, account, contacts, [], activities)


# ---------------------------------------------------------------------------
# Plain values


class PlainValues(NamedTuple):
    """Everything that is needed after db.close()."""

    user_id: int
    values: dict  # the arguments of ai_data.opportunity_data or account_data


def _account_values(account) -> dict:
    return {"name": account.name, "industry": account.industry, "description": account.description}


def _deal_values(opportunity, today: date) -> dict:
    """What both summaries send of an Opportunity. The amount as a whole number, as schemas/opportunity.py gives
    it to the screen, straight from the Decimal. `overdue` only for an open one."""
    return {
        "name": opportunity.name,
        "stage": opportunity.stage,
        "amount": None if opportunity.amount is None else int(opportunity.amount),
        "currency": opportunity.currency_code,
        "expected_close_date": opportunity.expected_close_date,
        "overdue": None if is_closed(opportunity.stage) else is_overdue(opportunity, today),
        "closed_date": opportunity.closed_date,
        "lost_reason": opportunity.lost_reason,
    }


def _opportunity_values(opportunity: Opportunity, today: date) -> dict:
    """With what only the summary of this Opportunity itself sends."""
    return {
        **_deal_values(opportunity, today),
        "probability": PROBABILITY[opportunity.stage],
        "lost_note": opportunity.lost_note,
        "description": opportunity.description,
    }


def _activity_values(activity: Activity, *, on_account: bool) -> dict:
    """The name of its Opportunity only on the summary of an Account, and only when it belongs to one."""
    opportunity = activity.opportunity if on_account else None
    return {
        "type": activity.type,
        "date": activity.activity_date,
        "text": activity.text,
        "next_action": activity.next_action,
        "due_date": activity.due_date,
        "is_done": activity.is_done,
        "opportunity": None if opportunity is None else opportunity.name,
    }


def _plain_values(user: User, language: str, read: Read) -> PlainValues:
    today = clock.today_jst()
    on_account = isinstance(read.record, Account)
    values = {
        "today": today,
        "language": ai_data.LANGUAGES[language],
        "account": None if read.account is None else _account_values(read.account),
        "contacts": [dict(contact._mapping) for contact in read.contacts],
        "activities": [_activity_values(activity, on_account=on_account) for activity in read.activities],
    }
    if on_account:
        values["opportunities"] = [_deal_values(opportunity, today) for opportunity in read.opportunities]
    else:
        values["opportunity"] = _opportunity_values(read.record, today)
    return PlainValues(user.id, values)


# ---------------------------------------------------------------------------
# The summary


def _answer(language: str, parts, summary: ai_data.SummaryData) -> bytes:
    """The finished JSON of 58. Not through FastAPI: an error there would come after the guard."""
    answer = VisitSummary(
        language=language,
        situation=parts.situation,
        last_events=getattr(parts, "last_events", None),
        open_next_actions=summary.open_next_actions,
        suggestions=parts.suggestions,
        left_out=summary.left_out,
    )
    return answer.model_dump_json().encode()


def _make_summary(db: Session, user: User, kind: str, record: Account | Opportunity, language: str) -> bytes:
    """Everything after the rights and the key. AiFailed for a failure, 429 when no call is left."""
    read = _read(db, user, record)
    plain = ai_client.guarded("data", lambda: _plain_values(user, language, read))
    db.close()

    def build():
        make = ai_data.account_data if kind == "account" else ai_data.opportunity_data
        summary = make(**plain.values)
        return summary, _data_as_json(summary.data)

    summary, data = ai_client.guarded("data", build)
    model = VisitSummaryParts if plain.values["activities"] else VisitSummaryNoActivityParts
    parts = _count_and_ask(plain.user_id, VISIT_SUMMARY_PROMPT, data, model)
    return ai_client.guarded("answer", lambda: _answer(language, parts, summary))


def visit_summary(db: Session, user: User, request: VisitSummaryRequest) -> bytes:
    """58: the finished JSON of the summary. 404, 403, 503 without a key, 429, 503 for every failure."""
    kind, record_id = request.record
    record = record_access.find(db, user, kind, record_id, "read")
    permissions.require(user, "read", "activity", record)
    permissions.require(user, "read", "contact")
    if kind == "account":
        permissions.require(user, "read", "opportunity")
    if not ai_client.can_be_used():
        raise _failed()
    return _or_failed(lambda: _make_summary(db, user, kind, record, request.language))


# ---------------------------------------------------------------------------
# The rough note


def _make_values(db: Session, user: User, note: str) -> bytes:
    """Everything after the right and the key, in the same order as _make_summary. Nothing more is read."""
    user_id, today = ai_client.guarded("data", lambda: (user.id, clock.today_jst()))
    db.close()
    data = ai_client.guarded("data", lambda: _data_as_json(ai_data.note_data(note, today)))
    values = _count_and_ask(user_id, ROUGH_NOTE_PROMPT, data, RoughNoteValues)
    return ai_client.guarded("answer", lambda: values.model_dump_json().encode())


def rough_note(db: Session, user: User, request: RoughNoteRequest) -> bytes:
    """59: the finished JSON with the values for the form. 404, 403, 503 without a key, 429, 503 for every failure.
    Nothing is saved."""
    kind, record_id = request.record
    record_access.find(db, user, kind, record_id, "create", ask_as="activity")
    if not ai_client.can_be_used():
        raise _failed()
    return _or_failed(lambda: _make_values(db, user, request.note))
