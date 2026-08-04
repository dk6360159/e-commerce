from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel, Field

from app.features.categories.schemas import CategoryRead
from app.schemas.common import TimestampedSchema


class ProductImageCreate(BaseModel):
    url: str
    alt_text: str | None = Field(default=None, max_length=180)
    position: int = Field(default=0, ge=0)


class ProductImageRead(TimestampedSchema):
    product_id: str
    url: str
    alt_text: str | None = None
    position: int


class ProductCreate(BaseModel):
    name: str = Field(min_length=2, max_length=180)
    slug: str | None = Field(default=None, max_length=220)
    description: str | None = None
    category_id: str
    brand: str | None = Field(default=None, max_length=120)
    sku: str | None = Field(default=None, max_length=80)
    price: Decimal = Field(gt=0)
    discount_percent: Decimal = Field(default=Decimal("0.00"), ge=0, le=100)
    stock: int = Field(default=0, ge=0)
    is_active: bool = True
    is_featured: bool = False
    images: list[ProductImageCreate] = Field(default_factory=list)


class ProductUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=180)
    slug: str | None = Field(default=None, max_length=220)
    description: str | None = None
    category_id: str | None = None
    brand: str | None = Field(default=None, max_length=120)
    sku: str | None = Field(default=None, max_length=80)
    price: Decimal | None = Field(default=None, gt=0)
    discount_percent: Decimal | None = Field(default=None, ge=0, le=100)
    stock: int | None = Field(default=None, ge=0)
    is_active: bool | None = None
    is_featured: bool | None = None


class ProductRead(TimestampedSchema):
    name: str
    slug: str
    description: str | None = None
    category_id: str
    brand: str | None = None
    sku: str | None = None
    price: Decimal
    discount_percent: Decimal
    stock: int
    rating_avg: Decimal
    rating_count: int
    is_active: bool
    is_featured: bool
    images: list[ProductImageRead] = []


class ProductDetail(ProductRead):
    category: CategoryRead | None = None


class ProductListItem(ProductRead):
    pass
