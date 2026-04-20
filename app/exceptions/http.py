"""
HTTP-related exceptions.
"""
from typing import Any, Optional
from app.exceptions.base import AppException


class NotFoundException(AppException):
    """Resource not found exception"""

    def __init__(
        self,
        message: str = "Resource not found",
        details: Optional[Any] = None,
    ):
        super().__init__(
            message=message,
            error_code="NOT_FOUND",
            status_code=404,
            details=details,
        )


class BadRequestException(AppException):
    """Bad request exception"""

    def __init__(
        self,
        message: str = "Bad request",
        details: Optional[Any] = None,
    ):
        super().__init__(
            message=message,
            error_code="BAD_REQUEST",
            status_code=400,
            details=details,
        )


class UnauthorizedException(AppException):
    """Unauthorized exception"""

    def __init__(
        self,
        message: str = "Unauthorized",
        details: Optional[Any] = None,
    ):
        super().__init__(
            message=message,
            error_code="UNAUTHORIZED",
            status_code=401,
            details=details,
        )


class ForbiddenException(AppException):
    """Forbidden exception"""

    def __init__(
        self,
        message: str = "Forbidden",
        details: Optional[Any] = None,
    ):
        super().__init__(
            message=message,
            error_code="FORBIDDEN",
            status_code=403,
            details=details,
        )


class ConflictException(AppException):
    """Conflict exception (e.g., duplicate resource)"""

    def __init__(
        self,
        message: str = "Conflict",
        details: Optional[Any] = None,
    ):
        super().__init__(
            message=message,
            error_code="CONFLICT",
            status_code=409,
            details=details,
        )


class InternalServerException(AppException):
    """Internal server error exception"""

    def __init__(
        self,
        message: str = "Internal server error",
        details: Optional[Any] = None,
    ):
        super().__init__(
            message=message,
            error_code="INTERNAL_SERVER_ERROR",
            status_code=500,
            details=details,
        )
