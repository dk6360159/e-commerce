from __future__ import annotations

from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.config import get_settings
from app.core.exceptions import Failures
from app.features.cart.models import CartItem, Wishlist
from app.features.products.models import Product
from app.features.users.models import User
from app.features.cart.schemas import ApplyCouponRequest, CartItemCreate, CartItemUpdate
from app.features.coupons.service import CouponService
from app.utils.money import discounted_price, to_money


class WishlistService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def add(self, user: User, product_id: str) -> Wishlist:
        product = self.db.get(Product, product_id)
        if not product or product.deleted_at:
            raise Failures.not_found("Product")
        existing = self.db.scalar(select(Wishlist).where(Wishlist.user_id == user.id, Wishlist.product_id == product_id))
        if existing:
            return existing
        item = Wishlist(user_id=user.id, product_id=product_id)
        self.db.add(item)
        self.db.commit()
        self.db.refresh(item)
        return item

    def list(self, user: User) -> list[Wishlist]:
        return list(
            self.db.scalars(
                select(Wishlist)
                .options(selectinload(Wishlist.product).selectinload(Product.images))
                .where(Wishlist.user_id == user.id)
                .order_by(Wishlist.created_at.desc())
            )
        )

    def delete(self, user: User, wishlist_id: str) -> None:
        item = self.db.scalar(select(Wishlist).where(Wishlist.id == wishlist_id, Wishlist.user_id == user.id))
        if not item:
            raise Failures.not_found("Wishlist item")
        self.db.delete(item)
        self.db.commit()


class CartService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.settings = get_settings()

    def add_item(self, user: User, payload: CartItemCreate) -> dict:
        product = self._active_product(payload.product_id)
        existing = self.db.scalar(select(CartItem).where(CartItem.user_id == user.id, CartItem.product_id == product.id))
        new_quantity = payload.quantity + (existing.quantity if existing else 0)
        self._ensure_stock(product, new_quantity)
        if existing:
            existing.quantity = new_quantity
            existing.coupon_code = None
        else:
            self.db.add(CartItem(user_id=user.id, product_id=product.id, quantity=payload.quantity))
        self.db.commit()
        return self.get_cart(user)

    def update_item(self, user: User, item_id: str, payload: CartItemUpdate) -> dict:
        item = self._cart_item(user.id, item_id)
        self._ensure_stock(item.product, payload.quantity)
        item.quantity = payload.quantity
        item.coupon_code = None
        self.db.commit()
        return self.get_cart(user)

    def remove_item(self, user: User, item_id: str) -> dict:
        item = self._cart_item(user.id, item_id)
        self.db.delete(item)
        self.db.commit()
        return self.get_cart(user)

    def apply_coupon(self, user: User, payload: ApplyCouponRequest) -> dict:
        items = self.items_for_user(user.id)
        if not items:
            raise Failures.validation("Cart is empty")
        subtotal = self._subtotal(items)
        coupon = CouponService(self.db).validate_for_user(payload.code, user.id, subtotal)
        for item in items:
            item.coupon_code = coupon.code
        self.db.commit()
        return self.get_cart(user)

    def get_cart(self, user: User) -> dict:
        items = self.items_for_user(user.id)
        return self._totals(items, user.id)

    def items_for_user(self, user_id: str) -> list[CartItem]:
        return list(
            self.db.scalars(
                select(CartItem)
                .options(selectinload(CartItem.product).selectinload(Product.images))
                .where(CartItem.user_id == user_id)
                .order_by(CartItem.created_at.desc())
            )
        )

    def _totals(self, items: list[CartItem], user_id: str) -> dict:
        subtotal = self._subtotal(items)
        coupon_code = items[0].coupon_code if items and items[0].coupon_code else None
        discount = Decimal("0.00")
        if coupon_code:
            coupon = CouponService(self.db).validate_for_user(coupon_code, user_id, subtotal)
            discount = CouponService(self.db).calculate_discount(coupon, subtotal)
        taxable = max(subtotal - discount, Decimal("0.00"))
        tax = to_money(taxable * self.settings.tax_rate)
        shipping = Decimal("0.00")
        if taxable and taxable < self.settings.free_shipping_min_amount:
            shipping = to_money(self.settings.default_shipping_charge)
        total = to_money(taxable + tax + shipping)
        return {
            "items": [
                {
                    **item.__dict__,
                    "product": item.product,
                    "line_total": self._line_total(item.product, item.quantity),
                }
                for item in items
            ],
            "subtotal": to_money(subtotal),
            "discount_amount": to_money(discount),
            "tax_amount": tax,
            "shipping_amount": shipping,
            "total_amount": total,
            "coupon_code": coupon_code,
        }

    def _subtotal(self, items: list[CartItem]) -> Decimal:
        return to_money(sum((self._line_total(item.product, item.quantity) for item in items), Decimal("0.00")))

    def _line_total(self, product: Product, quantity: int) -> Decimal:
        return to_money(discounted_price(product.price, product.discount_percent) * quantity)

    def _active_product(self, product_id: str) -> Product:
        product = self.db.get(Product, product_id)
        if not product or product.deleted_at or not product.is_active:
            raise Failures.not_found("Product")
        return product

    def _cart_item(self, user_id: str, item_id: str) -> CartItem:
        item = self.db.scalar(
            select(CartItem)
            .options(selectinload(CartItem.product).selectinload(Product.images))
            .where(CartItem.id == item_id, CartItem.user_id == user_id)
        )
        if not item:
            raise Failures.not_found("Cart item")
        return item

    def _ensure_stock(self, product: Product, quantity: int) -> None:
        if product.stock < quantity:
            raise Failures.validation("Requested quantity exceeds available stock")
