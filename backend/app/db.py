from collections.abc import Iterator
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[2] / ".env"
    )

    database_url: str
    cookie_secure: bool = False
    gemini_api_key: SecretStr | None = None
    gemini_model: str = Field(default="gemini-3.8-flash", pattern=r"^[a-zA-Z0-9._-]{1,80}$")
    enrichment_batch_size: int = Field(default=8, ge=1, le=50)
    app_env: Literal["development", "production"] = "development"
    public_origin: str | None = None
    frontend_dist: Path | None = None
    login_attempts_per_window: int = Field(default=30, ge=1, le=100)
    registration_attempts_per_window: int = Field(default=15, ge=1, le=100)

    @model_validator(mode="after")
    def validate_production(self):
        if self.app_env != "production":
            return self
        origin = urlsplit(self.public_origin or "")
        if (
            origin.scheme != "https" or not origin.hostname or origin.username is not None
            or origin.path or origin.query or origin.fragment
        ):
            raise ValueError("PUBLIC_ORIGIN must be an HTTPS origin without a trailing slash")
        if not self.cookie_secure:
            raise ValueError("Production requires COOKIE_SECURE=true")
        return self

settings = Settings()
engine = create_engine(settings.database_url, pool_pre_ping=True, pool_timeout=5, connect_args={"connect_timeout": 5})

def get_db() -> Iterator[Session]:
    with Session(engine) as session:
        yield session
