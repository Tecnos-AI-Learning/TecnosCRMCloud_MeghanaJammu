"""Name search: "contains", any case, with %, _ and / matched literally (research.md §6).

icontains(..., autoescape=True) renders `lower(col) LIKE lower(:param) ESCAPE '/'` with the
text as a bound parameter, so no SQL is built from the user's text. Callers apply the
condition after permissions.visible_records.
"""

from collections.abc import Iterable

from sqlalchemy import ColumnElement, func, or_

# The space of a Japanese keyboard.
FULL_WIDTH_SPACE = "\u3000"


def name_contains(columns: Iterable, text: str | None) -> ColumnElement[bool] | None:
    """A condition matching rows where any of the columns contains the trimmed text.

    None when the text is missing, empty or only spaces (no filter).
    """
    if text is None:
        return None
    text = text.strip()
    if not text:
        return None
    return or_(*(column.icontains(text, autoescape=True) for column in columns))


def person_name_contains(
    first_name, last_name, text: str | None, other_columns: Iterable = ()
) -> ColumnElement[bool] | None:
    """The search of Contacts and Leads (015 FR-014a, research.md §8): name_contains on the first
    name, the last name, "First Last" and other_columns with the text as typed, or: "First Last"
    or "Last First" contains the text after each full-width space became a normal space.

    Without a first name only the last name can match: the trimmed text has no space at its ends.
    None when the text is missing, empty or only spaces (no filter).
    """
    first_last = func.concat(func.coalesce(first_name, ""), " ", last_name)
    last_first = func.concat(last_name, " ", func.coalesce(first_name, ""))
    as_typed = name_contains([first_name, last_name, first_last, *other_columns], text)
    if as_typed is None:
        return None
    with_normal_spaces = text.replace(FULL_WIDTH_SPACE, " ")
    return or_(as_typed, name_contains([first_last, last_first], with_normal_spaces))
