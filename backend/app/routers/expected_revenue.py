"""The expected revenue (specs/007-expected-revenue/contracts/api.md, endpoint 60). It needs a login; the
permission checks are made in expected_revenue_service through app/permissions.py."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models.user import User
from app.schemas.expected_revenue import ExpectedRevenue
from app.services import expected_revenue_service

router = APIRouter(prefix="/expected-revenue", dependencies=[Depends(get_current_user)])


@router.get("", response_model=ExpectedRevenue)
def get_expected_revenue(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> ExpectedRevenue:
    """60: the bars of the chart on Home and the two numbers under it."""
    return expected_revenue_service.get_expected_revenue(db, user)
