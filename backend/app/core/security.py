import hashlib
import secrets
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

from app.core.config import get_settings
from app.core.exceptions import AuthenticationError

_password_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    """Hash a plain-text password using Argon2id."""
    return _password_hasher.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain-text password against an Argon2 hash."""
    try:
        return _password_hasher.verify(hashed_password, plain_password)
    except (VerifyMismatchError, InvalidHashError, VerificationError):
        return False


def needs_password_rehash(hashed_password: str) -> bool:
    """Check if an existing Argon2 hash should be upgraded to current parameters."""
    return _password_hasher.check_needs_rehash(hashed_password)


def create_access_token(
    *,
    subject: str,
    email: str,
    role: str,
    is_verified: bool,
    expires_delta: timedelta | None = None,
) -> tuple[str, int]:
    """Create a signed short-lived JWT access token and return (token, expires_in_seconds)."""
    settings = get_settings()
    delta = expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    now = datetime.now(UTC)
    expire = now + delta

    payload: dict[str, Any] = {
        "sub": subject,
        "email": email,
        "role": role,
        "is_verified": is_verified,
        "type": "access",
        "jti": uuid.uuid4().hex,
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
    }
    token = jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return token, int(delta.total_seconds())


def decode_access_token(token: str) -> dict[str, Any]:
    """Validate and decode a JWT access token."""
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
            options={"require": ["sub", "exp", "iat", "type"]},
        )
    except jwt.ExpiredSignatureError as exc:
        raise AuthenticationError(
            message="Access token has expired.",
            code="TOKEN_EXPIRED",
        ) from exc
    except jwt.InvalidTokenError as exc:
        raise AuthenticationError(
            message="Invalid access token.",
            code="INVALID_TOKEN",
        ) from exc

    if payload.get("type") != "access":
        raise AuthenticationError(
            message="Invalid token type.",
            code="INVALID_TOKEN",
        )
    return payload


def generate_opaque_token() -> str:
    """Generate a cryptographically secure URL-safe opaque token."""
    return secrets.token_urlsafe(48)


def hash_token(raw_token: str) -> str:
    """Compute a deterministic SHA-256 hex digest for storing tokens safely at rest."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
