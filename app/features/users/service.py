from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import Failures
from app.features.orders.models import Order
from app.features.users.models import Address, User
from app.features.users.schemas import AddressCreate, UserUpdate


class UserService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def update_profile(self, user: User, payload: UserUpdate) -> User:
        for key, value in payload.model_dump(exclude_unset=True).items():
            setattr(user, key, value)
        self.db.commit()
        self.db.refresh(user)
        return user

    def create_address(self, user: User, payload: AddressCreate) -> Address:
        if payload.is_default:
            self._clear_default_addresses(user.id)
        address = Address(user_id=user.id, **payload.model_dump())
        self.db.add(address)
        self.db.commit()
        self.db.refresh(address)
        return address

    def list_addresses(self, user: User) -> list[Address]:
        return list(self.db.scalars(select(Address).where(Address.user_id == user.id).order_by(Address.created_at.desc())))

    def delete_address(self, user: User, address_id: str) -> None:
        address = self.db.scalar(select(Address).where(Address.id == address_id, Address.user_id == user.id))
        if not address:
            raise Failures.not_found("Address")
        self.db.delete(address)
        self.db.commit()

    def list_orders(self, user: User) -> list[Order]:
        return list(self.db.scalars(select(Order).where(Order.user_id == user.id).order_by(Order.created_at.desc())))

    def _clear_default_addresses(self, user_id: str) -> None:
        for address in self.db.scalars(select(Address).where(Address.user_id == user_id, Address.is_default.is_(True))):
            address.is_default = False
