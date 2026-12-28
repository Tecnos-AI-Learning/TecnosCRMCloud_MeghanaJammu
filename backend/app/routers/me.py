"""The logged-in user (contracts/api.md, endpoints 3 and 4).

GET /api/me:          the logged-in user, with what they may do (`allowed`, 005 FR-027).
PUT /api/me/password: change one's own password (US6, FR-016). It does not end any login.
"""

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models.user import User
from app.schemas.auth import ChangeOwnPassword
from app.schemas.user import LoggedInUser
from app.services import auth_service

router = APIRouter()


@router.get("/me", response_model=LoggedInUser)
def read_me(user: User = Depends(get_current_user)) -> LoggedInUser:
    return auth_service.logged_in_user(user)


@router.put("/me/password", status_code=status.HTTP_204_NO_CONTENT)
def change_own_password(
    body: ChangeOwnPassword,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    auth_service.change_own_password(db, user, body.current_password, body.new_password)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
