from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.dependencies import AdminUser
from app.db.session import get_db
from app.features.coupons.schemas import CouponCreate, CouponRead
from app.features.coupons.service import CouponService

router = APIRouter(prefix="/coupon", tags=["Coupons"])


@router.post("", response_model=CouponRead, status_code=status.HTTP_201_CREATED)
def create_coupon(payload: CouponCreate, _: AdminUser, db: Session = Depends(get_db)):
    return CouponService(db).create(payload)


@router.get("", response_model=list[CouponRead])
def list_coupons(_: AdminUser, db: Session = Depends(get_db)):
    return CouponService(db).list()
