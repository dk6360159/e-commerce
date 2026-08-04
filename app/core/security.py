from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

from app.core.config import get_settings
from app.core.exceptions import Failures

try:
    from jose import JWTError, jwt
except Exception:  # pragma: no cover - optional production dependency
    JWTError = Exception
    jwt = None

try:
    from passlib.context import CryptContext
except Exception:  # pragma: no cover - optional production dependency
    CryptContext = None

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto") if CryptContext else None


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def hash_password(password: str) -> str:
    if pwd_context:
        return pwd_context.hash(password)
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 390_000).hex()
    return f"pbkdf2_sha256${salt}${digest}"


def verify_password(password: str, password_hash: str) -> bool:
    if pwd_context and not password_hash.startswith("pbkdf2_sha256$"):
        return bool(pwd_context.verify(password, password_hash))
    try:
        _, salt, digest = password_hash.split("$", 2)
    except ValueError:
        return False
    candidate = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 390_000).hex()
    return hmac.compare_digest(candidate, digest)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def create_opaque_token() -> str:
    return secrets.token_urlsafe(48)


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _b64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


def _stdlib_jwt_encode(payload: dict[str, Any], secret_key: str) -> str:
    header = {"alg": "HS256", "typ": "JWT"}
    header_part = _b64url(json.dumps(header, separators=(",", ":")).encode())
    payload_part = _b64url(json.dumps(payload, separators=(",", ":"), default=str).encode())
    signing_input = f"{header_part}.{payload_part}".encode()
    signature = hmac.new(secret_key.encode(), signing_input, hashlib.sha256).digest()
    return f"{header_part}.{payload_part}.{_b64url(signature)}"


def _stdlib_jwt_decode(token: str, secret_key: str) -> dict[str, Any]:
    try:
        header_part, payload_part, signature_part = token.split(".")
    except ValueError as exc:
        raise Failures.unauthorized("Invalid token") from exc
    signing_input = f"{header_part}.{payload_part}".encode()
    expected = _b64url(hmac.new(secret_key.encode(), signing_input, hashlib.sha256).digest())
    if not hmac.compare_digest(expected, signature_part):
        raise Failures.unauthorized("Invalid token")
    payload = json.loads(_b64url_decode(payload_part))
    exp = payload.get("exp")
    if exp and datetime.fromtimestamp(int(exp), tz=timezone.utc) < utcnow():
        raise Failures.unauthorized("Token expired")
    return payload


def create_access_token(subject: str, role: str, extra: dict[str, Any] | None = None) -> str:
    settings = get_settings()
    expires_at = utcnow() + timedelta(minutes=settings.access_token_expire_minutes)
    payload: dict[str, Any] = {
        "sub": subject,
        "role": role,
        "type": "access",
        "iat": int(utcnow().timestamp()),
        "exp": int(expires_at.timestamp()),
        "jti": secrets.token_urlsafe(12),
    }
    if extra:
        payload.update(extra)
    if jwt:
        return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)
    return _stdlib_jwt_encode(payload, settings.secret_key)


def decode_token(token: str) -> dict[str, Any]:
    settings = get_settings()
    try:
        if jwt:
            return jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
        return _stdlib_jwt_decode(token, settings.secret_key)
    except JWTError as exc:
        raise Failures.unauthorized("Invalid token") from exc
