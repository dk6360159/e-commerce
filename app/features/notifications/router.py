from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.dependencies import CurrentUser
from app.db.session import get_db
from app.features.notifications.schemas import NotificationRead
from app.features.notifications.service import NotificationService

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("", response_model=list[NotificationRead])
def list_notifications(user: CurrentUser, db: Session = Depends(get_db)):
    return NotificationService(db).list_for_user(user)
