from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.dependencies import CurrentUser
from app.db.session import get_db
from app.features.auth.schemas import (
    ForgotPasswordRequest,
    LoginRequest,
    PasswordResetIssued,
    RefreshTokenRequest,
    ResetPasswordRequest,
    SignupRequest,
    TokenPair,
)
from app.schemas.common import MessageResponse
from app.features.users.schemas import UserRead
from app.features.auth.service import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/signup", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def signup(payload: SignupRequest, db: Session = Depends(get_db)):
    return AuthService(db).signup(payload)


@router.post("/login", response_model=TokenPair)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    access_token, refresh_token, user = AuthService(db).login(payload)
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "expires_in": get_settings().access_token_expire_minutes * 60,
        "user": user,
    }


@router.post("/refresh-token", response_model=TokenPair)
def refresh_token(payload: RefreshTokenRequest, db: Session = Depends(get_db)):
    access_token, refresh_token, user = AuthService(db).refresh(payload.refresh_token)
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "expires_in": get_settings().access_token_expire_minutes * 60,
        "user": user,
    }


@router.post("/logout", response_model=MessageResponse)
def logout(payload: RefreshTokenRequest, db: Session = Depends(get_db)):
    AuthService(db).logout(payload.refresh_token)
    return {"message": "Logged out"}


@router.post("/forgot-password", response_model=PasswordResetIssued)
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    reset_token = AuthService(db).forgot_password(payload.email)
    return {"message": "Password reset instructions generated", "reset_token": reset_token}


@router.post("/reset-password", response_model=MessageResponse)
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    AuthService(db).reset_password(payload.token, payload.new_password)
    return {"message": "Password updated"}


@router.get("/me", response_model=UserRead)
def me(user: CurrentUser):
    return user
