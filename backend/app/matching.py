"""The one comparison for the duplicate warning and the Convert page (specs/004-leads
research.md §7; spec Edge Cases).

match_key(text): NFKC (full-width -> half-width), casefold (upper / lower case), every run of
white space -> one space, trimmed. Two values match when their keys are equal and not
empty: None, empty text and text of only spaces never match anything, not even each other
(same()).

Not the database collation: it also ignores accents and treats some kana as equal (ハ, バ
and パ), which the spec does not allow. What NFKC also makes equal (㈱ and (株), ① and 1,
half-width and full-width katakana, ...) is accepted (research.md §7).

This module is outside services/ and imports nothing from permissions or services, because
permissions.py uses it (hidden_account_named, phase 4) and the services import permissions.
"""

import re
import unicodedata
from typing import Any

_WHITE_SPACE_RUN = re.compile(r"\s+")


def match_key(text: Any) -> str:
    """The comparison key of a value; "" (never a match) for None, empty text, text of only
    spaces, or anything that is not text."""
    if not isinstance(text, str):
        return ""
    key = unicodedata.normalize("NFKC", text).casefold()
    return _WHITE_SPACE_RUN.sub(" ", key).strip()


def same(a: Any, b: Any) -> bool:
    """True when both values have the same, non-empty key."""
    key = match_key(a)
    return key != "" and key == match_key(b)
