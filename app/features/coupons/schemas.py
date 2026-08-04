from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.schemas.common import TimestampedSchema


class CouponCreate(BaseModel):
    code: str = Field(min_length=2, max_length=80)
    description: str | None = Field(default=None, max_length=255)
    discount_percent: Decimal = Field(gt=0, le=100)
    min_order_amount: Decimal = Field(default=Decimal("0.00"), ge=0)
    max_discount_amount: Decimal | None = Field(default=None, gt=0)
    starts_at: datetime | None = None
    expires_at: datetime | None = None
    max_usage: int | None = Field(default=None, ge=1)
    usage_per_user: int | None = Field(default=None, ge=1)
    is_active: bool = True


class CouponRead(TimestampedSchema):
    code: str
    description: str | None = None
    discount_percent: Decimal
    min_order_amount: Decimal
    max_discount_amount: Decimal | None = None
    starts_at: datetime | None = None
    expires_at: datetime | None = None
    max_usage: int | None = None
    usage_per_user: int | None = None
    used_count: int
    is_active: bool
