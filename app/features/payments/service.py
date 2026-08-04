from __future__ import annotations

import json
import secrets

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import Failures
from app.features.orders.models import Order, OrderStatus
from app.features.payments.models import Payment, PaymentStatus
from app.features.users.models import User
from app.features.payments.schemas import PaymentVerify


class PaymentService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, user: User, order_id: str) -> Payment:
        order = self.db.scalar(select(Order).where(Order.id == order_id, Order.user_id == user.id))
        if not order:
            raise Failures.not_found("Order")
        payment = Payment(
            order_id=order.id,
            user_id=user.id,
            provider="mock",
            provider_reference=f"mock_{secrets.token_hex(10)}",
            status=PaymentStatus.PENDING.value,
            amount=order.total_amount,
        )
        self.db.add(payment)
        self.db.commit()
        self.db.refresh(payment)
        return payment

    def verify(self, user: User, payload: PaymentVerify) -> Payment:
        payment = self.db.scalar(select(Payment).where(Payment.id == payload.payment_id, Payment.user_id == user.id))
        if not payment:
            raise Failures.not_found("Payment")
        order = self.db.get(Order, payment.order_id)
        payment.status = PaymentStatus.SUCCESS.value if payload.success else PaymentStatus.FAILED.value
        if payload.provider_reference:
            payment.provider_reference = payload.provider_reference
        payment.raw_payload = json.dumps(payload.model_dump(), default=str)
        if order:
            order.payment_status = payment.status
            if payload.success and order.status == OrderStatus.PENDING.value:
                order.status = OrderStatus.PAID.value
        self.db.commit()
        self.db.refresh(payment)
        return payment

    def get(self, user: User, payment_id: str) -> Payment:
        payment = self.db.scalar(select(Payment).where(Payment.id == payment_id, Payment.user_id == user.id))
        if not payment:
            raise Failures.not_found("Payment")
        return payment
