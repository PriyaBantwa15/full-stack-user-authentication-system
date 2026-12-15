import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.user import User, UserRole


class UserRepository:
    """Data-access layer for User persistence."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, user_id: uuid.UUID) -> User | None:
        return self.db.get(User, user_id)

    def get_by_email(self, email: str) -> User | None:
        stmt = select(User).where(func.lower(User.email) == email.strip().lower())
        return self.db.scalar(stmt)

    def create(
        self,
        *,
        name: str,
        email: str,
        hashed_password: str,
        role: str = UserRole.USER.value,
        is_verified: bool = False,
    ) -> User:
        user = User(
            name=name,
            email=email.strip().lower(),
            hashed_password=hashed_password,
            role=role,
            is_verified=is_verified,
        )
        self.db.add(user)
        self.db.flush()
        self.db.refresh(user)
        return user

    def list_all(self, *, offset: int = 0, limit: int = 50) -> tuple[list[User], int]:
        total = self.db.scalar(select(func.count()).select_from(User)) or 0
        stmt = (
            select(User)
            .order_by(User.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        users = list(self.db.scalars(stmt).all())
        return users, total

    def save(self, user: User) -> User:
        self.db.add(user)
        self.db.flush()
        self.db.refresh(user)
        return user
