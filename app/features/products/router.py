from __future__ import annotations

import json
from decimal import Decimal

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.cache import get_cache
from app.core.dependencies import AdminUser
from app.db.session import get_db
from app.schemas.common import MessageResponse, PaginatedResponse
from app.features.products.schemas import ProductCreate, ProductDetail, ProductImageCreate, ProductImageRead, ProductListItem, ProductRead, ProductUpdate
from app.features.products.service import ProductService

router = APIRouter(prefix="/products", tags=["Products"])


@router.post("", response_model=ProductRead, status_code=status.HTTP_201_CREATED)
def create_product(payload: ProductCreate, admin: AdminUser, db: Session = Depends(get_db)):
    return ProductService(db).create(payload, actor_id=admin.id)


@router.get("", response_model=PaginatedResponse[ProductListItem])
def list_products(
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    search: str | None = None,
    category: str | None = None,
    brand: str | None = None,
    min_price: Decimal | None = Query(default=None, ge=0),
    max_price: Decimal | None = Query(default=None, ge=0),
    sort: str | None = Query(default=None, pattern="^(price|-price|rating|latest|-created_at)$"),
    db: Session = Depends(get_db),
):
    cache = get_cache()
    cache_key = "products:list:" + json.dumps(
        {
            "page": page,
            "limit": limit,
            "search": search,
            "category": category,
            "brand": brand,
            "min_price": str(min_price) if min_price is not None else None,
            "max_price": str(max_price) if max_price is not None else None,
            "sort": sort,
        },
        sort_keys=True,
    )
    cached = cache.get_json(cache_key)
    if cached:
        return cached
    items, total = ProductService(db).list(
        page=page,
        limit=limit,
        search=search,
        category=category,
        brand=brand,
        min_price=min_price,
        max_price=max_price,
        sort=sort,
    )
    response = {"items": items, "total": total, "page": page, "limit": limit}
    payload = PaginatedResponse[ProductListItem].model_validate(response).model_dump(mode="json")
    cache.set_json(cache_key, payload)
    return payload


@router.get("/featured", response_model=list[ProductListItem])
def featured_products(limit: int = Query(default=12, ge=1, le=50), db: Session = Depends(get_db)):
    items, _ = ProductService(db).list(page=1, limit=limit, featured=True, sort="latest")
    return items


@router.get("/latest", response_model=list[ProductListItem])
def latest_products(limit: int = Query(default=12, ge=1, le=50), db: Session = Depends(get_db)):
    items, _ = ProductService(db).list(page=1, limit=limit, sort="latest")
    return items


@router.get("/{product_id}", response_model=ProductDetail)
def product_detail(product_id: str, db: Session = Depends(get_db)):
    cache = get_cache()
    cache_key = f"products:detail:{product_id}"
    cached = cache.get_json(cache_key)
    if cached:
        return cached
    product = ProductService(db).get(product_id)
    payload = ProductDetail.model_validate(product).model_dump(mode="json")
    cache.set_json(cache_key, payload)
    return payload


@router.get("/{product_id}/related", response_model=list[ProductListItem])
def related_products(product_id: str, limit: int = Query(default=8, ge=1, le=30), db: Session = Depends(get_db)):
    return ProductService(db).related(product_id, limit)


@router.put("/{product_id}", response_model=ProductRead)
def update_product(product_id: str, payload: ProductUpdate, admin: AdminUser, db: Session = Depends(get_db)):
    return ProductService(db).update(product_id, payload, actor_id=admin.id)


@router.delete("/{product_id}", response_model=MessageResponse)
def delete_product(product_id: str, _: AdminUser, db: Session = Depends(get_db)):
    ProductService(db).soft_delete(product_id)
    return {"message": "Product deleted"}


@router.post("/{product_id}/images", response_model=ProductImageRead, status_code=status.HTTP_201_CREATED)
def add_product_image(product_id: str, payload: ProductImageCreate, _: AdminUser, db: Session = Depends(get_db)):
    return ProductService(db).add_image(product_id, payload)


@router.delete("/images/{image_id}", response_model=MessageResponse)
def delete_product_image(image_id: str, _: AdminUser, db: Session = Depends(get_db)):
    ProductService(db).delete_image(image_id)
    return {"message": "Product image deleted"}
