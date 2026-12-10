import logging

import httpx
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import settings

logger = logging.getLogger("kiranaos.health")


def check_database(db: Session) -> dict:
    try:
        db.execute(text("SELECT 1"))
        return {"ok": True, "engine": "sqlite" if settings.database_url.startswith("sqlite") else "other"}
    except Exception:
        logger.exception("database_health_failed")
        return {"ok": False, "engine": "unknown", "error": "unreachable"}


def check_ollama() -> dict:
    url = f"{settings.ollama_base_url.rstrip('/')}/api/tags"
    try:
        with httpx.Client(timeout=1.5) as client:
            response = client.get(url)
        reachable = response.status_code < 500
        return {
            "ok": reachable,
            "reachable": reachable,
            "model": settings.ollama_model,
            "base_url": settings.ollama_base_url,
            "note": "Model availability is verified in Phase 4",
        }
    except Exception:
        return {
            "ok": False,
            "reachable": False,
            "model": settings.ollama_model,
            "base_url": settings.ollama_base_url,
            "note": "Ollama is offline; AI features will use a graceful fallback in Phase 4",
        }


def mcp_status() -> dict:
    return {
        "ok": False,
        "servers": [],
        "tool_count": 0,
        "note": "MCP servers are not started until Phase 3",
    }
