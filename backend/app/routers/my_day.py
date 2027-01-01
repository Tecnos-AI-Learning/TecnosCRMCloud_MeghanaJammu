"""My Day and the quiet panel (specs/009-activities/contracts/api.md, endpoints 51 and 52). They need a login;
the permission checks are made in services/my_day.py through app/permissions.py."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models.user import User
from app.schemas.my_day import MyDay, PanelDeal
from app.services import my_day

router = APIRouter(prefix="/my-day", dependencies=[Depends(get_current_user)])


@router.get("", response_model=MyDay)
def get_my_day(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> MyDay:
    """51: the user's follow-ups due, overdue deals and quiet deals."""
    return my_day.get_my_day(db, user)


@router.get("/quiet-deals", response_model=list[PanelDeal])
def get_panel_deals(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> list[PanelDeal]:
    """52: the user's first three quiet deals, for the panel on every page except Home."""
    return my_day.get_panel_deals(db, user)
