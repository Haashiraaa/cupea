"""Settings from environment variables, or from .env in the folder you run from."""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from backend.src.exceptions.errors import ConfigError

MIN_SECRET_LENGTH = 32


class Settings(BaseSettings):
    """Read once per process. Names match the variables in .env.example, in lower case."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///data/cupea.db"
    encryption_key: str = ""  # Fernet keys, newest first: "new,old"
    max_message_age_seconds: int = Field(default=60, ge=5, le=3600)

    # The API (cupea jobs api)
    jwt_secret: str = ""  # signs login tokens
    jwt_expire_minutes: int = Field(default=30 * 24 * 60, ge=1)  # a login lasts 30 days
    sign_up_open: bool = False  # the first account can always be made; more only when this is true
    cookie_secure: bool = False  # true once the server is reached over https
    cors_origins: list[str] = ["http://localhost:5173", "https://localhost"]  # development, the Android app
    api_host: str = "127.0.0.1"
    api_port: int = Field(default=8000, ge=1, le=65535)

    log_level: str = "INFO"  # DEBUG, INFO, WARNING, ERROR
    log_json: bool = False  # one JSON object per line, for log collectors on a server
    error_log_dir: str = "logs"  # errors with tracebacks, as JSON lines (backend/src/logger.py)

    def require_encryption_key(self) -> str:
        if not self.encryption_key.strip():
            raise ConfigError(
                "ENCRYPTION_KEY is not set. Write one into .env with\n"
                "  cupea setup encryption-key"
            )
        return self.encryption_key

    def require_jwt_secret(self) -> str:
        if len(self.jwt_secret) < MIN_SECRET_LENGTH:
            raise ConfigError(
                f"JWT_SECRET must be at least {MIN_SECRET_LENGTH} characters. Write one into .env with\n"
                "  cupea setup jwt-secret"
            )
        return self.jwt_secret


@lru_cache
def get_settings() -> Settings:
    return Settings()
