"""User management (contracts/api.md, endpoints 5 to 9, and 54 and 55 of 005). Administrators only.

Every route here goes through require_user_admin, which asks the central permission
module (permissions.can_manage_users). There is no DELETE route: users are never deleted
(FR-011), and DELETE /api/users/{id} gives 404 not_found like any unknown endpoint.
"""

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_user_admin
from app.models.user import User
from app.schemas.user import (
    AccessOverview,
    SetPassword,
    UserCreate,
    UserFormChoices,
    UserOut,
    UserUpdate,
)
from app.services import user_service

# The router-level dependency protects every route, including any added later.
router = APIRouter(prefix="/users", dependencies=[Depends(require_user_admin)])


@router.get("", response_model=list[UserOut])
def list_users(db: Session = Depends(get_db)) -> list[User]:
    return user_service.list_users(db)


@router.post("", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_user(body: UserCreate, db: Session = Depends(get_db)) -> UserOut:
    return user_service.create_user(db, body)


# This one and the next are declared before /{user_id}, so their names are never read as an id.
@router.get("/form-choices", response_model=UserFormChoices)
def form_choices(db: Session = Depends(get_db)) -> UserFormChoices:
    return user_service.form_choices(db)


@router.get("/access-overview", response_model=AccessOverview)
def access_overview(db: Session = Depends(get_db)) -> AccessOverview:
    return user_service.access_overview(db)


@router.get("/{user_id}", response_model=UserOut)
def get_user(user_id: int, db: Session = Depends(get_db)) -> UserOut:
    return UserOut.model_validate(user_service.get_user(db, user_id))


@router.patch("/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    body: UserUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_user_admin),
) -> UserOut:
    # On one's own account an email change ends the current login too; the response is
    # still a success and the frontend then goes to the login page (contracts/api.md).
    return user_service.update_user(db, admin, user_id, body)


@router.put("/{user_id}/password", status_code=status.HTTP_204_NO_CONTENT)
def set_password(user_id: int, body: SetPassword, db: Session = Depends(get_db)) -> Response:
    user_service.set_password(db, user_id, body.new_password)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
