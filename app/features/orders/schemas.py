from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel

from app.features.orders.models import OrderStatus
from app.schemas.common import TimestampedSchema


class OrderCreate(BaseModel):
    address_id: str | None = None
    notes: str | None = None


class OrderItemRead(TimestampedSchema):
    product_id: str
    product_name: str
    sku: str | None = None
    quantity: int
    unit_price: Decimal
    discount_percent: Decimal
    total_price: Decimal


class OrderRead(TimestampedSchema):
    order_number: str
    user_id: str
    address_id: str | None = None
    status: OrderStatus
    payment_status: str
    subtotal: Decimal
    discount_amount: Decimal
    tax_amount: Decimal
    shipping_amount: Decimal
    total_amount: Decimal
    coupon_code: str | None = None
    notes: str | None = None
    items: list[OrderItemRead] = []


class OrderStatusUpdate(BaseModel):
    status: OrderStatus
