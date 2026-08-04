from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.dependencies import AdminUser
from app.db.session import get_db
from app.features.admin.schemas import DashboardMetrics, RevenueReport
from app.features.orders.schemas import OrderRead, OrderStatusUpdate
from app.features.products.schemas import ProductRead
from app.features.admin.service import AdminService
from app.features.inventory.service import InventoryService
from app.features.orders.service import OrderService
from app.features.products.service import ProductService

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("/dashboard", response_model=DashboardMetrics)
def dashboard(_: AdminUser, db: Session = Depends(get_db)):
    return AdminService(db).dashboard()


@router.get("/revenue", response_model=RevenueReport)
def revenue(_: AdminUser, db: Session = Depends(get_db)):
    return AdminService(db).revenue()


@router.get("/orders", response_model=list[OrderRead])
def admin_orders(_: AdminUser, limit: int = Query(default=100, ge=1, le=500), db: Session = Depends(get_db)):
    return OrderService(db).list_all(limit=limit)


@router.patch("/orders/{order_id}/status", response_model=OrderRead)
def update_order_status(order_id: str, payload: OrderStatusUpdate, _: AdminUser, db: Session = Depends(get_db)):
    return OrderService(db).update_status(order_id, payload.status)


@router.get("/products", response_model=list[ProductRead])
def admin_products(_: AdminUser, db: Session = Depends(get_db)):
    items, _ = ProductService(db).list(page=1, limit=100)
    return items


@router.get("/low-stock-products", response_model=list[ProductRead])
def low_stock_products(_: AdminUser, db: Session = Depends(get_db)):
    return InventoryService(db).low_stock(10)
