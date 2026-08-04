from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.dependencies import CurrentUser
from app.db.session import get_db
from app.schemas.common import MessageResponse
from app.features.orders.schemas import OrderCreate, OrderRead
from app.features.orders.service import OrderService

router = APIRouter(prefix="/orders", tags=["Orders"])


@router.post("", response_model=OrderRead, status_code=status.HTTP_201_CREATED)
def create_order(payload: OrderCreate, user: CurrentUser, db: Session = Depends(get_db)):
    return OrderService(db).create(user, payload)


@router.get("", response_model=list[OrderRead])
def list_orders(user: CurrentUser, db: Session = Depends(get_db)):
    return OrderService(db).list_for_user(user)


@router.get("/{order_id}", response_model=OrderRead)
def order_detail(order_id: str, user: CurrentUser, db: Session = Depends(get_db)):
    return OrderService(db).get_for_user(user, order_id)


@router.patch("/{order_id}/cancel", response_model=OrderRead)
def cancel_order(order_id: str, user: CurrentUser, db: Session = Depends(get_db)):
    return OrderService(db).cancel(user, order_id)
