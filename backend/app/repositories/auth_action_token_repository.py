import uuid
from datetime import UTC, datetime

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models.auth_action_token import AuthActionToken


class AuthActionTokenRepository:
    """Data-access layer for single-use verification and password-reset tokens."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def invalidate_pending_for_user(self, *, user_id: uuid.UUID, purpose: str) -> None:
        now = datetime.now(UTC)
        stmt = (
            update(AuthActionToken)
            .where(
                AuthActionToken.user_id == user_id,
                AuthActionToken.purpose == purpose,
                AuthActionToken.used_at.is_(None),
            )
            .values(used_at=now)
        )
        self.db.execute(stmt)
        self.db.flush()

    def create(
        self,
        *,
        user_id: uuid.UUID,
        purpose: str,
        token_hash: str,
        expires_at: datetime,
    ) -> AuthActionToken:
        record = AuthActionToken(
            user_id=user_id,
            purpose=purpose,
            token_hash=token_hash,
            expires_at=expires_at,
        )
        self.db.add(record)
        self.db.flush()
        self.db.refresh(record)
        return record

    def get_by_token_hash(self, token_hash: str, *, purpose: str) -> AuthActionToken | None:
        stmt = select(AuthActionToken).where(
            AuthActionToken.token_hash == token_hash,
            AuthActionToken.purpose == purpose,
        )
        return self.db.scalar(stmt)

    def mark_used(self, token: AuthActionToken) -> None:
        token.used_at = datetime.now(UTC)
        self.db.add(token)
        self.db.flush()
