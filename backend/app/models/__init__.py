"""All models, imported here so Base.metadata knows every table (Alembic, tests).

004: only Lead is exported, not its lists: STAGES here is the Opportunity list, and the
Lead's STAGES would replace it. Import the Lead lists from app.models.lead.
009: only Activity is exported. Import ACTIVITY_TYPES from app.models.activity.
"""

from app.models.account import INDUSTRIES, Account
from app.models.activity import Activity
from app.models.base import AttemptWindowMixin, Base, OwnedMixin, TimestampMixin, UTCDateTime
from app.models.contact import Contact
from app.models.lead import Lead
from app.models.login_attempt import LoginAttempt
from app.models.opportunity import LOST_REASONS, STAGES, Opportunity
from app.models.password_change_attempt import PasswordChangeAttempt
from app.models.user import USER_TYPE_ADMIN, USER_TYPE_STANDARD, USER_TYPES, User, normalize_email

__all__ = [
    "Account",
    "Activity",
    "AttemptWindowMixin",
    "Base",
    "Contact",
    "INDUSTRIES",
    "LOST_REASONS",
    "Lead",
    "LoginAttempt",
    "Opportunity",
    "OwnedMixin",
    "PasswordChangeAttempt",
    "STAGES",
    "TimestampMixin",
    "USER_TYPES",
    "USER_TYPE_ADMIN",
    "USER_TYPE_STANDARD",
    "UTCDateTime",
    "User",
    "normalize_email",
]
