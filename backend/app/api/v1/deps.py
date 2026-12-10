from fastapi import Header

from app.config import settings


def get_store_id(x_store_id: str | None = Header(default=None)) -> str:
    return x_store_id or settings.default_store_id
