"""Application configuration loaded from environment variables.

No credentials are hardcoded: every value that differs between machines or
environments comes from the process environment, optionally seeded from a
local `.env` file (see `.env.example`).
"""

import secrets
import warnings
from functools import lru_cache
from typing import Annotated, Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict
from sqlalchemy import URL


class Settings(BaseSettings):
    """Runtime settings for the CampusConnect API."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # --- Application -----------------------------------------------------
    PROJECT_NAME: str = "CampusConnect API"
    API_V1_PREFIX: str = "/api/v1"
    ENVIRONMENT: Literal["local", "staging", "production"] = "local"
    DEBUG: bool = False

    # Comma-separated list of allowed browser origins.
    BACKEND_CORS_ORIGINS: Annotated[list[str], NoDecode] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]

    # --- PostgreSQL ------------------------------------------------------
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_USER: str = "campusconnect"
    POSTGRES_PASSWORD: str = ""
    POSTGRES_DB: str = "campusconnect"
    DATABASE_URL: str | None = None

    # --- Security / authentication ---------------------------------------
    # Required outside local development. Generate with:
    #   openssl rand -hex 32
    SECRET_KEY: str = ""
    JWT_ALGORITHM: str = "HS256"
    JWT_ISSUER: str = "campusconnect"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=15, gt=0)
    REFRESH_TOKEN_EXPIRE_DAYS: int = Field(default=30, gt=0)
    EMAIL_VERIFICATION_TOKEN_EXPIRE_HOURS: int = Field(default=24, gt=0)
    PASSWORD_RESET_TOKEN_EXPIRE_HOURS: int = Field(default=2, gt=0)
    PASSWORD_MIN_LENGTH: int = Field(default=8, ge=8)
    PASSWORD_MAX_LENGTH: int = Field(default=128, ge=32)
    FRONTEND_BASE_URL: str = "http://localhost:3000"

    # --- Email delivery ---------------------------------------------------
    # Only a console backend exists today; a real provider plugs in here.
    EMAIL_BACKEND: Literal["console"] = "console"

    @field_validator("BACKEND_CORS_ORIGINS", mode="before")
    @classmethod
    def _split_origins(cls, value: object) -> object:
        """Allow `A,B` syntax in environment variables."""
        if isinstance(value, str) and not value.startswith("["):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def _empty_url_is_unset(cls, value: object) -> object:
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @model_validator(mode="after")
    def _ensure_secret_key(self) -> "Settings":
        """Guarantee a usable signing key.

        Local development generates an ephemeral key (tokens do not survive a
        restart) instead of shipping a default secret. Staging and production
        refuse to start without an explicit key.
        """
        if len(self.SECRET_KEY) >= 32:
            return self

        if self.ENVIRONMENT != "local":
            raise ValueError(
                "SECRET_KEY must be set to at least 32 characters outside local "
                "development. Generate one with: openssl rand -hex 32"
            )

        warnings.warn(
            "SECRET_KEY is not set; using an ephemeral development key. "
            "Tokens are invalidated on restart. Set SECRET_KEY in backend/.env.",
            stacklevel=2,
        )
        self.SECRET_KEY = secrets.token_urlsafe(48)
        return self

    @property
    def database_url(self) -> str:
        """SQLAlchemy connection string.

        `DATABASE_URL` always wins when provided (useful for managed databases
        and CI). Otherwise the URL is assembled from the individual
        `POSTGRES_*` variables, which keeps credentials out of the codebase.
        """
        if self.DATABASE_URL:
            return self.DATABASE_URL

        return URL.create(
            drivername="postgresql+psycopg",
            username=self.POSTGRES_USER,
            password=self.POSTGRES_PASSWORD or None,
            host=self.POSTGRES_HOST,
            port=self.POSTGRES_PORT,
            database=self.POSTGRES_DB,
        ).render_as_string(hide_password=False)


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()


settings = get_settings()
