from __future__ import annotations

from app.schemas.common import TimestampedSchema


class NotificationRead(TimestampedSchema):
    user_id: str
    type: str
    title: str
    message: str
    is_read: bool
