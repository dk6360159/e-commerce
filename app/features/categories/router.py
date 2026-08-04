from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.cache import get_cache
from app.core.dependencies import AdminUser
from app.db.session import get_db
from app.features.categories.schemas import CategoryCreate, CategoryRead, CategoryUpdate
from app.schemas.common import MessageResponse
from app.features.categories.service import CategoryService

router = APIRouter(prefix="/categories", tags=["Categories"])


@router.post("", response_model=CategoryRead, status_code=status.HTTP_201_CREATED)
def create_category(payload: CategoryCreate, _: AdminUser, db: Session = Depends(get_db)):
    return CategoryService(db).create(payload)


@router.get("", response_model=list[CategoryRead])
def list_categories(db: Session = Depends(get_db)):
    cache = get_cache()
    cached = cache.get_json("categories:list")
    if cached:
        return cached
    items = CategoryService(db).list()
    payload = [CategoryRead.model_validate(item).model_dump(mode="json") for item in items]
    cache.set_json("categories:list", payload)
    return payload


@router.put("/{category_id}", response_model=CategoryRead)
def update_category(category_id: str, payload: CategoryUpdate, _: AdminUser, db: Session = Depends(get_db)):
    return CategoryService(db).update(category_id, payload)


@router.delete("/{category_id}", response_model=MessageResponse)
def delete_category(category_id: str, _: AdminUser, db: Session = Depends(get_db)):
    CategoryService(db).delete(category_id)
    return {"message": "Category deleted"}
