"""Application configuration loaded from environment variables."""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings with safe defaults for local development."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = Field(default="API Sentinel")
    app_env: str = Field(default="development")
    app_host: str = Field(default="127.0.0.1")
    app_port: int = Field(default=8000, ge=1, le=65535)
    debug: bool = Field(default=False)

    database_url: str = Field(default="sqlite:///./api_sentinel.db")

    # Monitoring engine defaults
    default_check_interval: int = Field(default=60, ge=10, le=86400)
    default_timeout_seconds: float = Field(default=10.0, ge=1.0, le=60.0)
    scheduler_tick_seconds: int = Field(default=10, ge=1, le=60)
    max_concurrent_checks: int = Field(default=10, ge=1, le=100)
    incident_failure_threshold: int = Field(default=3, ge=1, le=20)
    enable_scheduler: bool = Field(default=True)
    log_level: str = Field(default="INFO")


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
