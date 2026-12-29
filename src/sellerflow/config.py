"""Typed application configuration loaded from the environment."""

from functools import lru_cache
from typing import Literal

from pydantic import AnyHttpUrl, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

Environment = Literal["local", "test", "staging", "production"]
LogFormat = Literal["json", "console"]
LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]


class Settings(BaseSettings):
    """Deployment settings; secrets are intentionally absent at M0."""

    model_config = SettingsConfigDict(
        env_prefix="SELLERFLOW_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        frozen=True,
        validate_default=True,
    )

    service_name: str = Field(default="sellerflow-ai", pattern=r"^[a-z][a-z0-9-]{1,62}$")
    environment: Environment = "local"
    host: str = "127.0.0.1"
    port: int = Field(default=8000, ge=1, le=65535)
    log_level: LogLevel = "INFO"
    log_format: LogFormat = "json"
    otel_enabled: bool = True
    otel_exporter_otlp_endpoint: AnyHttpUrl = AnyHttpUrl("http://localhost:4318/v1/traces")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the process-wide immutable settings instance."""
    return Settings()
