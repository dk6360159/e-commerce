from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel


class DashboardMetrics(BaseModel):
    total_users: int
    total_orders: int
    total_revenue: Decimal
    pending_orders: int
    cancelled_orders: int
    low_stock_products: int


class RevenueReport(BaseModel):
    total_revenue: Decimal
    paid_orders: int
