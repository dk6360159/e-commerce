from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.dependencies import CurrentUser
from app.db.session import get_db
from app.schemas.common import MessageResponse
from app.features.orders.schemas import OrderRead
from app.features.users.schemas import AddressCreate, AddressRead, UserRead, UserUpdate
from app.features.users.service import UserService

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=UserRead)
def get_profile(user: CurrentUser):
    return user


@router.put("/me", response_model=UserRead)
def update_profile(payload: UserUpdate, user: CurrentUser, db: Session = Depends(get_db)):
    return UserService(db).update_profile(user, payload)


@router.post("/address", response_model=AddressRead, status_code=status.HTTP_201_CREATED)
def create_address(payload: AddressCreate, user: CurrentUser, db: Session = Depends(get_db)):
    return UserService(db).create_address(user, payload)


@router.get("/address", response_model=list[AddressRead])
def list_addresses(user: CurrentUser, db: Session = Depends(get_db)):
    return UserService(db).list_addresses(user)


@router.delete("/address/{address_id}", response_model=MessageResponse)
def delete_address(address_id: str, user: CurrentUser, db: Session = Depends(get_db)):
    UserService(db).delete_address(user, address_id)
    return {"message": "Address deleted"}


@router.get("/orders", response_model=list[OrderRead])
def order_history(user: CurrentUser, db: Session = Depends(get_db)):
    return UserService(db).list_orders(user)
