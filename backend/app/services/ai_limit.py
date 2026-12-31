"""At most 20 calls of the AI per user within any 60 minutes (specs/008-ai-assistant: FR-030, D13, D20;
data-model.md §6; research.md §7).

Only in the memory of this one server process: a restart sets every count to 0 (accepted, D13). The key is the
user, not the browser.
"""

import threading
from datetime import datetime, timedelta

from app import clock

LIMIT = 20
WINDOW = timedelta(minutes=60)

_lock = threading.Lock()
_calls: dict[int, list[datetime]] = {}


def reserve(user_id: int) -> bool:
    """True and counted, or False when the user has no call left. Called directly before sending: a call that
    fails afterwards still counts. Everything is one step under one lock, also for requests at the same moment."""
    with _lock:
        now = clock.utcnow()
        calls = [time for time in _calls.get(user_id, ()) if now - time < WINDOW]
        free = len(calls) < LIMIT
        if free:
            calls.append(now)
        _calls[user_id] = calls
        return free


def clear() -> None:
    """For the tests, so that none depends on another one."""
    with _lock:
        _calls.clear()
