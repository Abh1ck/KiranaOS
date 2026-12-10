import shutil
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.v1.deps import get_store_id
from app.config import settings
from app.database import get_db
from app.models import Store
from app.schemas.domain import StoreSettingsOut, StoreSettingsUpdate

router = APIRouter(prefix="/settings", tags=["settings"])


def _serialize_store(store: Store) -> StoreSettingsOut:
    cfg = store.settings_json or {}
    return StoreSettingsOut(
        store_id=store.id,
        store_name=store.name,
        owner_name=store.owner_name,
        phone=store.phone,
        email=store.email,
        address=store.address,
        gstin=store.gstin,
        currency=store.currency,
        preferred_language=store.preferred_language,
        ollama_model=cfg.get("ollama_model", settings.ollama_model),
        email_provider=cfg.get("email_provider", settings.email_provider),
        telephony_provider=cfg.get("telephony_provider", settings.telephony_provider),
        low_stock_alerts=bool(cfg.get("low_stock_alerts", True)),
        daily_summary_email=bool(cfg.get("daily_summary_email", True)),
        auto_backup=bool(cfg.get("auto_backup", True)),
    )


@router.get("", response_model=StoreSettingsOut)
def get_settings(
    db: Session = Depends(get_db),
    store_id: str = Depends(get_store_id),
):
    store = db.scalar(select(Store).where(Store.id == store_id))
    if not store:
        raise HTTPException(status_code=404, detail="Store not found")
    return _serialize_store(store)


@router.patch("", response_model=StoreSettingsOut)
def update_settings(
    payload: StoreSettingsUpdate,
    db: Session = Depends(get_db),
    store_id: str = Depends(get_store_id),
):
    store = db.scalar(select(Store).where(Store.id == store_id))
    if not store:
        raise HTTPException(status_code=404, detail="Store not found")

    if payload.store_name is not None:
        store.name = payload.store_name.strip()
    if payload.owner_name is not None:
        store.owner_name = payload.owner_name.strip()
    if payload.phone is not None:
        store.phone = payload.phone.strip()
    if payload.email is not None:
        store.email = payload.email.strip()
    if payload.address is not None:
        store.address = payload.address
    if payload.gstin is not None:
        store.gstin = payload.gstin.strip()
    if payload.preferred_language is not None:
        store.preferred_language = payload.preferred_language

    cfg = dict(store.settings_json or {})
    for key in [
        "ollama_model",
        "email_provider",
        "telephony_provider",
        "low_stock_alerts",
        "daily_summary_email",
        "auto_backup",
    ]:
        val = getattr(payload, key)
        if val is not None:
            cfg[key] = val
    store.settings_json = cfg
    db.commit()
    db.refresh(store)
    return _serialize_store(store)


@router.post("/backup")
def create_backup(store_id: str = Depends(get_store_id)):
    if not settings.database_url.startswith("sqlite"):
        return {"backed_up": False, "message": "File backup applies to SQLite local mode"}
    db_file = settings.database_url.replace("sqlite:///", "")
    src = settings.storage_dir.parent / db_file.lstrip("./")
    if not src.exists():
        raise HTTPException(status_code=404, detail="SQLite database file not found")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    dest = settings.storage_dir / f"kiranaos-backup-{store_id}-{stamp}.db"
    shutil.copy2(src, dest)
    return {"backed_up": True, "backup_file": dest.name}
