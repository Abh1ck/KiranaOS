from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "KiranaOS"
    environment: str = "development"
    default_store_id: str = "store-sharma-01"
    database_url: str = "sqlite:///./kiranaos.db"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "qwen3.5:4b"

    email_provider: str = "mock"
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    resend_api_key: str = ""
    telephony_provider: str = "simulated"

    storage_dir: Path = Path(__file__).resolve().parent.parent / "storage"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
settings.storage_dir.mkdir(parents=True, exist_ok=True)
(settings.storage_dir / "invoices").mkdir(parents=True, exist_ok=True)
(settings.storage_dir / "reports").mkdir(parents=True, exist_ok=True)
(settings.storage_dir / "outbox").mkdir(parents=True, exist_ok=True)
