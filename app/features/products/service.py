from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.cache import get_cache
from app.core.exceptions import Failures
from app.features.categories.models import Category
from app.features.products.models import Product, ProductImage
from app.features.inventory.models import InventoryLog
from app.features.products.schemas import ProductCreate, ProductImageCreate, ProductUpdate
from app.utils.slugs import slugify


class ProductService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.cache = get_cache()

    def create(self, payload: ProductCreate, actor_id: str | None = None) -> Product:
        if not self.db.get(Category, payload.category_id):
            raise Failures.not_found("Category")
        data = payload.model_dump(exclude={"images"})
        data["slug"] = self._unique_slug(data.get("slug") or data["name"])
        product = Product(**data)
        self.db.add(product)
        self.db.flush()
        for image in payload.images:
            self.db.add(ProductImage(product_id=product.id, **image.model_dump()))
        if product.stock:
            self.db.add(
                InventoryLog(
                    product_id=product.id,
                    old_stock=0,
                    new_stock=product.stock,
                    reason="Initial stock",
                    updated_by_user_id=actor_id,
                )
            )
        self.db.commit()
        self.db.refresh(product)
        self.cache.delete_pattern("products:*")
        return product

    def list(
        self,
        *,
        page: int,
        limit: int,
        search: str | None = None,
        category: str | None = None,
        brand: str | None = None,
        min_price: Decimal | None = None,
        max_price: Decimal | None = None,
        sort: str | None = None,
        featured: bool | None = None,
    ) -> tuple[list[Product], int]:
        stmt = (
            select(Product)
            .options(selectinload(Product.images))
            .where(Product.deleted_at.is_(None), Product.is_active.is_(True))
        )
        if search:
            pattern = f"%{search.strip()}%"
            stmt = stmt.where(or_(Product.name.ilike(pattern), Product.description.ilike(pattern), Product.brand.ilike(pattern)))
        if category:
            category_obj = self.db.scalar(select(Category).where(or_(Category.id == category, Category.slug == category)))
            if category_obj:
                stmt = stmt.where(Product.category_id == category_obj.id)
            else:
                return [], 0
        if brand:
            stmt = stmt.where(Product.brand.ilike(f"%{brand.strip()}%"))
        if min_price is not None:
            stmt = stmt.where(Product.price >= min_price)
        if max_price is not None:
            stmt = stmt.where(Product.price <= max_price)
        if featured is not None:
            stmt = stmt.where(Product.is_featured.is_(featured))
        stmt = self._apply_sort(stmt, sort)
        total = int(self.db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0)
        items = list(self.db.scalars(stmt.offset((page - 1) * limit).limit(limit)).all())
        return items, total

    def get(self, product_id: str) -> Product:
        product = self.db.scalar(
            select(Product)
            .options(selectinload(Product.images), selectinload(Product.category))
            .where(Product.id == product_id, Product.deleted_at.is_(None))
        )
        if not product:
            raise Failures.not_found("Product")
        return product

    def update(self, product_id: str, payload: ProductUpdate, actor_id: str | None = None) -> Product:
        product = self.get(product_id)
        data = payload.model_dump(exclude_unset=True)
        if data.get("category_id") and not self.db.get(Category, data["category_id"]):
            raise Failures.not_found("Category")
        if "slug" in data or "name" in data:
            data["slug"] = self._unique_slug(data.get("slug") or data.get("name") or product.name, product.id)
        old_stock = product.stock
        for key, value in data.items():
            setattr(product, key, value)
        if "stock" in data and data["stock"] != old_stock:
            self.db.add(
                InventoryLog(
                    product_id=product.id,
                    old_stock=old_stock,
                    new_stock=product.stock,
                    reason="Product stock update",
                    updated_by_user_id=actor_id,
                )
            )
        self.db.commit()
        self.db.refresh(product)
        self.cache.delete_pattern("products:*")
        return product

    def soft_delete(self, product_id: str) -> None:
        product = self.get(product_id)
        product.deleted_at = datetime.now(timezone.utc)
        product.is_active = False
        self.db.commit()
        self.cache.delete_pattern("products:*")

    def add_image(self, product_id: str, payload: ProductImageCreate) -> ProductImage:
        self.get(product_id)
        image = ProductImage(product_id=product_id, **payload.model_dump())
        self.db.add(image)
        self.db.commit()
        self.db.refresh(image)
        self.cache.delete_pattern(f"products:*{product_id}*")
        return image

    def delete_image(self, image_id: str) -> None:
        image = self.db.get(ProductImage, image_id)
        if not image:
            raise Failures.not_found("Product image")
        self.db.delete(image)
        self.db.commit()
        self.cache.delete_pattern("products:*")

    def related(self, product_id: str, limit: int = 8) -> list[Product]:
        product = self.get(product_id)
        return list(
            self.db.scalars(
                select(Product)
                .options(selectinload(Product.images))
                .where(
                    Product.category_id == product.category_id,
                    Product.id != product.id,
                    Product.deleted_at.is_(None),
                    Product.is_active.is_(True),
                )
                .limit(limit)
            )
        )

    def _apply_sort(self, stmt, sort: str | None):
        if sort == "price":
            return stmt.order_by(Product.price.asc())
        if sort == "-price":
            return stmt.order_by(Product.price.desc())
        if sort == "rating":
            return stmt.order_by(Product.rating_avg.desc())
        if sort == "latest" or sort == "-created_at":
            return stmt.order_by(Product.created_at.desc())
        return stmt.order_by(Product.created_at.desc())

    def _unique_slug(self, value: str, current_id: str | None = None) -> str:
        base = slugify(value)
        slug = base
        counter = 2
        while True:
            existing = self.db.scalar(select(Product).where(Product.slug == slug))
            if not existing or existing.id == current_id:
                return slug
            slug = f"{base}-{counter}"
            counter += 1
