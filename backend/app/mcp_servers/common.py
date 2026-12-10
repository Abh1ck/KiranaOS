from __future__ import annotations

from contextlib import contextmanager
from datetime import date, datetime
from decimal import Decimal
import json
import logging
import os
import sys
from typing import Any, Iterator

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.config import settings
from app.database import SessionLocal


def configure_mcp_stdio_and_logging(server_name: str) -> logging.Logger:
    """Force UTF-8 on Windows and send all logs strictly to stderr so stdout stays pure JSON-RPC."""
    for stream_name in ("stdin", "stdout"):
        stream = getattr(sys, stream_name, None)
        if stream is not None and hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8")
            except Exception:
                pass
    stderr_stream = getattr(sys, "stderr", None)
    if stderr_stream is not None and hasattr(stderr_stream, "reconfigure"):
        try:
            stderr_stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    root = logging.getLogger()
    root.handlers.clear()
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(
        logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    )
    root.addHandler(handler)
    root.setLevel(logging.INFO)
    return logging.getLogger(f"kiranaos.mcp.{server_name}")


def resolve_trusted_store_id() -> str:
    """Resolve store_id exclusively from trusted server-side context/configuration."""
    trusted = os.environ.get("KIRANAOS_TRUSTED_STORE_ID", "").strip()
    if trusted:
        return trusted
    return settings.default_store_id


@contextmanager
def db_session() -> Iterator[Session]:
    """Short-lived SQLAlchemy session per MCP tool invocation."""
    session = SessionLocal()
    try:
        yield session
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def json_safe(value: Any) -> Any:
    """Convert Decimal/date/datetime values into JSON-serializable primitives."""
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, dict):
        return {str(k): json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_safe(v) for v in value]
    return value


def ok_payload(data: Any) -> dict[str, Any]:
    return {"ok": True, "store_id": resolve_trusted_store_id(), "data": json_safe(data)}


def error_payload(exc: Exception, logger: logging.Logger | None = None) -> dict[str, Any]:
    if isinstance(exc, HTTPException):
        code = "not_found" if exc.status_code == 404 else (
            "conflict" if exc.status_code == 409 else "validation_error"
        )
        return {"ok": False, "code": code, "error": str(exc.detail)}
    if isinstance(exc, ValidationError):
        first = exc.errors()[0] if exc.errors() else {}
        loc = ".".join(str(x) for x in first.get("loc", []))
        msg = first.get("msg", "Invalid input")
        return {"ok": False, "code": "validation_error", "error": f"{loc}: {msg}" if loc else msg}
    if isinstance(exc, ValueError):
        return {"ok": False, "code": "validation_error", "error": str(exc)}
    if isinstance(exc, IntegrityError):
        return {"ok": False, "code": "conflict", "error": "Database constraint conflict"}
    if isinstance(exc, SQLAlchemyError):
        if logger:
            logger.exception("Database error inside MCP tool")
        return {"ok": False, "code": "database_error", "error": "Database operation failed"}

    if logger:
        logger.exception("Unexpected error inside MCP tool")
    return {"ok": False, "code": "internal_error", "error": "Operation could not be completed"}


def serialize_json(payload: dict[str, Any]) -> str:
    return json.dumps(json_safe(payload), ensure_ascii=False)
