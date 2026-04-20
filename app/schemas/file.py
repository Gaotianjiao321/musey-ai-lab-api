"""
File upload schemas.
"""
from typing import Optional
from pydantic import BaseModel


class FileUploadResponse(BaseModel):
    """Schema for file upload response"""

    url: str
    filename: str
    size: int
    content_type: Optional[str] = None
    folder: Optional[str] = None


class FileDeleteRequest(BaseModel):
    """Schema for file delete request"""

    object_key: str
