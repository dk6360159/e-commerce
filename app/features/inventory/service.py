from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import Failures
from app.features.products.models import Product
from app.features.inventory.models import InventoryLog
from app.features.users.models import User
from app.features.inventory.schemas import InventoryUpdate


class InventoryService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def update_stock(self, user: User, payload: InventoryUpdate) -> Product:
        product = self.db.get(Product, payload.product_id)
        if not product or product.deleted_at:
            raise Failures.not_found("Product")
        old_stock = product.stock
        product.stock = payload.new_stock
        self.db.add(
            InventoryLog(
                product_id=product.id,
                old_stock=old_stock,
                new_stock=payload.new_stock,
                reason=payload.reason,
                updated_by_user_id=user.id,
            )
        )
        self.db.commit()
        self.db.refresh(product)
        return product

    def list_inventory(self) -> list[Product]:
        return list(self.db.scalars(select(Product).options(selectinload(Product.images)).where(Product.deleted_at.is_(None))))

    def logs(self, *, limit: int = 100) -> list[InventoryLog]:
        return list(self.db.scalars(select(InventoryLog).order_by(InventoryLog.created_at.desc()).limit(limit)))

    def low_stock(self, threshold: int = 10) -> list[Product]:
        return list(
            self.db.scalars(
                select(Product)
                .options(selectinload(Product.images))
                .where(Product.deleted_at.is_(None), Product.stock <= threshold)
                .order_by(Product.stock.asc())
            )
        )
