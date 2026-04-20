"""
Authentication service for user login/logout/token management.
"""
from sqlmodel.ext.asyncio.session import AsyncSession

from app.models.user import User
from app.services.user import UserService
from app.core.security import (
    create_access_token,
    create_refresh_token,
    verify_token,
    TokenType,
)
from app.config import get_settings
from app.schemas.user import UserResponse
from app.utils.logging import get_logger

settings = get_settings()
logger = get_logger(__name__)


class AuthService:
    """Service for user authentication business logic"""

    def __init__(self, session: AsyncSession):
        self.session = session
        self.user_service = UserService(session)

    async def login(self, email: str, password: str) -> dict:
        """
        Login user and generate JWT tokens.

        Args:
            email: Email address
            password: Password

        Returns:
            Dict with access_token, refresh_token, and user info
        """
        # Authenticate user
        user = await self.user_service.authenticate(email, password)

        # Generate JWT tokens
        access_token = create_access_token(user_id=user.id)
        refresh_token = create_refresh_token(user_id=user.id)

        logger.info(
            "User logged in",
            user_id=user.id,
            email=user.email,
        )

        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "expires_in": settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            "user": UserResponse.model_validate(user),
        }

    async def refresh_access_token(self, refresh_token: str) -> dict:
        """
        Refresh access token using refresh token.

        Args:
            refresh_token: Refresh token

        Returns:
            Dict with new access_token and refresh_token

        Raises:
            InvalidTokenError: If token is invalid
        """
        # Verify refresh token
        token_info = verify_token(refresh_token, token_type=TokenType.REFRESH)
        user_id = int(token_info.get("sub"))

        # Generate new tokens
        new_access_token = create_access_token(user_id=user_id)
        new_refresh_token = create_refresh_token(user_id=user_id)

        logger.info("User token refreshed", user_id=user_id)

        return {
            "access_token": new_access_token,
            "refresh_token": new_refresh_token,
            "token_type": "bearer",
            "expires_in": settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        }

    async def get_current_user(self, token: str) -> User:
        """
        Get current user from access token.

        Args:
            token: Access token

        Returns:
            User instance

        Raises:
            InvalidTokenError: If token is invalid
            ResourceNotFoundError: If user not found
        """
        token_info = verify_token(token, token_type=TokenType.ACCESS)
        user_id = int(token_info.get("sub"))

        user = await self.user_service.get_user(user_id)
        return user