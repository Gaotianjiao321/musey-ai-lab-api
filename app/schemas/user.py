"""
User-related schemas for requests and responses.
"""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, EmailStr


class UserRegister(BaseModel):
    """Schema for user registration"""

    email: EmailStr = Field(..., description="Email address")
    password: str = Field(..., min_length=8, max_length=100, description="Password")
    first_name: Optional[str] = Field(None, max_length=100, description="First name")
    last_name: Optional[str] = Field(None, max_length=100, description="Last name")


class UserLogin(BaseModel):
    """Schema for user login"""

    email: EmailStr = Field(..., description="Email address")
    password: str = Field(..., min_length=8, max_length=100, description="Password")


class UserUpdate(BaseModel):
    """Schema for updating user information"""

    first_name: Optional[str] = Field(None, max_length=100)
    last_name: Optional[str] = Field(None, max_length=100)


class UserResponse(BaseModel):
    """Schema for user response"""

    id: int
    email: str
    first_name: Optional[str]
    last_name: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class UserChangePassword(BaseModel):
    """Schema for changing user password"""

    old_password: str = Field(..., min_length=8, max_length=100, description="Old password")
    new_password: str = Field(..., min_length=8, max_length=100, description="New password")


class RegisterResponse(BaseModel):
    """Schema for registration response with token"""

    id: int
    email: str
    first_name: Optional[str]
    last_name: Optional[str]
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int

    class Config:
        from_attributes = True