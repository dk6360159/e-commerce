from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.dependencies import CurrentUser
from app.db.session import get_db
from app.features.payments.schemas import PaymentCreate, PaymentRead, PaymentVerify
from app.features.payments.service import PaymentService

router = APIRouter(prefix="/payments", tags=["Payments"])


@router.post("/create", response_model=PaymentRead, status_code=status.HTTP_201_CREATED)
def create_payment(payload: PaymentCreate, user: CurrentUser, db: Session = Depends(get_db)):
    return PaymentService(db).create(user, payload.order_id)


@router.post("/verify", response_model=PaymentRead)
def verify_payment(payload: PaymentVerify, user: CurrentUser, db: Session = Depends(get_db)):
    return PaymentService(db).verify(user, payload)


@router.get("/{payment_id}", response_model=PaymentRead)
def get_payment(payment_id: str, user: CurrentUser, db: Session = Depends(get_db)):
    return PaymentService(db).get(user, payment_id)
