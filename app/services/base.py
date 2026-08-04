from __future__ import annotations

from typing import Generic, TypeVar

from app.core.exceptions import Failures
from app.db.session import Base
from app.repositories.base import SQLAlchemyRepository

ModelT = TypeVar("ModelT", bound=Base)


class BaseService(Generic[ModelT]):
    resource_name = "Resource"

    def __init__(self, repository: SQLAlchemyRepository[ModelT]) -> None:
        self.repository = repository

    def get_or_404(self, object_id: str) -> ModelT:
        instance = self.repository.get(object_id)
        if instance is None:
            raise Failures.not_found(self.resource_name)
        return instance
