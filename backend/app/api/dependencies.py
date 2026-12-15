import uuid

from fastapi import Depends, Request, Response
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.exceptions import AuthenticationError, ForbiddenError
from app.core.security import decode_access_token
from app.models.user import User, UserRole
from app.repositories.user_repository import UserRepository

ACCESS_TOKEN_COOKIE = "access_token"
REFRESH_TOKEN_COOKIE = "refresh_token"

settings = get_settings()


def set_auth_cookies(
    response: Response,
    *,
    access_token: str,
    refresh_token: str,
) -> None:
    """Attach access and refresh tokens as httpOnly cookies."""
    response.set_cookie(
        key=ACCESS_TOKEN_COOKIE,
        value=access_token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        path="/",
    )
    response.set_cookie(
        key=REFRESH_TOKEN_COOKIE,
        value=refresh_token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
        path="/",
    )


def clear_auth_cookies(response: Response) -> None:
    """Expire both auth cookies on logout or password reset."""
    response.delete_cookie(
        key=ACCESS_TOKEN_COOKIE,
        path="/",
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
    )
    response.delete_cookie(
        key=REFRESH_TOKEN_COOKIE,
        path="/",
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
    )


def extract_access_token(request: Request) -> str | None:
    """Resolve JWT access token from Authorization Bearer header or httpOnly cookie."""
    auth_header = request.headers.get("Authorization")
    if auth_header:
        scheme, _, token = auth_header.partition(" ")
        if scheme.lower() == "bearer" and token.strip():
            return token.strip()
    return request.cookies.get(ACCESS_TOKEN_COOKIE)


def get_client_ip(request: Request) -> str | None:
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        return forwarded_for.split(",")[0].strip()
    if request.client:
        return request.client.host
    return None


def get_current_user(
    request: Request,
    db: Session = Depends(get_db),
) -> User:
    """Validate the request's JWT access token and load the corresponding active user."""
    token = extract_access_token(request)
    if not token:
        raise AuthenticationError(
            message="Authentication credentials were not provided.",
            code="MISSING_TOKEN",
        )

    payload = decode_access_token(token)
    subject = payload.get("sub")
    try:
        user_id = uuid.UUID(str(subject))
    except (ValueError, TypeError) as exc:
        raise AuthenticationError(
            message="Invalid token subject.",
            code="INVALID_TOKEN",
        ) from exc

    user = UserRepository(db).get_by_id(user_id)
    if user is None:
        raise AuthenticationError(
            message="User associated with this token no longer exists.",
            code="USER_NOT_FOUND",
        )
    if not user.is_active:
        raise ForbiddenError(
            message="This account has been deactivated.",
            code="ACCOUNT_INACTIVE",
        )
    return user


def require_verified_user(current_user: User = Depends(get_current_user)) -> User:
    """Restrict access to email-verified user accounts."""
    if not current_user.is_verified:
        raise ForbiddenError(
            message="Please verify your email address to access this resource.",
            code="EMAIL_NOT_VERIFIED",
        )
    return current_user


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    """Restrict access to administrator accounts."""
    if current_user.role != UserRole.ADMIN.value:
        raise ForbiddenError(
            message="Administrator privileges are required.",
            code="ADMIN_REQUIRED",
        )
    return current_user
