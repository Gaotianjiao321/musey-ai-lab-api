"""
Settings-related schemas.
"""
from typing import Optional

from pydantic import BaseModel, Field


class Provider302SettingsResponse(BaseModel):
    """Public response for 302 provider settings."""

    configured: bool
    masked_api_key: Optional[str] = None
    base_url: str


class Provider302SettingsUpdateRequest(BaseModel):
    """Update payload for 302 provider settings."""

    api_key: str = Field(default="", max_length=512)
