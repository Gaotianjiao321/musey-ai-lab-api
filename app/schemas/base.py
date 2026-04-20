"""
Base response schemas for API responses.
"""
from typing import Generic, TypeVar, Optional, Any
from pydantic import BaseModel

T = TypeVar("T")


class ResponseBase(BaseModel, Generic[T]):
    """
    Standard API response format.
    All API responses should use this format for consistency.
    """

    success: bool
    error: Optional[dict[str, Any]] = None
    data: Optional[T] = None


class PaginatedResponseBase(BaseModel, Generic[T]):
    """
    Paginated response format for list endpoints.
    """

    success: bool
    error: Optional[dict[str, Any]] = None
    data: Optional[list[T]] = None
    total: int
    page: int
    page_size: int
    total_pages: int
