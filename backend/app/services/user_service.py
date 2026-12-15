from sqlalchemy.orm import Session

from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserListResponse, UserResponse


class UserService:
    """Business logic for user profile retrieval and admin user directory."""

    def __init__(self, db: Session) -> None:
        self.users = UserRepository(db)

    def get_profile(self, user: User) -> UserResponse:
        return UserResponse.model_validate(user)

    def list_users(self, *, offset: int = 0, limit: int = 50) -> UserListResponse:
        users, total = self.users.list_all(offset=offset, limit=limit)
        return UserListResponse(
            users=[UserResponse.model_validate(u) for u in users],
            total=total,
        )
