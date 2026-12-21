"""POST /api/auth/login (contracts/api.md, endpoint 2). No login needed."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.auth import LoginRequest, LoginResponse
from app.schemas.user import UserOut
from app.services import auth_service

router = APIRouter()


@router.post("/auth/login", response_model=LoginResponse)
def login(body: LoginRequest, db: Session = Depends(get_db)) -> LoginResponse:
    token, expires_at, user = auth_service.login(db, body.email, body.password)
    return LoginResponse(access_token=token, expires_at=expires_at, user=UserOut.model_validate(user))
