"""
JWT token management for authentication.
Stateless authentication using python-jose.
"""
from datetime import datetime, timezone, timedelta
from typing import Optional
from jose import jwt, JWTError

from app.config import get_settings
from app.utils.logging import get_logger

settings = get_settings()
logger = get_logger(__name__)


class TokenType:
    """Token type constants"""
    ACCESS = "access"
    REFRESH = "refresh"


def create_access_token(
    user_id: int,
    expires_delta: Optional[timedelta] = None,
) -> str:
    """
    Create a JWT access token.

    Args:
        user_id: User ID
        expires_delta: Custom expiration time

    Returns:
        JWT token string
    """
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    to_encode = {
        "sub": str(user_id),
        "exp": expire,
        "type": TokenType.ACCESS,
    }
    token = jwt.encode(
        to_encode,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )
    logger.debug("Access token created", user_id=user_id, expires_at=expire.isoformat())
    return token


def create_refresh_token(
    user_id: int,
    expires_delta: Optional[timedelta] = None,
) -> str:
    """
    Create a JWT refresh token.

    Args:
        user_id: User ID
        expires_delta: Custom expiration time

    Returns:
        JWT token string
    """
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(days=settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS)
    )
    to_encode = {
        "sub": str(user_id),
        "exp": expire,
        "type": TokenType.REFRESH,
    }
    token = jwt.encode(
        to_encode,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )
    logger.debug("Refresh token created", user_id=user_id, expires_at=expire.isoformat())
    return token


def verify_token(token: str, token_type: str = TokenType.ACCESS) -> dict:
    """
    Verify a JWT token.

    Args:
        token: JWT token string
        token_type: Expected token type

    Returns:
        Token payload dict

    Raises:
        InvalidTokenError: If token is invalid
    """
    from app.exceptions.auth import InvalidTokenError

    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )
    except JWTError as e:
        logger.warning("Token decode failed", error=str(e))
        raise InvalidTokenError("Token is invalid or has expired")

    if payload.get("type") != token_type:
        logger.warning(
            "Invalid token type",
            expected=token_type,
            actual=payload.get("type"),
        )
        raise InvalidTokenError("Invalid token type")

    return payload


def extract_token_from_header(authorization: str) -> str:
    """
    Extract token from Authorization header.

    Args:
        authorization: Authorization header value

    Returns:
        Token string

    Raises:
        InvalidTokenError: If header format is invalid
    """
    from app.exceptions.auth import InvalidTokenError

    if not authorization:
        raise InvalidTokenError("Missing Authorization header")

    parts = authorization.split()

    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise InvalidTokenError(
            "Invalid Authorization header format. Expected: Bearer <token>"
        )

    return parts[1]