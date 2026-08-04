from __future__ import annotations

from decimal import Decimal
from functools import lru_cache
from typing import Any

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Scalable E-Commerce API"
    api_version: str = "1.0.0"
    api_prefix: str = "/api/v1"
    environment: str = "development"
    debug: bool = False

    database_url: str | None = None
    database_hostname: str = "localhost"
    database_port: int = 5432
    database_username: str = "postgres"
    database_password: str = "postgres"
    database_name: str = "ecommerce"
    auto_create_tables: bool = False

    redis_url: str | None = None
    cache_ttl_seconds: int = 300

    secret_key: str = "change-me-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 14
    password_reset_expire_minutes: int = 15
    allow_first_user_admin: bool = True

    tax_rate: Decimal = Decimal("0.18")
    default_shipping_charge: Decimal = Decimal("0.00")
    free_shipping_min_amount: Decimal = Decimal("999.00")

    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_email: str | None = None
    smtp_app_password: str | None = None

    upload_dir: str = "uploads"
    storage_backend: str = "local"
    max_upload_size_mb: int = 10
    allowed_upload_content_types: list[str] = Field(
        default_factory=lambda: ["image/jpeg", "image/png", "image/webp", "image/gif"]
    )

    aws_access_key_id: str | None = None
    aws_secret_access_key: str | None = None
    aws_session_token: str | None = None
    aws_region: str = "ap-south-1"
    s3_bucket_name: str | None = None
    s3_endpoint_url: str | None = None
    s3_public_base_url: str | None = None
    s3_key_prefix: str = "ecommerce/uploads"
    s3_presign_expire_seconds: int = 900
    s3_acl: str | None = None

    allowed_origins: list[str] = Field(default_factory=lambda: ["*"])

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    @field_validator("allowed_origins", "allowed_upload_content_types", mode="before")
    @classmethod
    def parse_csv_list(cls, value: Any) -> Any:
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value

    @field_validator("debug", mode="before")
    @classmethod
    def parse_debug(cls, value: Any) -> Any:
        if isinstance(value, str):
            normalized = value.strip().lower()
            if normalized in {"release", "prod", "production", "false", "0", "no"}:
                return False
            if normalized in {"debug", "dev", "development", "true", "1", "yes"}:
                return True
        return value

    @property
    def sqlalchemy_database_url(self) -> str:
        if self.database_url:
            return self.database_url
        return (
            "postgresql+psycopg://"
            f"{self.database_username}:{self.database_password}"
            f"@{self.database_hostname}:{self.database_port}/{self.database_name}"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()


