"""
Authentication-related exceptions.
"""
from typing import Any, Optional
from app.exceptions.base import AppException


class InvalidTokenError(AppException):
    """Invalid token exception"""

    def __init__(
        self,
        message: str = "Invalid token",
        details: Optional[Any] = None,
    ):
        super().__init__(
            message=message,
            error_code="INVALID_TOKEN",
            status_code=401,
            details=details,
        )


class TokenExpiredError(AppException):
    """Token expired exception"""

    def __init__(
        self,
        message: str = "Token has expired",
        details: Optional[Any] = None,
    ):
        super().__init__(
            message=message,
            error_code="TOKEN_EXPIRED",
            status_code=401,
            details=details,
        )


class TokenRevokedError(AppException):
    """Token revoked exception"""

    def __init__(
        self,
        message: str = "Token has been revoked",
        details: Optional[Any] = None,
    ):
        super().__init__(
            message=message,
            error_code="TOKEN_REVOKED",
            status_code=401,
            details=details,
        )


class InvalidCredentialsError(AppException):
    """Invalid credentials exception"""

    def __init__(
        self,
        message: str = "Invalid username or password",
        details: Optional[Any] = None,
    ):
        super().__init__(
            message=message,
            error_code="INVALID_CREDENTIALS",
            status_code=401,
            details=details,
        )


class UserNotFoundError(AppException):
    """User not found exception"""

    def __init__(
        self,
        message: str = "User not found",
        details: Optional[Any] = None,
    ):
        super().__init__(
            message=message,
            error_code="USER_NOT_FOUND",
            status_code=404,
            details=details,
        )


class UserAlreadyExistsError(AppException):
    """User already exists exception"""

    def __init__(
        self,
        message: str = "User already exists",
        details: Optional[Any] = None,
    ):
        super().__init__(
            message=message,
            error_code="USER_ALREADY_EXISTS",
            status_code=409,
            details=details,
        )


class InactiveUserError(AppException):
    """Inactive user exception"""

    def __init__(
        self,
        message: str = "User account is inactive",
        details: Optional[Any] = None,
    ):
        super().__init__(
            message=message,
            error_code="INACTIVE_USER",
            status_code=403,
            details=details,
        )
