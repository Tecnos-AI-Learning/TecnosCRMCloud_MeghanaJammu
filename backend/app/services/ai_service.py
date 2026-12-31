"""The visit summary, endpoint 58 (specs/008-ai-assistant US1, US2, US5; contracts/api.md "Errors, in this order";
contracts/functions.md, section E; research.md §5, §8, §11).

The one order: right (404, 403) -> key (503) -> read -> copy into plain values -> db.close() -> build the data and
its JSON -> count (429) -> ask -> our answer and its JSON.

- Rights: every decision is asked of app/permissions.py, always with the action "read". No rule for a role.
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

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import clock, permissions
from app.errors import AI_FAILED, AI_LIMIT_REACHED, AppError
from app.models.account import Account
from app.models.activity import Activity
from app.models.contact import Contact
from app.models.opportunity import PROBABILITY, Opportunity
from app.models.user import User
from app.schemas.ai import (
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


def _failed() -> AppError:
    return AppError(503, *AI_FAILED)


# ---------------------------------------------------------------------------
# Reading. Only the columns that are sent, so an email or a phone number is not even read here.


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


# ---------------------------------------------------------------------------
# Plain values


class PlainValues(NamedTuple):
    """Everything that is needed after db.close()."""

    user_id: int
    values: dict  # the arguments of ai_data.opportunity_data


def _opportunity_values(opportunity: Opportunity, today: date) -> dict:
    """The amount as a whole number, as schemas/opportunity.py gives it to the screen, straight from the
    Decimal. `overdue` only for an open one."""
    return {
        "name": opportunity.name,
        "stage": opportunity.stage,
        "probability": PROBABILITY[opportunity.stage],
        "amount": None if opportunity.amount is None else int(opportunity.amount),
        "currency": opportunity.currency_code,
        "expected_close_date": opportunity.expected_close_date,
        "overdue": None if is_closed(opportunity.stage) else is_overdue(opportunity, today),
        "closed_date": opportunity.closed_date,
        "lost_reason": opportunity.lost_reason,
        "lost_note": opportunity.lost_note,
        "description": opportunity.description,
    }


def _activity_values(activity: Activity) -> dict:
    return {
        "type": activity.type,
        "date": activity.activity_date,
        "text": activity.text,
        "next_action": activity.next_action,
        "due_date": activity.due_date,
        "is_done": activity.is_done,
        "opportunity": None,  # its name only on the summary of an Account
    }


def _plain_values(
    user: User, language: str, opportunity: Opportunity, account, contacts: list, activities: list[Activity]
) -> PlainValues:
    today = clock.today_jst()
    values = {
        "today": today,
        "language": ai_data.LANGUAGES[language],
        "opportunity": _opportunity_values(opportunity, today),
        "account": None if account is None else dict(account._mapping),
        "contacts": [dict(contact._mapping) for contact in contacts],
        "activities": [_activity_values(activity) for activity in activities],
    }
    return PlainValues(user.id, values)


# ---------------------------------------------------------------------------
# The summary


def _data_as_json(data: dict) -> str:
    return json.dumps(data, ensure_ascii=False)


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


def _make_summary(db: Session, user: User, opportunity: Opportunity, language: str) -> bytes:
    """Everything after the rights and the key. AiFailed for a failure, 429 when no call is left."""
    activities = activity_service.list_for_record(db, user, opportunity)
    account = _visible_account(db, user, opportunity.account_id)
    # Of a hidden Account no Contact, also not one that the user may see (FR-010).
    contacts = [] if account is None else _visible_contacts(db, user, opportunity.account_id)
    plain = ai_client.guarded(
        "data", lambda: _plain_values(user, language, opportunity, account, contacts, activities)
    )
    db.close()

    def build():
        summary = ai_data.opportunity_data(**plain.values)
        return summary, _data_as_json(summary.data)

    summary, data = ai_client.guarded("data", build)
    if not ai_limit.reserve(plain.user_id):
        raise AppError(429, *AI_LIMIT_REACHED)
    model = VisitSummaryParts if plain.values["activities"] else VisitSummaryNoActivityParts
    parts = ai_client.ask(VISIT_SUMMARY_PROMPT, data, model)
    return ai_client.guarded("answer", lambda: _answer(language, parts, summary))


def visit_summary(db: Session, user: User, request: VisitSummaryRequest) -> bytes:
    """58: the finished JSON of the summary. 404, 403, 503 without a key, 429, 503 for every failure."""
    kind, record_id = request.record
    opportunity = record_access.find(db, user, kind, record_id, "read")
    permissions.require(user, "read", "activity", opportunity)
    permissions.require(user, "read", "contact")
    if not ai_client.can_be_used():
        raise _failed()
    try:
        return _make_summary(db, user, opportunity, request.language)
    except ai_client.AiFailed as error:
        code = error.code
    logger.warning("ai_failed=%s", code)
    raise _failed()  # after the except block, so it has no cause and no context
