"""The place in the list of the Activities page, for "Show more" (specs/013-activities-page FR-014, FR-021,
D15; data-model.md "The place in the list"; research.md §2).

A place is the date, the time of logging (UTC, with all six digits of the microseconds) and the id of the last
entry sent, for example "2026-12-24.20261224060000123456.51". Only the server makes it, from the saved values:
`created_at` in an answer has only whole seconds.

It gives no right: a changed place in the correct form only starts somewhere else in the user's own visible
list, so it has no signature.
"""

import re
from datetime import date, datetime, timezone
from typing import NamedTuple

from app.models.activity import Activity
from app.schemas.fields import ACTIVITY_PLACE_MESSAGE, is_id

# [0-9] (not \d), so only ASCII digits count. The lengths are fixed, so a very long text ends here.
_PLACE_RE = re.compile(r"([0-9]{4}-[0-9]{2}-[0-9]{2})\.([0-9]{20})\.([0-9]{1,10})")


class Place(NamedTuple):
    activity_date: date
    created_at: datetime
    id: int


def place_of(activity: Activity) -> str:
    """The place of this entry, for `next`."""
    logged = activity.created_at.astimezone(timezone.utc)
    digits = re.sub("[^0-9]", "", logged.replace(tzinfo=None).isoformat(timespec="microseconds"))
    return f"{activity.activity_date.isoformat()}.{digits}.{activity.id}"


def read_place(text: str) -> Place:
    """The three values of `after`. A wrong form, a date or time that does not exist, or a number that is no
    id -> ValueError with the message of the spec."""
    form = _PLACE_RE.fullmatch(text)
    if form is None:
        raise ValueError(ACTIVITY_PLACE_MESSAGE)
    day, time, number = form.groups()
    try:
        activity_date = date.fromisoformat(day)
        # Year, month, day, hour, minute, second: two digits each after the year; then the microseconds.
        parts = [int(time[:4]), *(int(time[i : i + 2]) for i in range(4, 14, 2)), int(time[14:])]
        created_at = datetime(*parts, tzinfo=timezone.utc)
    except ValueError:  # such as Feb 30 or hour 25
        raise ValueError(ACTIVITY_PLACE_MESSAGE) from None
    if not is_id(int(number)):
        raise ValueError(ACTIVITY_PLACE_MESSAGE)
    return Place(activity_date, created_at, int(number))
