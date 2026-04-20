"""
Common schemas used across the application.
"""
from typing import Any, Optional
from pydantic import BaseModel


class HealthCheckResponse(BaseModel):
    """Schema for health check endpoint"""

    status: str
    version: str
    environment: str
    services: dict[str, str]


class MessageResponse(BaseModel):
    """Schema for simple message responses"""

    message: str
    details: Optional[Any] = None
