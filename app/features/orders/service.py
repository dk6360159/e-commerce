from __future__ import annotations

import secrets
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import AppException, Failures
from app.features.coupons.models import CouponRedemption
from app.features.products.models import Product
from app.features.inventory.models import InventoryLog
from app.features.orders.models import Order, OrderItem, OrderStatus
from app.features.users.models import Address, User
from app.features.orders.schemas import OrderCreate
from app.features.cart.service import CartService
from app.features.coupons.service import CouponService


class OrderService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, user: User, payload: OrderCreate) -> Order:
        try:
            if payload.address_id:
                address = self.db.scalar(select(Address).where(Address.id == payload.address_id, Address.user_id == user.id))
                if not address:
                    raise Failures.not_found("Address")
            cart_service = CartService(self.db)
            items = cart_service.items_for_user(user.id)
            if not items:
                raise Failures.validation("Cart is empty")
            product_ids = [item.product_id for item in items]
            products = {
                product.id: product
                for product in self.db.scalars(select(Product).where(Product.id.in_(product_ids)).with_for_update()).all()
            }
            for item in items:
                product = products[item.product_id]
                if product.stock < item.quantity:
                    raise Failures.validation(f"Insufficient stock for {product.name}")
                item.product = product
            totals = cart_service._totals(items, user.id)
            order = Order(
                order_number=self._order_number(),
                user_id=user.id,
                address_id=payload.address_id,
                status=OrderStatus.PENDING.value,
                payment_status="pending",
                subtotal=totals["subtotal"],
                discount_amount=totals["discount_amount"],
                tax_amount=totals["tax_amount"],
                shipping_amount=totals["shipping_amount"],
                total_amount=totals["total_amount"],
                coupon_code=totals["coupon_code"],
                notes=payload.notes,
            )
            self.db.add(order)
            self.db.flush()
            for item in items:
                product = products[item.product_id]
                line_total = cart_service._line_total(product, item.quantity)
                self.db.add(
                    OrderItem(
                        order_id=order.id,
                        product_id=product.id,
                        product_name=product.name,
                        sku=product.sku,
                        quantity=item.quantity,
                        unit_price=product.price,
                        discount_percent=product.discount_percent,
                        total_price=line_total,
                    )
                )
                old_stock = product.stock
                product.stock -= item.quantity
                self.db.add(
                    InventoryLog(
                        product_id=product.id,
                        old_stock=old_stock,
                        new_stock=product.stock,
                        reason=f"Order {order.order_number}",
                        updated_by_user_id=user.id,
                    )
                )
            if order.coupon_code:
                coupon = CouponService(self.db).validate_for_user(order.coupon_code, user.id, order.subtotal)
                coupon.used_count += 1
                self.db.add(CouponRedemption(coupon_id=coupon.id, user_id=user.id, order_id=order.id))
            for item in items:
                self.db.delete(item)
            self.db.commit()
            return self.get_for_user(user, order.id)
        except AppException:
            self.db.rollback()
            raise
        except Exception:
            self.db.rollback()
            raise

    def list_for_user(self, user: User) -> list[Order]:
        return list(
            self.db.scalars(
                select(Order)
                .options(selectinload(Order.items))
                .where(Order.user_id == user.id)
                .order_by(Order.created_at.desc())
            )
        )

    def get_for_user(self, user: User, order_id: str) -> Order:
        order = self.db.scalar(
            select(Order).options(selectinload(Order.items)).where(Order.id == order_id, Order.user_id == user.id)
        )
        if not order:
            raise Failures.not_found("Order")
        return order

    def cancel(self, user: User, order_id: str) -> Order:
        order = self.get_for_user(user, order_id)
        if order.status not in {OrderStatus.PENDING.value, OrderStatus.CONFIRMED.value}:
            raise Failures.validation("Order cannot be cancelled at this stage")
        order.status = OrderStatus.CANCELLED.value
        for item in order.items:
            product = self.db.get(Product, item.product_id)
            if product:
                old_stock = product.stock
                product.stock += item.quantity
                self.db.add(
                    InventoryLog(
                        product_id=product.id,
                        old_stock=old_stock,
                        new_stock=product.stock,
                        reason=f"Cancelled order {order.order_number}",
                        updated_by_user_id=user.id,
                    )
                )
        self.db.commit()
        self.db.refresh(order)
        return order

    def update_status(self, order_id: str, status: OrderStatus) -> Order:
        order = self.db.scalar(select(Order).options(selectinload(Order.items)).where(Order.id == order_id))
        if not order:
            raise Failures.not_found("Order")
        order.status = status.value
        self.db.commit()
        self.db.refresh(order)
        return order

    def list_all(self, *, limit: int = 100) -> list[Order]:
        return list(self.db.scalars(select(Order).options(selectinload(Order.items)).order_by(Order.created_at.desc()).limit(limit)))

    def _order_number(self) -> str:
        return f"ORD-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{secrets.token_hex(4).upper()}"
