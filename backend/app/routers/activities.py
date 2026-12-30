"""Activities (specs/009-activities/contracts/api.md endpoints 46-50, and 57 of
specs/013-activities-page/contracts/api.md). Every route needs a login; the permission checks are
made in activity_service through app/permissions.py."""

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models.user import User
from app.schemas.activity import ActivityCreate, ActivityOut, RecentActivities, RecordActivities
from app.services import activity_service

router = APIRouter(prefix="/activities", dependencies=[Depends(get_current_user)])


@router.get("", response_model=RecordActivities)
def list_activities(
    account_id: int | None = None,
    opportunity_id: int | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RecordActivities:
    """46: the Activities of one Account (with those of its Opportunities) or one Opportunity."""
    return activity_service.record_activities(db, user, account_id, opportunity_id)


@router.get("/recent", response_model=RecentActivities)
def list_recent_activities(
    view: str = "all",
    type: str | None = None,
    after: str | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RecentActivities:
    """57: the Activities page: all Activities the user may see, 50 at a time. The three values are plain
    text here, so the service refuses a wrong one with our own message."""
    return activity_service.recent_activities(db, user, view, type, after)


@router.post("", response_model=ActivityOut, status_code=status.HTTP_201_CREATED)
def log_activity(
    body: ActivityCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> ActivityOut:
    """47: log an Activity on one Account or one Opportunity."""
    return activity_service.log(db, user, body)


@router.delete("/{activity_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_activity(
    activity_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> Response:
    """48: delete one Activity. Empty answer."""
    activity_service.delete(db, user, activity_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{activity_id}/done", response_model=ActivityOut)
def mark_activity_done(
    activity_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> ActivityOut:
    """49: mark the follow-up as Done. No body."""
    return activity_service.set_done(db, user, activity_id, True)


@router.post("/{activity_id}/not-done", response_model=ActivityOut)
def mark_activity_not_done(
    activity_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> ActivityOut:
    """50: take Done back. No body."""
    return activity_service.set_done(db, user, activity_id, False)
