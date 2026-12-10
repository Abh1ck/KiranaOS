from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db

router = APIRouter(tags=["system"])


@router.get("/health")
def health_check(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {
        "status": "ok",
        "app": settings.app_name,
        "environment": settings.environment,
        "database": {"ok": True, "url_scheme": settings.database_url.split("://")[0]},
        "ollama_model": settings.ollama_model,
        "mcp": {
            "ready": False,
            "note": "MCP servers planned for Phase 3",
        },
    }


@router.get("/mcp/status")
def mcp_status():
    return {
        "phase": 2,
        "servers": [
            {"name": "Inventory MCP", "tools": 11, "transport": "stdio", "status": "Planned (Phase 3)"},
            {"name": "Billing MCP", "tools": 9, "transport": "stdio", "status": "Planned (Phase 3)"},
            {"name": "Customer MCP", "tools": 9, "transport": "stdio", "status": "Planned (Phase 3)"},
            {"name": "Supplier MCP", "tools": 9, "transport": "stdio", "status": "Planned (Phase 3)"},
            {"name": "Communication MCP", "tools": 9, "transport": "stdio", "status": "Planned (Phase 3)"},
            {"name": "Analytics MCP", "tools": 11, "transport": "stdio", "status": "Planned (Phase 3)"},
        ],
    }
