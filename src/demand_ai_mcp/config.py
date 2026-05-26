"""Configuration for the Demand AI MCP server.

All settings are loaded from environment variables (or a ``.env`` file in the
working directory) using ``pydantic-settings``. Secrets MUST NOT be hardcoded
anywhere else in the codebase; everything flows through :class:`Settings`.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration loaded from environment / .env.

    Attributes:
        demand_ai_base_url: Base URL of the FastAPI app (no trailing slash).
        demand_ai_username: Username used to obtain a JWT via ``POST /auth/login``.
        demand_ai_password: Password used to obtain a JWT via ``POST /auth/login``.
        demand_ai_http_timeout: Per-request HTTP timeout in seconds.
        demand_ai_max_retries: Max retries for transient failures.
        demand_ai_cache_ttl: Default TTL (seconds) for cached resources.
        log_level: Python logging level (DEBUG/INFO/WARNING/ERROR).
        log_format: ``json`` for machine logs, ``console`` for human-readable.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    demand_ai_base_url: str = Field(
        default="http://localhost:8000",
        description="Base URL of the ZS Demand AI FastAPI application.",
    )
    demand_ai_username: str | None = Field(
        default=None,
        description="Service-account username for POST /auth/login.",
    )
    demand_ai_password: SecretStr | None = Field(
        default=None,
        description="Service-account password for POST /auth/login.",
    )
    demand_ai_http_timeout: float = Field(
        default=30.0,
        ge=1.0,
        le=600.0,
        description="HTTP request timeout, seconds.",
    )
    demand_ai_max_retries: int = Field(
        default=3,
        ge=0,
        le=10,
        description="Max retry attempts on transient errors (5xx / network).",
    )
    demand_ai_cache_ttl: int = Field(
        default=60,
        ge=0,
        le=3600,
        description="TTL (seconds) for cached MCP resources.",
    )
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = Field(
        default="INFO",
        description="Logging verbosity.",
    )
    log_format: Literal["json", "console"] = Field(
        default="json",
        description="Logging output style.",
    )

    @property
    def base_url(self) -> str:
        """Normalized base URL (no trailing slash)."""
        return self.demand_ai_base_url.rstrip("/")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a process-wide cached :class:`Settings` instance."""
    return Settings()
