from __future__ import annotations

from pydantic import BaseModel, Field, field_validator

from app.features.users.schemas import EmailMixin, UserRead


class SignupRequest(EmailMixin):
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=120)
    phone: str | None = Field(default=None, max_length=30)


class LoginRequest(EmailMixin):
    password: str = Field(min_length=1, max_length=128)


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserRead


class RefreshTokenRequest(BaseModel):
    refresh_token: str = Field(min_length=20)


class ForgotPasswordRequest(EmailMixin):
    pass


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=20)
    new_password: str = Field(min_length=8, max_length=128)


class PasswordResetIssued(BaseModel):
    message: str
    reset_token: str | None = None

    @field_validator("reset_token")
    @classmethod
    def strip_token(cls, value: str | None) -> str | None:
        return value.strip() if value else value
