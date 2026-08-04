from __future__ import annotations

from datetime import timezone
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import Failures
from app.core.security import utcnow
from app.features.coupons.models import Coupon, CouponRedemption
from app.features.coupons.schemas import CouponCreate
from app.utils.money import to_money


class CouponService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, payload: CouponCreate) -> Coupon:
        code = payload.code.upper()
        if self.db.scalar(select(Coupon).where(Coupon.code == code)):
            raise Failures.conflict("Coupon code already exists")
        coupon = Coupon(**payload.model_dump(exclude={"code"}), code=code)
        self.db.add(coupon)
        self.db.commit()
        self.db.refresh(coupon)
        return coupon

    def list(self) -> list[Coupon]:
        return list(self.db.scalars(select(Coupon).order_by(Coupon.created_at.desc())))

    def validate_for_user(self, code: str, user_id: str, subtotal: Decimal) -> Coupon:
        coupon = self.db.scalar(select(Coupon).where(Coupon.code == code.upper()))
        if not coupon or not coupon.is_active:
            raise Failures.validation("Coupon is not valid")
        now = utcnow()
        if coupon.starts_at:
            starts_at = coupon.starts_at if coupon.starts_at.tzinfo else coupon.starts_at.replace(tzinfo=timezone.utc)
            if starts_at > now:
                raise Failures.validation("Coupon is not active yet")
        if coupon.expires_at:
            expires_at = coupon.expires_at if coupon.expires_at.tzinfo else coupon.expires_at.replace(tzinfo=timezone.utc)
            if expires_at < now:
                raise Failures.validation("Coupon has expired")
        if subtotal < coupon.min_order_amount:
            raise Failures.validation("Cart total is below coupon minimum order amount")
        if coupon.max_usage is not None and coupon.used_count >= coupon.max_usage:
            raise Failures.validation("Coupon usage limit reached")
        if coupon.usage_per_user is not None:
            used_by_user = int(
                self.db.scalar(
                    select(func.count())
                    .select_from(CouponRedemption)
                    .where(CouponRedemption.coupon_id == coupon.id, CouponRedemption.user_id == user_id)
                )
                or 0
            )
            if used_by_user >= coupon.usage_per_user:
                raise Failures.validation("Coupon usage limit reached for this user")
        return coupon

    def calculate_discount(self, coupon: Coupon, subtotal: Decimal) -> Decimal:
        discount = to_money(subtotal * (coupon.discount_percent / Decimal("100")))
        if coupon.max_discount_amount is not None:
            discount = min(discount, coupon.max_discount_amount)
        return to_money(discount)
