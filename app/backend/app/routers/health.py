from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict:
    """Liveness probe : l'application répond."""
    s = get_settings()
    return {"status": "ok", "version": s.app_version, "environment": s.environment}


@router.get("/ready")
def ready(db: Session = Depends(get_db)) -> dict:
    """Readiness probe : la base de données est joignable."""
    db.execute(text("SELECT 1"))
    return {"status": "ready"}
