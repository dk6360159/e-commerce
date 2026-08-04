from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.cache import get_cache
from app.core.exceptions import Failures
from app.features.categories.models import Category
from app.features.categories.schemas import CategoryCreate, CategoryUpdate
from app.utils.slugs import slugify


class CategoryService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.cache = get_cache()

    def create(self, payload: CategoryCreate) -> Category:
        data = payload.model_dump()
        data["slug"] = self._unique_slug(data.get("slug") or data["name"])
        if data.get("parent_id") and not self.db.get(Category, data["parent_id"]):
            raise Failures.not_found("Parent category")
        category = Category(**data)
        self.db.add(category)
        self.db.commit()
        self.db.refresh(category)
        self.cache.delete_pattern("categories:*")
        return category

    def list(self) -> list[Category]:
        return list(self.db.scalars(select(Category).order_by(Category.name.asc())))

    def update(self, category_id: str, payload: CategoryUpdate) -> Category:
        category = self.db.get(Category, category_id)
        if not category:
            raise Failures.not_found("Category")
        data = payload.model_dump(exclude_unset=True)
        if "slug" in data or "name" in data:
            data["slug"] = self._unique_slug(data.get("slug") or data.get("name") or category.name, category_id)
        if data.get("parent_id") == category_id:
            raise Failures.validation("Category cannot be its own parent")
        if data.get("parent_id") and not self.db.get(Category, data["parent_id"]):
            raise Failures.not_found("Parent category")
        for key, value in data.items():
            setattr(category, key, value)
        self.db.commit()
        self.db.refresh(category)
        self.cache.delete_pattern("categories:*")
        self.cache.delete_pattern("products:*")
        return category

    def delete(self, category_id: str) -> None:
        category = self.db.get(Category, category_id)
        if not category:
            raise Failures.not_found("Category")
        self.db.delete(category)
        self.db.commit()
        self.cache.delete_pattern("categories:*")
        self.cache.delete_pattern("products:*")

    def _unique_slug(self, value: str, current_id: str | None = None) -> str:
        base = slugify(value)
        slug = base
        counter = 2
        while True:
            existing = self.db.scalar(select(Category).where(Category.slug == slug))
            if not existing or existing.id == current_id:
                return slug
            slug = f"{base}-{counter}"
            counter += 1
