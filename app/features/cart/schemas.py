from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel, Field

from app.schemas.common import TimestampedSchema
from app.features.products.schemas import ProductRead


class WishlistCreate(BaseModel):
    product_id: str


class WishlistRead(TimestampedSchema):
    user_id: str
    product_id: str
    product: ProductRead | None = None


class CartItemCreate(BaseModel):
    product_id: str
    quantity: int = Field(default=1, ge=1, le=999)


class CartItemUpdate(BaseModel):
    quantity: int = Field(ge=1, le=999)


class CartItemRead(TimestampedSchema):
    product_id: str
    quantity: int
    coupon_code: str | None = None
    product: ProductRead
    line_total: Decimal


class ApplyCouponRequest(BaseModel):
    code: str = Field(min_length=2, max_length=80)


class CartRead(BaseModel):
    items: list[CartItemRead]
    subtotal: Decimal
    discount_amount: Decimal
    tax_amount: Decimal
    shipping_amount: Decimal
    total_amount: Decimal
    coupon_code: str | None = None
