from __future__ import annotations

from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import Failures
from app.features.products.models import Product
from app.features.orders.models import Order, OrderItem, OrderStatus
from app.features.reviews.models import Review
from app.features.users.models import User
from app.features.reviews.schemas import ReviewCreate, ReviewUpdate
from app.utils.money import to_money


class ReviewService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, user: User, payload: ReviewCreate) -> Review:
        self._assert_purchased(user.id, payload.product_id)
        existing = self.db.scalar(select(Review).where(Review.user_id == user.id, Review.product_id == payload.product_id))
        if existing:
            raise Failures.conflict("You already reviewed this product")
        review = Review(user_id=user.id, **payload.model_dump())
        self.db.add(review)
        self.db.flush()
        self._recalculate_product_rating(payload.product_id)
        self.db.commit()
        self.db.refresh(review)
        return review

    def list_for_product(self, product_id: str) -> list[Review]:
        return list(self.db.scalars(select(Review).where(Review.product_id == product_id).order_by(Review.created_at.desc())))

    def update(self, user: User, review_id: str, payload: ReviewUpdate) -> Review:
        review = self.db.scalar(select(Review).where(Review.id == review_id, Review.user_id == user.id))
        if not review:
            raise Failures.not_found("Review")
        for key, value in payload.model_dump(exclude_unset=True).items():
            setattr(review, key, value)
        self._recalculate_product_rating(review.product_id)
        self.db.commit()
        self.db.refresh(review)
        return review

    def delete(self, user: User, review_id: str) -> None:
        review = self.db.scalar(select(Review).where(Review.id == review_id, Review.user_id == user.id))
        if not review:
            raise Failures.not_found("Review")
        product_id = review.product_id
        self.db.delete(review)
        self.db.flush()
        self._recalculate_product_rating(product_id)
        self.db.commit()

    def _assert_purchased(self, user_id: str, product_id: str) -> None:
        purchased = self.db.scalar(
            select(OrderItem.id)
            .join(Order, Order.id == OrderItem.order_id)
            .where(
                Order.user_id == user_id,
                OrderItem.product_id == product_id,
                Order.status.in_([OrderStatus.PAID.value, OrderStatus.SHIPPED.value, OrderStatus.DELIVERED.value]),
            )
        )
        if not purchased:
            raise Failures.forbidden("You can review only purchased products")

    def _recalculate_product_rating(self, product_id: str) -> None:
        product = self.db.get(Product, product_id)
        if not product:
            return
        avg_rating, count = self.db.execute(
            select(func.avg(Review.rating), func.count(Review.id)).where(Review.product_id == product_id)
        ).one()
        product.rating_count = int(count or 0)
        product.rating_avg = to_money(Decimal(str(avg_rating or 0)))
