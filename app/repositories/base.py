from __future__ import annotations

from typing import Any, Generic, TypeVar

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.db.session import Base

ModelT = TypeVar("ModelT", bound=Base)


class SQLAlchemyRepository(Generic[ModelT]):
    def __init__(self, model: type[ModelT], db: Session) -> None:
        self.model = model
        self.db = db

    def get(self, object_id: str) -> ModelT | None:
        return self.db.get(self.model, object_id)

    def get_by(self, **filters: Any) -> ModelT | None:
        return self.db.scalar(select(self.model).filter_by(**filters))

    def list(self, *, offset: int = 0, limit: int = 100, statement: Select | None = None) -> list[ModelT]:
        stmt = statement or select(self.model)
        return list(self.db.scalars(stmt.offset(offset).limit(limit)).all())

    def count(self, statement: Select | None = None) -> int:
        if statement is None:
            return int(self.db.scalar(select(func.count()).select_from(self.model)) or 0)
        subquery = statement.order_by(None).limit(None).offset(None).subquery()
        return int(self.db.scalar(select(func.count()).select_from(subquery)) or 0)

    def add(self, instance: ModelT) -> ModelT:
        self.db.add(instance)
        self.db.flush()
        return instance

    def create(self, data: dict[str, Any]) -> ModelT:
        instance = self.model(**data)
        return self.add(instance)

    def update(self, instance: ModelT, data: dict[str, Any]) -> ModelT:
        for key, value in data.items():
            setattr(instance, key, value)
        self.db.flush()
        return instance

    def delete(self, instance: ModelT) -> None:
        self.db.delete(instance)
        self.db.flush()
