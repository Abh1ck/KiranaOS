from collections.abc import Generator

from fastapi import Header
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db as _get_db


def get_db() -> Generator[Session, None, None]:
    yield from _get_db()


def get_store_id(
    x_store_id: str | None = Header(default=None, alias="X-Store-Id"),
) -> str:
    store_id = (x_store_id or settings.default_store_id).strip()
    return store_id or settings.default_store_id
