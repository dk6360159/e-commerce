from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import Failures
from app.core.security import (
    create_access_token,
    create_opaque_token,
    hash_password,
    hash_token,
    utcnow,
    verify_password,
)
from app.features.auth.schemas import LoginRequest, SignupRequest
from app.features.auth.models import PasswordResetToken, RefreshToken
from app.features.users.models import User, UserRole


def _aware(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


class AuthService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.settings = get_settings()

    def signup(self, payload: SignupRequest) -> User:
        email = payload.email.lower()
        existing = self.db.scalar(select(User).where(User.email == email))
        if existing:
            raise Failures.conflict("Email is already registered")
        user_count = int(self.db.scalar(select(func.count()).select_from(User)) or 0)
        role = UserRole.ADMIN.value if self.settings.allow_first_user_admin and user_count == 0 else UserRole.CUSTOMER.value
        user = User(
            email=email,
            password_hash=hash_password(payload.password),
            full_name=payload.full_name,
            phone=payload.phone,
            role=role,
            is_verified=role == UserRole.ADMIN.value,
        )
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def login(self, payload: LoginRequest) -> tuple[str, str, User]:
        user = self.db.scalar(select(User).where(User.email == payload.email.lower()))
        if not user or not verify_password(payload.password, user.password_hash):
            raise Failures.unauthorized("Invalid email or password")
        if not user.is_active:
            raise Failures.forbidden("User account is disabled")
        access_token = create_access_token(user.id, user.role)
        refresh_token = self._store_refresh_token(user.id)
        self.db.commit()
        return access_token, refresh_token, user

    def refresh(self, refresh_token: str) -> tuple[str, str, User]:
        token_hash = hash_token(refresh_token)
        stored = self.db.scalar(select(RefreshToken).where(RefreshToken.token_hash == token_hash))
        if not stored or stored.revoked_at or _aware(stored.expires_at) < utcnow():
            raise Failures.unauthorized("Invalid refresh token")
        user = self.db.get(User, stored.user_id)
        if not user or not user.is_active:
            raise Failures.unauthorized("User account is inactive")
        stored.revoked_at = utcnow()
        access_token = create_access_token(user.id, user.role)
        new_refresh = self._store_refresh_token(user.id)
        self.db.commit()
        return access_token, new_refresh, user

    def logout(self, refresh_token: str) -> None:
        stored = self.db.scalar(select(RefreshToken).where(RefreshToken.token_hash == hash_token(refresh_token)))
        if stored and not stored.revoked_at:
            stored.revoked_at = utcnow()
            self.db.commit()

    def forgot_password(self, email: str) -> str | None:
        user = self.db.scalar(select(User).where(User.email == email.lower()))
        if not user:
            return None
        token = create_opaque_token()
        reset = PasswordResetToken(
            user_id=user.id,
            token_hash=hash_token(token),
            expires_at=utcnow() + timedelta(minutes=self.settings.password_reset_expire_minutes),
        )
        self.db.add(reset)
        self.db.commit()
        return token if self.settings.environment != "production" else None

    def reset_password(self, token: str, new_password: str) -> None:
        stored = self.db.scalar(select(PasswordResetToken).where(PasswordResetToken.token_hash == hash_token(token)))
        if not stored or stored.used_at or _aware(stored.expires_at) < utcnow():
            raise Failures.validation("Invalid or expired reset token")
        user = self.db.get(User, stored.user_id)
        if not user:
            raise Failures.not_found("User")
        user.password_hash = hash_password(new_password)
        stored.used_at = utcnow()
        self.db.commit()

    def _store_refresh_token(self, user_id: str) -> str:
        token = create_opaque_token()
        stored = RefreshToken(
            user_id=user_id,
            token_hash=hash_token(token),
            expires_at=utcnow() + timedelta(days=self.settings.refresh_token_expire_days),
        )
        self.db.add(stored)
        return token
