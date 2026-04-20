"""
User Authentication API endpoints.
"""
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.schemas.user import UserLogin, UserRegister, UserResponse, RegisterResponse, UserChangePassword
from app.schemas.auth import TokenResponse, RefreshTokenRequest
from app.schemas.base import ResponseBase
from app.services.auth import AuthService
from app.services.user import UserService
from app.api.deps import get_current_user, AuthenticatedUser
from app.core.security import create_access_token, create_refresh_token
from app.config import get_settings

settings = get_settings()
router = APIRouter(prefix="/user/auth", tags=["User Authentication"])


@router.post(
    "/register",
    response_model=ResponseBase[RegisterResponse],
    status_code=status.HTTP_201_CREATED,
    summary="User registration",
    description="Register a new user with email and password",
)
async def register(
    register_data: UserRegister,
    session: AsyncSession = Depends(get_session),
) -> ResponseBase[RegisterResponse]:
    """User registration endpoint"""
    user_service = UserService(session)
    user = await user_service.register(register_data)

    # Generate tokens
    access_token = create_access_token(user_id=user.id)
    refresh_token = create_refresh_token(user_id=user.id)

    return ResponseBase(
        success=True,
        data=RegisterResponse(
            id=user.id,
            email=user.email,
            first_name=user.first_name,
            last_name=user.last_name,
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        ),
    )


@router.post(
    "/login",
    response_model=ResponseBase[TokenResponse],
    status_code=status.HTTP_200_OK,
    summary="User login",
    description="Authenticate user with email and password, return access/refresh tokens",
)
async def login(
    login_data: UserLogin,
    session: AsyncSession = Depends(get_session),
) -> ResponseBase[TokenResponse]:
    """User login endpoint"""
    auth_service = AuthService(session)
    tokens = await auth_service.login(login_data.email, login_data.password)

    return ResponseBase(
        success=True,
        data=TokenResponse(**tokens),
    )


@router.post(
    "/refresh",
    response_model=ResponseBase[TokenResponse],
    status_code=status.HTTP_200_OK,
    summary="Refresh access token",
    description="Refresh access token using refresh token",
)
async def refresh_token(
    refresh_data: RefreshTokenRequest,
    session: AsyncSession = Depends(get_session),
) -> ResponseBase[TokenResponse]:
    """Refresh token endpoint"""
    auth_service = AuthService(session)
    tokens = await auth_service.refresh_access_token(refresh_data.refresh_token)

    return ResponseBase(
        success=True,
        data=TokenResponse(**tokens),
    )


@router.get(
    "/me",
    response_model=ResponseBase[UserResponse],
    status_code=status.HTTP_200_OK,
    summary="Get current user",
    description="Get current authenticated user information",
)
async def get_me(
    auth: AuthenticatedUser = Depends(get_current_user),
) -> ResponseBase[UserResponse]:
    """Get current user endpoint"""
    return ResponseBase(
        success=True,
        data=UserResponse.model_validate(auth.user),
    )


@router.post(
    "/change-password",
    response_model=ResponseBase[dict],
    status_code=status.HTTP_200_OK,
    summary="Change password",
    description="Change user password",
)
async def change_password(
    password_data: UserChangePassword,
    auth: AuthenticatedUser = Depends(get_current_user),
) -> ResponseBase[dict]:
    """Change password endpoint"""
    user_service = UserService(auth.session)
    await user_service.change_password(
        auth.user.id,
        password_data.old_password,
        password_data.new_password,
    )

    return ResponseBase(
        success=True,
        data={"message": "Password changed successfully"},
    )