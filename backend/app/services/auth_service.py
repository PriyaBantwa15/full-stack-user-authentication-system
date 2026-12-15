from datetime import UTC, datetime, timedelta

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import (
    AuthenticationError,
    BadRequestError,
    ConflictError,
    ForbiddenError,
)
from app.core.rate_limiter import SlidingWindowRateLimiter
from app.core.security import (
    create_access_token,
    generate_opaque_token,
    hash_password,
    hash_token,
    needs_password_rehash,
    verify_password,
)
from app.models.auth_action_token import TokenPurpose
from app.models.user import User, UserRole
from app.repositories.auth_action_token_repository import AuthActionTokenRepository
from app.repositories.refresh_token_repository import RefreshTokenRepository
from app.repositories.user_repository import UserRepository
from app.schemas.auth import LoginRequest, RegisterRequest
from app.schemas.user import UserResponse
from app.services.email_service import EmailService

settings = get_settings()
login_rate_limiter = SlidingWindowRateLimiter(
    max_attempts=settings.LOGIN_RATE_LIMIT_MAX_ATTEMPTS,
    window_seconds=settings.LOGIN_RATE_LIMIT_WINDOW_SECONDS,
)


class AuthService:
    """Core authentication and account security business logic."""

    def __init__(
        self,
        db: Session,
        *,
        rate_limiter: SlidingWindowRateLimiter = login_rate_limiter,
        mailer: EmailService | None = None,
    ) -> None:
        self.db = db
        self.users = UserRepository(db)
        self.refresh_tokens = RefreshTokenRepository(db)
        self.action_tokens = AuthActionTokenRepository(db)
        self.rate_limiter = rate_limiter
        if mailer is None:
            from app.services.email_service import email_service

            mailer = email_service
        self.mailer = mailer

    def register(self, payload: RegisterRequest) -> UserResponse:
        """Register a new user account, hash password with Argon2, and send verification link."""
        existing = self.users.get_by_email(payload.email)
        if existing is not None:
            raise ConflictError(
                message="An account with this email already exists.",
                code="EMAIL_ALREADY_EXISTS",
            )

        user = self.users.create(
            name=payload.name,
            email=payload.email,
            hashed_password=hash_password(payload.password),
            role=UserRole.USER.value,
            is_verified=False,
        )
        raw_verify_token = self._create_action_token(
            user_id=user.id,
            purpose=TokenPurpose.EMAIL_VERIFICATION,
            ttl=timedelta(hours=settings.EMAIL_VERIFY_TOKEN_EXPIRE_HOURS),
        )
        self.db.commit()

        verify_url = f"{settings.FRONTEND_URL}/verify-email?token={raw_verify_token}"
        self.mailer.send_verification_email(
            to_email=user.email,
            name=user.name,
            verify_url=verify_url,
        )
        return UserResponse.model_validate(user)

    def login(
        self,
        payload: LoginRequest,
        *,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> tuple[str, str, int, UserResponse]:
        """Authenticate a user and issue access + database-backed refresh tokens."""
        rate_keys = self._login_rate_keys(email=payload.email, ip_address=ip_address)
        self.rate_limiter.check_allowed(*rate_keys)

        user = self.users.get_by_email(payload.email)
        if user is None or not verify_password(payload.password, user.hashed_password):
            self.rate_limiter.record_failure(*rate_keys)
            raise AuthenticationError(
                message="Invalid email or password.",
                code="INVALID_CREDENTIALS",
            )

        if not user.is_active:
            raise ForbiddenError(
                message="This account has been deactivated.",
                code="ACCOUNT_INACTIVE",
            )

        self.rate_limiter.reset(*rate_keys)

        if needs_password_rehash(user.hashed_password):
            user.hashed_password = hash_password(payload.password)
            self.users.save(user)

        access_token, raw_refresh_token, expires_in = self._issue_session_tokens(
            user=user,
            ip_address=ip_address,
            user_agent=user_agent,
        )
        self.db.commit()
        return access_token, raw_refresh_token, expires_in, UserResponse.model_validate(user)

    def refresh(
        self,
        raw_refresh_token: str | None,
        *,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> tuple[str, str, int, UserResponse]:
        """Validate and rotate a refresh token, issuing a new access + refresh token pair."""
        if not raw_refresh_token:
            raise AuthenticationError(
                message="Refresh token is missing.",
                code="MISSING_REFRESH_TOKEN",
            )

        token_record = self.refresh_tokens.get_by_token_hash(hash_token(raw_refresh_token))
        if token_record is None:
            raise AuthenticationError(
                message="Invalid refresh token.",
                code="INVALID_REFRESH_TOKEN",
            )

        if token_record.is_revoked:
            # Reuse of a revoked refresh token may indicate theft; revoke all user sessions.
            self.refresh_tokens.revoke_all_for_user(token_record.user_id)
            self.db.commit()
            raise AuthenticationError(
                message="Refresh token has been revoked. Please log in again.",
                code="REFRESH_TOKEN_REVOKED",
            )

        if token_record.is_expired:
            raise AuthenticationError(
                message="Refresh token has expired. Please log in again.",
                code="REFRESH_TOKEN_EXPIRED",
            )

        user = self.users.get_by_id(token_record.user_id)
        if user is None or not user.is_active:
            raise AuthenticationError(
                message="User account is unavailable.",
                code="UNAUTHORIZED",
            )

        self.refresh_tokens.revoke(token_record)
        access_token, new_raw_refresh_token, expires_in = self._issue_session_tokens(
            user=user,
            ip_address=ip_address,
            user_agent=user_agent,
        )
        self.db.commit()
        return access_token, new_raw_refresh_token, expires_in, UserResponse.model_validate(user)

    def logout(self, raw_refresh_token: str | None) -> None:
        """Invalidate the current refresh token in PostgreSQL."""
        if not raw_refresh_token:
            return
        token_record = self.refresh_tokens.get_by_token_hash(hash_token(raw_refresh_token))
        if token_record is not None and not token_record.is_revoked:
            self.refresh_tokens.revoke(token_record)
            self.db.commit()

    def verify_email(self, raw_token: str) -> UserResponse:
        """Mark a user's email as verified using a single-use verification token."""
        token_record = self.action_tokens.get_by_token_hash(
            hash_token(raw_token),
            purpose=TokenPurpose.EMAIL_VERIFICATION.value,
        )
        if token_record is None:
            raise BadRequestError(
                message="Verification link is invalid or has expired.",
                code="INVALID_VERIFICATION_TOKEN",
            )

        user = self.users.get_by_id(token_record.user_id)
        if user is None:
            raise BadRequestError(
                message="Verification link is invalid.",
                code="INVALID_VERIFICATION_TOKEN",
            )

        # Allow idempotent reloads if this token already verified the account before expiry.
        expires = (
            token_record.expires_at.replace(tzinfo=UTC)
            if token_record.expires_at.tzinfo is None
            else token_record.expires_at
        )
        if token_record.used_at is not None:
            if user.is_verified and datetime.now(UTC) < expires:
                return UserResponse.model_validate(user)
            raise BadRequestError(
                message="Verification link is invalid or has expired.",
                code="INVALID_VERIFICATION_TOKEN",
            )

        if not token_record.is_usable:
            raise BadRequestError(
                message="Verification link is invalid or has expired.",
                code="INVALID_VERIFICATION_TOKEN",
            )

        user.is_verified = True
        self.users.save(user)
        self.action_tokens.mark_used(token_record)
        self.db.commit()
        return UserResponse.model_validate(user)

    def resend_verification(self, user: User) -> None:
        """Issue a fresh email verification link for an unverified user."""
        if user.is_verified:
            raise BadRequestError(
                message="Email address is already verified.",
                code="ALREADY_VERIFIED",
            )

        self.action_tokens.invalidate_pending_for_user(
            user_id=user.id,
            purpose=TokenPurpose.EMAIL_VERIFICATION.value,
        )
        raw_verify_token = self._create_action_token(
            user_id=user.id,
            purpose=TokenPurpose.EMAIL_VERIFICATION,
            ttl=timedelta(hours=settings.EMAIL_VERIFY_TOKEN_EXPIRE_HOURS),
        )
        self.db.commit()

        verify_url = f"{settings.FRONTEND_URL}/verify-email?token={raw_verify_token}"
        self.mailer.send_verification_email(
            to_email=user.email,
            name=user.name,
            verify_url=verify_url,
        )

    def forgot_password(self, email: str) -> None:
        """Create a password reset token if the account exists, without leaking existence."""
        user = self.users.get_by_email(email)
        if user is None or not user.is_active:
            return

        self.action_tokens.invalidate_pending_for_user(
            user_id=user.id,
            purpose=TokenPurpose.PASSWORD_RESET.value,
        )
        raw_reset_token = self._create_action_token(
            user_id=user.id,
            purpose=TokenPurpose.PASSWORD_RESET,
            ttl=timedelta(minutes=settings.PASSWORD_RESET_TOKEN_EXPIRE_MINUTES),
        )
        self.db.commit()

        reset_url = f"{settings.FRONTEND_URL}/reset-password?token={raw_reset_token}"
        self.mailer.send_password_reset_email(
            to_email=user.email,
            name=user.name,
            reset_url=reset_url,
        )

    def reset_password(self, *, raw_token: str, new_password: str) -> None:
        """Reset user password with a valid token and revoke all active refresh sessions."""
        token_record = self.action_tokens.get_by_token_hash(
            hash_token(raw_token),
            purpose=TokenPurpose.PASSWORD_RESET.value,
        )
        if token_record is None or not token_record.is_usable:
            raise BadRequestError(
                message="Password reset link is invalid or has expired.",
                code="INVALID_RESET_TOKEN",
            )

        user = self.users.get_by_id(token_record.user_id)
        if user is None or not user.is_active:
            raise BadRequestError(
                message="Password reset link is invalid.",
                code="INVALID_RESET_TOKEN",
            )

        user.hashed_password = hash_password(new_password)
        self.users.save(user)
        self.action_tokens.mark_used(token_record)
        self.refresh_tokens.revoke_all_for_user(user.id)
        self.db.commit()

    def _issue_session_tokens(
        self,
        *,
        user: User,
        ip_address: str | None,
        user_agent: str | None,
    ) -> tuple[str, str, int]:
        access_token, expires_in = create_access_token(
            subject=str(user.id),
            email=user.email,
            role=user.role,
            is_verified=user.is_verified,
        )
        raw_refresh_token = generate_opaque_token()
        refresh_expires_at = datetime.now(UTC) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
        self.refresh_tokens.create(
            user_id=user.id,
            token_hash=hash_token(raw_refresh_token),
            expires_at=refresh_expires_at,
            ip_address=ip_address,
            user_agent=user_agent,
        )
        return access_token, raw_refresh_token, expires_in

    def _create_action_token(
        self,
        *,
        user_id,
        purpose: TokenPurpose,
        ttl: timedelta,
    ) -> str:
        raw_token = generate_opaque_token()
        self.action_tokens.create(
            user_id=user_id,
            purpose=purpose.value,
            token_hash=hash_token(raw_token),
            expires_at=datetime.now(UTC) + ttl,
        )
        return raw_token

    @staticmethod
    def _login_rate_keys(*, email: str, ip_address: str | None) -> list[str]:
        keys = [f"email:{email.strip().lower()}"]
        if ip_address:
            keys.append(f"ip:{ip_address}")
        return keys
