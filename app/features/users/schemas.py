from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.features.users.models import UserRole
from app.schemas.common import TimestampedSchema


class UserRead(TimestampedSchema):
    email: str
    full_name: str
    phone: str | None = None
    role: UserRole
    is_active: bool
    is_verified: bool
    profile_picture_url: str | None = None


class UserUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    phone: str | None = Field(default=None, max_length=30)
    profile_picture_url: str | None = None


class AddressCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    phone: str = Field(min_length=6, max_length=30)
    line1: str = Field(min_length=3, max_length=255)
    line2: str | None = Field(default=None, max_length=255)
    city: str = Field(min_length=2, max_length=100)
    state: str = Field(min_length=2, max_length=100)
    postal_code: str = Field(min_length=3, max_length=20)
    country: str = Field(default="India", min_length=2, max_length=80)
    is_default: bool = False


class AddressRead(TimestampedSchema):
    user_id: str
    full_name: str
    phone: str
    line1: str
    line2: str | None = None
    city: str
    state: str
    postal_code: str
    country: str
    is_default: bool


class EmailMixin(BaseModel):
    email: str = Field(min_length=5, max_length=255)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()


class UserAdminRead(UserRead):
    last_seen_at: datetime | None = None
