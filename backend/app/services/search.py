"""Name search: "contains", any case, with %, _ and / matched literally (research.md §6).

icontains(..., autoescape=True) renders `lower(col) LIKE lower(:param) ESCAPE '/'` with the
text as a bound parameter, so no SQL is built from the user's text. Callers apply the
condition after permissions.visible_records.
"""

from collections.abc import Iterable

from sqlalchemy import ColumnElement, or_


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
