"""GET /api/health (contracts/api.md endpoint 1; spec US4-3, FR-021).

No login needed. Always answers 200 with a small status body, and never any user or
business data or technical details:
  {"status": "ok", "database": "ok"}                 the database answered
  {"status": "degraded", "database": "unreachable"}  it did not
"""

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import get_db

router = APIRouter()


@router.get("/health")
def health(db: Session = Depends(get_db)) -> dict[str, str]:
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        # Any failure counts as "unreachable"; the details are not shown to the caller.
        return {"status": "degraded", "database": "unreachable"}
    return {"status": "ok", "database": "ok"}
