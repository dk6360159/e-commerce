from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel, Field

from app.features.payments.models import PaymentStatus
from app.schemas.common import TimestampedSchema


class PaymentCreate(BaseModel):
    order_id: str


class PaymentVerify(BaseModel):
    payment_id: str
    success: bool = True
    provider_reference: str | None = Field(default=None, max_length=120)


class PaymentRead(TimestampedSchema):
    order_id: str
    user_id: str
    provider: str
    provider_reference: str | None = None
    status: PaymentStatus
    amount: Decimal
    currency: str
