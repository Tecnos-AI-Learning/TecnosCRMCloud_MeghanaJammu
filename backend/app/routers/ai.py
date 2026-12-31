"""The AI assistant (specs/008-ai-assistant/contracts/api.md, endpoint 58). It needs a login; the permission
checks are made in ai_service through app/permissions.py."""

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models.user import User
from app.schemas.ai import VisitSummaryRequest
from app.services import ai_service

router = APIRouter(prefix="/ai", dependencies=[Depends(get_current_user)])


@router.post("/visit-summary")
def visit_summary(
    body: VisitSummaryRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """58: a summary of one Opportunity for a visit. A normal function, so it waits in a thread of its own. The
    answer is finished JSON (research.md §11); nothing is saved."""
    return Response(ai_service.visit_summary(db, user, body), media_type="application/json")
