"""
API dependencies for dependency injection.
"""
from dataclasses import dataclass
from typing import Optional
from fastapi import Depends, Header
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.security import verify_token, extract_token_from_header, TokenType
from app.models.user import User
from app.repositories.user import UserRepository
from app.exceptions.auth import InvalidTokenError
from app.utils.logging import get_logger

logger = get_logger(__name__)


@dataclass
class AuthenticatedUser:
    """Container for authenticated user and database session.

    This class bundles the user and session together to prevent
    multiple session creation in a single request (the multi-session
    injection problem).
    """
    user: User
    session: AsyncSession


async def get_current_user(
    session: AsyncSession = Depends(get_session),
    authorization: Optional[str] = Header(None),
) -> AuthenticatedUser:
    """
    Dependency to get the current authenticated user.

    Returns an AuthenticatedUser containing both the user and session,
    so endpoints can reuse the session instead of injecting another one.

    Args:
        session: Database session
        authorization: Authorization header

    Returns:
        AuthenticatedUser containing user and session

    Raises:
        InvalidTokenError: If token is invalid or missing
    """
    # Extract token from header
    token = extract_token_from_header(authorization)

    # Verify JWT token
    token_info = verify_token(token, token_type=TokenType.ACCESS)

    # Get user ID from token
    user_id = int(token_info.get("sub"))

    # Get user from database
    user_repo = UserRepository(session)
    user = await user_repo.get_by_id(user_id)

    if not user:
        raise InvalidTokenError("User not found")

    return AuthenticatedUser(user=user, session=session)