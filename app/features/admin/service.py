from __future__ import annotations

from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.features.products.models import Product
from app.features.orders.models import Order, OrderStatus
from app.features.users.models import User
from app.features.admin.schemas import DashboardMetrics, RevenueReport
from app.utils.money import to_money


class AdminService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def dashboard(self) -> DashboardMetrics:
        total_users = int(self.db.scalar(select(func.count()).select_from(User)) or 0)
        total_orders = int(self.db.scalar(select(func.count()).select_from(Order)) or 0)
        total_revenue = self.db.scalar(
            select(func.coalesce(func.sum(Order.total_amount), 0)).where(Order.payment_status == "success")
        )
        pending_orders = int(self.db.scalar(select(func.count()).select_from(Order).where(Order.status == OrderStatus.PENDING.value)) or 0)
        cancelled_orders = int(
            self.db.scalar(select(func.count()).select_from(Order).where(Order.status == OrderStatus.CANCELLED.value)) or 0
        )
        low_stock_products = int(
            self.db.scalar(select(func.count()).select_from(Product).where(Product.deleted_at.is_(None), Product.stock <= 10)) or 0
        )
        return DashboardMetrics(
            total_users=total_users,
            total_orders=total_orders,
            total_revenue=to_money(Decimal(str(total_revenue or 0))),
            pending_orders=pending_orders,
            cancelled_orders=cancelled_orders,
            low_stock_products=low_stock_products,
        )

    def revenue(self) -> RevenueReport:
        total_revenue, paid_orders = self.db.execute(
            select(func.coalesce(func.sum(Order.total_amount), 0), func.count(Order.id)).where(Order.payment_status == "success")
        ).one()
        return RevenueReport(total_revenue=to_money(Decimal(str(total_revenue or 0))), paid_orders=int(paid_orders or 0))
