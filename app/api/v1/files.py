"""
File upload API endpoints.
"""
import os
from typing import Optional
from fastapi import APIRouter, status, UploadFile, File, HTTPException, Query
from app.schemas.file import FileUploadResponse, FileDeleteRequest
from app.schemas.base import ResponseBase
from app.utils.oss import get_oss_uploader
from app.config import get_settings
from app.utils.logging import get_logger

settings = get_settings()
logger = get_logger(__name__)

router = APIRouter(prefix="/files", tags=["File Upload"])

# Domain replacement constants
OSS_DOMAIN = "musetopia-us.oss-us-east-1.aliyuncs.com"
DISPLAY_DOMAIN = "musetopia-us.museselect.com"


def _replace_oss_domain(url: str) -> str:
    """Replace OSS domain with display domain for frontend."""
    return url.replace(OSS_DOMAIN, DISPLAY_DOMAIN)


def validate_file_extension(filename: str) -> bool:
    """
    Validate file extension.

    Args:
        filename: Filename to validate

    Returns:
        True if extension is allowed
    """
    if not filename:
        return False

    _, ext = os.path.splitext(filename)
    ext = ext.lower().lstrip(".")

    return ext in settings.ALLOWED_EXTENSIONS


@router.post(
    "/upload",
    response_model=ResponseBase[FileUploadResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Upload file",
    description="Upload a file to Aliyun OSS and return the public URL",
)
async def upload_file(
    file: UploadFile = File(...),
    folder: Optional[str] = Query("museselect", description="Folder path in OSS, defaults to 'museselect'"),
) -> ResponseBase[FileUploadResponse]:
    """
    Upload file to OSS.

    Args:
        file: File to upload
        folder: Folder path in OSS (defaults to 'museselect')

    Returns:
        File upload response with URL
    """
    try:
        # Validate file extension
        if not validate_file_extension(file.filename):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File type not allowed. Allowed types: {', '.join(settings.ALLOWED_EXTENSIONS)}",
            )

        # Check file size
        file_data = await file.read()
        file_size = len(file_data)

        if file_size > settings.MAX_UPLOAD_SIZE:
            max_size_mb = settings.MAX_UPLOAD_SIZE / (1024 * 1024)
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"File size exceeds maximum allowed size ({max_size_mb}MB)",
            )

        # Reset file pointer
        await file.seek(0)

        # Upload to OSS
        uploader = get_oss_uploader()
        url = uploader.upload_file(
            file_data=file.file,
            filename=file.filename,
            folder=folder,
            content_type=file.content_type,
        )

        # Replace OSS domain with display domain for frontend
        display_url = _replace_oss_domain(url)

        logger.info(
            "File uploaded successfully",
            filename=file.filename,
            size=file_size,
            url=url,
        )

        return ResponseBase(
            success=True,
            data=FileUploadResponse(
                url=display_url,
                filename=file.filename,
                size=file_size,
                content_type=file.content_type,
                folder=folder,
            ),
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            "File upload failed",
            filename=file.filename,
            error=str(e),
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to upload file: {str(e)}",
        )


@router.post(
    "/upload-multiple",
    response_model=ResponseBase[list[FileUploadResponse]],
    status_code=status.HTTP_201_CREATED,
    summary="Upload multiple files",
    description="Upload multiple files to Aliyun OSS and return the public URLs",
)
async def upload_multiple_files(
    files: list[UploadFile] = File(...),
    folder: Optional[str] = Query("museselect", description="Folder path in OSS, defaults to 'museselect'"),
) -> ResponseBase[list[FileUploadResponse]]:
    """
    Upload multiple files to OSS.

    Args:
        files: Files to upload
        folder: Folder path in OSS (defaults to 'museselect')

    Returns:
        List of file upload responses with URLs
    """
    try:
        uploader = get_oss_uploader()
        results = []

        for file in files:
            # Validate file extension
            if not validate_file_extension(file.filename):
                logger.warning(
                    "Skipping file with invalid extension",
                    filename=file.filename,
                )
                continue

            # Check file size
            file_data = await file.read()
            file_size = len(file_data)

            if file_size > settings.MAX_UPLOAD_SIZE:
                logger.warning(
                    "Skipping file exceeding size limit",
                    filename=file.filename,
                    size=file_size,
                )
                continue

            # Reset file pointer
            await file.seek(0)

            # Upload to OSS
            url = uploader.upload_file(
                file_data=file.file,
                filename=file.filename,
                folder=folder,
                content_type=file.content_type,
            )

            # Replace OSS domain with display domain for frontend
            display_url = _replace_oss_domain(url)

            results.append(
                FileUploadResponse(
                    url=display_url,
                    filename=file.filename,
                    size=file_size,
                    content_type=file.content_type,
                    folder=folder,
                )
            )

        logger.info(
            "Multiple files uploaded successfully",
            count=len(results),
        )

        return ResponseBase(
            success=True,
            data=results,
        )

    except Exception as e:
        logger.error(
            "Multiple files upload failed",
            error=str(e),
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to upload files: {str(e)}",
        )


@router.delete(
    "/delete",
    response_model=ResponseBase[dict],
    status_code=status.HTTP_200_OK,
    summary="Delete file",
    description="Delete a file from Aliyun OSS",
)
async def delete_file(
    delete_data: FileDeleteRequest,
) -> ResponseBase[dict]:
    """
    Delete file from OSS.

    Args:
        delete_data: Delete request data

    Returns:
        Success message
    """
    try:
        uploader = get_oss_uploader()
        uploader.delete_file(delete_data.object_key)

        logger.info(
            "File deleted successfully",
            object_key=delete_data.object_key,
        )

        return ResponseBase(
            success=True,
            data={"message": "File deleted successfully"},
        )

    except Exception as e:
        logger.error(
            "File deletion failed",
            object_key=delete_data.object_key,
            error=str(e),
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete file: {str(e)}",
        )
