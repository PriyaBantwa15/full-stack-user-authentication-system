from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, require_admin, require_verified_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.common import ErrorResponse, MessageResponse
from app.schemas.user import UserListResponse, UserResponse
from app.services.user_service import UserService

router = APIRouter(prefix="/users", tags=["Users"])


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get authenticated user profile",
    responses={401: {"model": ErrorResponse, "description": "Not authenticated"}},
)
def get_my_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserResponse:
    return UserService(db).get_profile(current_user)


@router.get(
    "/verified-workspace",
    response_model=MessageResponse,
    summary="Protected endpoint requiring a verified email address",
    responses={
        401: {"model": ErrorResponse, "description": "Not authenticated"},
        403: {"model": ErrorResponse, "description": "Email verification required"},
    },
)
def verified_workspace(current_user: User = Depends(require_verified_user)) -> MessageResponse:
    return MessageResponse(
        message=f"Welcome {current_user.name}, your verified workspace is unlocked."
    )


@router.get(
    "",
    response_model=UserListResponse,
    summary="List all user accounts (Admin only)",
    responses={
        401: {"model": ErrorResponse, "description": "Not authenticated"},
        403: {"model": ErrorResponse, "description": "Admin role required"},
    },
)
def list_users(
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> UserListResponse:
    return UserService(db).list_users(offset=offset, limit=limit)
