from __future__ import annotations

from pydantic import BaseModel, Field

from app.schemas.common import TimestampedSchema
from app.features.products.schemas import ProductRead


class InventoryUpdate(BaseModel):
    product_id: str
    new_stock: int = Field(ge=0)
    reason: str = Field(min_length=2, max_length=255)


class InventoryLogRead(TimestampedSchema):
    product_id: str
    old_stock: int
    new_stock: int
    reason: str
    updated_by_user_id: str | None = None


class InventoryRead(BaseModel):
    product: ProductRead
    stock: int
