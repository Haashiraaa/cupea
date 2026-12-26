"""Settings from environment variables, or from .env in the folder you run from."""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from backend.src.exceptions.errors import ConfigError


class Settings(BaseSettings):
    """Read once per process. Names match the variables in .env.example, in lower case."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///data/copea.db"
    encryption_key: str = ""  # Fernet keys, newest first: "new,old"
    max_message_age_seconds: int = Field(default=60, ge=5, le=3600)

    log_level: str = "INFO"  # DEBUG, INFO, WARNING, ERROR
    log_json: bool = False  # one JSON object per line, for log collectors on a server
    error_log_dir: str = "logs"  # errors with tracebacks, as JSON lines (backend/src/logger.py)

    def require_encryption_key(self) -> str:
        if not self.encryption_key.strip():
            raise ConfigError(
                "ENCRYPTION_KEY is not set. Write one into .env with\n"
                "  copea setup encryption-key"
            )
        return self.encryption_key


@lru_cache
def get_settings() -> Settings:
    return Settings()
