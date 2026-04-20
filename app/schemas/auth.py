"""
Authentication-related schemas.
"""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    """Schema for login request"""

    email: str = Field(..., description="Email address")
    password: str = Field(..., min_length=8, max_length=100)


class TokenResponse(BaseModel):
    """Schema for token response"""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class RefreshTokenRequest(BaseModel):
    """Schema for refresh token request"""

    refresh_token: str


class TokenPayload(BaseModel):
    """Schema for token payload"""

    sub: str
    exp: datetime
    type: str