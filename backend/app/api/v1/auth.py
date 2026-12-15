from fastapi import APIRouter, Body, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app.api.dependencies import (
    REFRESH_TOKEN_COOKIE,
    clear_auth_cookies,
    get_client_ip,
    get_current_user,
    set_auth_cookies,
)
from app.core.database import get_db
from app.models.user import User
from app.schemas.auth import (
    AuthTokenResponse,
    ForgotPasswordRequest,
    LoginRequest,
    LogoutRequest,
    RefreshRequest,
    RegisterRequest,
    ResetPasswordRequest,
    VerifyEmailRequest,
)
from app.schemas.common import ErrorResponse, MessageResponse
from app.schemas.user import UserResponse
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user account",
    responses={
        409: {"model": ErrorResponse, "description": "Email already registered"},
        422: {"model": ErrorResponse, "description": "Validation error"},
    },
)
def register(payload: RegisterRequest, db: Session = Depends(get_db)) -> UserResponse:
    service = AuthService(db)
    return service.register(payload)


@router.post(
    "/login",
    response_model=AuthTokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Authenticate user and issue JWT access + refresh tokens",
    responses={
        401: {"model": ErrorResponse, "description": "Invalid credentials"},
        403: {"model": ErrorResponse, "description": "Account deactivated"},
        429: {"model": ErrorResponse, "description": "Too many failed login attempts"},
    },
)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthTokenResponse:
    service = AuthService(db)
    access_token, refresh_token, expires_in, user = service.login(
        payload,
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("User-Agent"),
    )
    set_auth_cookies(response, access_token=access_token, refresh_token=refresh_token)
    return AuthTokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=expires_in,
        user=user,
    )


@router.post(
    "/refresh",
    response_model=AuthTokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Rotate refresh token and issue a new access token",
    responses={
        401: {"model": ErrorResponse, "description": "Missing, expired, or revoked refresh token"},
    },
)
def refresh_tokens(
    request: Request,
    response: Response,
    payload: RefreshRequest | None = Body(default=None),
    db: Session = Depends(get_db),
) -> AuthTokenResponse:
    raw_refresh = (
        payload.refresh_token if payload and payload.refresh_token else None
    ) or request.cookies.get(REFRESH_TOKEN_COOKIE)

    service = AuthService(db)
    access_token, new_refresh_token, expires_in, user = service.refresh(
        raw_refresh,
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("User-Agent"),
    )
    set_auth_cookies(response, access_token=access_token, refresh_token=new_refresh_token)
    return AuthTokenResponse(
        access_token=access_token,
        refresh_token=new_refresh_token,
        expires_in=expires_in,
        user=user,
    )


@router.post(
    "/logout",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Revoke refresh token and clear session cookies",
)
def logout(
    request: Request,
    response: Response,
    payload: LogoutRequest | None = Body(default=None),
    db: Session = Depends(get_db),
) -> MessageResponse:
    raw_refresh = (
        payload.refresh_token if payload and payload.refresh_token else None
    ) or request.cookies.get(REFRESH_TOKEN_COOKIE)

    service = AuthService(db)
    service.logout(raw_refresh)
    clear_auth_cookies(response)
    return MessageResponse(message="Logged out successfully.")


@router.get(
    "/me",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    summary="Get currently authenticated user",
    responses={401: {"model": ErrorResponse, "description": "Not authenticated"}},
)
def get_me(current_user: User = Depends(get_current_user)) -> UserResponse:
    return UserResponse.model_validate(current_user)


@router.post(
    "/verify-email",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    summary="Verify email address using verification token",
    responses={400: {"model": ErrorResponse, "description": "Invalid or expired token"}},
)
def verify_email(payload: VerifyEmailRequest, db: Session = Depends(get_db)) -> UserResponse:
    service = AuthService(db)
    return service.verify_email(payload.token)


@router.post(
    "/resend-verification",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Resend verification link for the logged-in user",
    responses={
        400: {"model": ErrorResponse, "description": "Already verified"},
        401: {"model": ErrorResponse, "description": "Not authenticated"},
    },
)
def resend_verification(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    service = AuthService(db)
    service.resend_verification(current_user)
    return MessageResponse(
        message="Verification link has been sent. Check server logs in local development."
    )


@router.post(
    "/forgot-password",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Request a password reset link",
)
def forgot_password(
    payload: ForgotPasswordRequest,
    db: Session = Depends(get_db),
) -> MessageResponse:
    service = AuthService(db)
    service.forgot_password(payload.email)
    return MessageResponse(
        message="If an account with that email exists, a password reset link has been sent."
    )


@router.post(
    "/reset-password",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Reset password with a valid reset token",
    responses={400: {"model": ErrorResponse, "description": "Invalid or expired reset token"}},
)
def reset_password(
    payload: ResetPasswordRequest,
    response: Response,
    db: Session = Depends(get_db),
) -> MessageResponse:
    service = AuthService(db)
    service.reset_password(raw_token=payload.token, new_password=payload.new_password)
    clear_auth_cookies(response)
    return MessageResponse(message="Password has been reset successfully. Please log in.")
