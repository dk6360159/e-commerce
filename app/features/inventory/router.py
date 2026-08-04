from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.dependencies import AdminUser
from app.db.session import get_db
from app.features.inventory.schemas import InventoryLogRead, InventoryRead, InventoryUpdate
from app.features.products.schemas import ProductRead
from app.features.inventory.service import InventoryService

router = APIRouter(prefix="/inventory", tags=["Inventory"])


@router.patch("/update", response_model=ProductRead)
def update_stock(payload: InventoryUpdate, admin: AdminUser, db: Session = Depends(get_db)):
    return InventoryService(db).update_stock(admin, payload)


@router.get("", response_model=list[InventoryRead])
def list_inventory(_: AdminUser, db: Session = Depends(get_db)):
    return [{"product": product, "stock": product.stock} for product in InventoryService(db).list_inventory()]


@router.get("/logs", response_model=list[InventoryLogRead])
def inventory_logs(_: AdminUser, limit: int = Query(default=100, ge=1, le=500), db: Session = Depends(get_db)):
    return InventoryService(db).logs(limit=limit)


@router.get("/low-stock", response_model=list[ProductRead])
def low_stock(_: AdminUser, threshold: int = Query(default=10, ge=0), db: Session = Depends(get_db)):
    return InventoryService(db).low_stock(threshold)
