"""
User Management API endpoints.
"""
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.schemas.user import UserResponse, UserUpdate
from app.schemas.base import ResponseBase
from app.services.user import UserService
from app.api.deps import get_current_user, AuthenticatedUser

router = APIRouter(prefix="/user", tags=["User Management"])


@router.get(
    "/me",
    response_model=ResponseBase[UserResponse],
    status_code=status.HTTP_200_OK,
    summary="Get current user",
    description="Get current authenticated user information",
)
async def get_current_user_info(
    auth: AuthenticatedUser = Depends(get_current_user),
) -> ResponseBase[UserResponse]:
    """Get current user endpoint"""
    return ResponseBase(
        success=True,
        data=UserResponse.model_validate(auth.user),
    )


@router.put(
    "/me",
    response_model=ResponseBase[UserResponse],
    status_code=status.HTTP_200_OK,
    summary="Update current user",
    description="Update current authenticated user information",
)
async def update_current_user(
    user_data: UserUpdate,
    auth: AuthenticatedUser = Depends(get_current_user),
) -> ResponseBase[UserResponse]:
    """Update current user endpoint"""
    user_service = UserService(auth.session)
    user = await user_service.update_user(auth.user.id, user_data)

    return ResponseBase(
        success=True,
        data=UserResponse.model_validate(user),
    )