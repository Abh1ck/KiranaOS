from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.config import settings
from app.services.health_service import check_database, check_ollama, mcp_status

router = APIRouter(tags=["health"])


@router.get("/health")
def health(db: Session = Depends(get_db)) -> dict:
    db_status = check_database(db)
    ollama = check_ollama()
    mcp = mcp_status()
    overall = "ok" if db_status["ok"] else "degraded"
    return {
        "status": overall,
        "app": settings.app_name,
        "environment": settings.environment,
        "database": db_status,
        "ollama": ollama,
        "mcp": mcp,
    }
