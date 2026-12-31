"""What is sent to the AI, and the open next actions for the page (specs/008-ai-assistant: FR-008, FR-009,
FR-012 to FR-015, FR-046; data-model.md §1, §2 and §4; contracts/functions.md, section B).

No database and no clock: every function gets plain values, already only what the user may see and in the order
of the page. So hidden data can never change a result, also not `left_out`. Only the keys named here are sent.
"""

from datetime import date
from typing import NamedTuple

from app.models.activity import ACTIVITY_TYPES

TEXT_MAX = 1000  # characters of an Activity's text, a description and a lost note
ACTIVITIES_MAX = 30
OPEN_NEXT_ACTIONS_MAX = 20
CONTACTS_MAX = 20
OPPORTUNITIES_MAX = 20  # of an Account

# For the key "language" of the data.
LANGUAGES = {"en": "English", "ja": "Japanese"}
# In the order of date.weekday(). Not from strftime, which can follow the language of the PC.
WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


class SummaryData(NamedTuple):
    data: dict  # what is sent
    open_next_actions: list[dict]  # the same list for the page
    left_out: bool  # something visible was cut or not sent


def cut(text: str) -> tuple[str, bool]:
    """The first 1,000 characters, and whether something was cut."""
    return text[:TEXT_MAX], len(text) > TEXT_MAX


def _filled(values: dict) -> dict:
    """Without the empty values and lists. 0 and False are values and stay. Dates become texts."""
    return {
        key: value.isoformat() if isinstance(value, date) else value
        for key, value in values.items()
        if value not in (None, "", [], {})
    }


def _record(values: dict, *names: str, long_texts: tuple[str, ...] = ()) -> tuple[dict, bool]:
    """These values of a record, the long texts cut, and whether something was cut."""
    sent, any_cut = {}, False
    for name in names:
        value = values.get(name)
        if name in long_texts and value:
            value, was_cut = cut(value)
            any_cut = any_cut or was_cut
        sent[name] = value
    return _filled(sent), any_cut


def _activity(activity: dict) -> tuple[dict, bool]:
    sent, was_cut = _record(
        activity, "type", "date", "text", "next_action", "due_date", "opportunity", long_texts=("text",)
    )
    if activity["next_action"]:
        sent["done"] = activity["is_done"]
    return sent, was_cut


def _open_next_actions(activities: list[dict]) -> list[dict]:
    """From all Activities, not only the newest 30: the earliest due date first, then the order of the page."""
    found = [activity for activity in activities if activity["next_action"] and not activity["is_done"]]
    return sorted(found, key=lambda activity: activity["due_date"] or date.max)


def _deal(values: dict, *names: str, long_texts: tuple[str, ...] = ()) -> tuple[dict, bool]:
    """These values of an Opportunity. The currency only with an amount; 0 is an amount."""
    if values.get("amount") is None:
        values = {**values, "currency": None}
    return _record(values, *names, long_texts=long_texts)


def _company(account: dict | None) -> tuple[dict, bool]:
    return _record(account or {}, "name", "industry", "description", long_texts=("description",))


def _summary_data(
    *, today: date, language: str, records: dict, left_out: bool, contacts: list[dict], activities: list[dict]
) -> SummaryData:
    """What both summaries have, around their own `records`. `left_out`: something of `records` was left out."""
    people = [_record(contact, "first_name", "last_name", "job_title")[0] for contact in contacts]
    newest = [_activity(activity) for activity in activities[:ACTIVITIES_MAX]]
    next_actions = _open_next_actions(activities)
    listed = next_actions[:OPEN_NEXT_ACTIONS_MAX]

    data = _filled(
        {
            "today": today,
            "language": language,
            **records,
            "contacts": people[:CONTACTS_MAX],
            "activities": [sent for sent, _ in newest],
            "open_next_actions": [
                _record(entry, "next_action", "due_date", "opportunity")[0] for entry in listed
            ],
        }
    )
    left_out = (
        left_out
        or any(was_cut for _, was_cut in newest)
        or len(contacts) > CONTACTS_MAX
        or len(activities) > ACTIVITIES_MAX
        or len(next_actions) > OPEN_NEXT_ACTIONS_MAX
    )
    for_the_page = [
        {
            "next_action": entry["next_action"],
            "due_date": entry["due_date"],
            "late": entry["due_date"] is not None and entry["due_date"] < today,
            "opportunity": entry["opportunity"],
        }
        for entry in listed
    ]
    return SummaryData(data, for_the_page, left_out)


def opportunity_data(
    *,
    today: date,
    language: str,
    opportunity: dict,
    account: dict | None,
    contacts: list[dict],
    activities: list[dict],
) -> SummaryData:
    """For the summary of an Opportunity. `account` is None when the user may not see it; then there are no
    `contacts` either. The keys of the values are those of data-model.md §1, and an Activity has `is_done`."""
    deal, deal_cut = _deal(
        opportunity,
        "name",
        "stage",
        "probability",
        "amount",
        "currency",
        "expected_close_date",
        "overdue",
        "closed_date",
        "lost_reason",
        "lost_note",
        "description",
        long_texts=("lost_note", "description"),
    )
    company, company_cut = _company(account)
    return _summary_data(
        today=today,
        language=language,
        records={"opportunity": deal, "account": company},
        left_out=deal_cut or company_cut,
        contacts=contacts,
        activities=activities,
    )


def account_data(
    *,
    today: date,
    language: str,
    account: dict,
    contacts: list[dict],
    opportunities: list[dict],
    activities: list[dict],
) -> SummaryData:
    """For the summary of an Account. `opportunities` in the order of data-model.md §2: the open ones, then the
    newest closed ones. Only 8 values of each are sent, none of them a long text: so a long description or lost
    note never counts as left out."""
    company, company_cut = _company(account)
    deals = [
        _deal(
            opportunity,
            "name",
            "stage",
            "amount",
            "currency",
            "expected_close_date",
            "overdue",
            "closed_date",
            "lost_reason",
        )[0]
        for opportunity in opportunities[:OPPORTUNITIES_MAX]
    ]
    return _summary_data(
        today=today,
        language=language,
        records={"account": company, "opportunities": deals},
        left_out=company_cut or len(opportunities) > OPPORTUNITIES_MAX,
        contacts=contacts,
        activities=activities,
    )


def note_data(note: str, today: date) -> dict:
    """For a rough note: only these four values, nothing of a record or a user (FR-015). The day and its weekday
    come from the one `today`."""
    return {
        "today": today.isoformat(),
        "weekday": WEEKDAYS[today.weekday()],
        "types": list(ACTIVITY_TYPES),
        "note": note,
    }
