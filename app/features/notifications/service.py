from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.features.notifications.models import Notification
from app.features.users.models import User


class NotificationService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_for_user(self, user: User) -> list[Notification]:
        return list(
            self.db.scalars(
                select(Notification).where(Notification.user_id == user.id).order_by(Notification.created_at.desc()).limit(100)
            )
        )

    def create(self, user_id: str, type_: str, title: str, message: str) -> Notification:
        notification = Notification(user_id=user_id, type=type_, title=title, message=message)
        self.db.add(notification)
        self.db.flush()
        return notification
