"""
Canvas BFF endpoints.
Provides a backend entrypoint for canvas file uploads and explicit 302-backed canvas APIs.
"""
from typing import Optional

from fastapi import APIRouter, File, Query, UploadFile, status

from app.config import get_settings
from app.exceptions.http import BadRequestException, InternalServerException
from app.schemas.base import ResponseBase
from app.schemas.canvas import (
    CanvasAnalyzeRequest,
    CanvasAsyncTaskHandleResponse,
    CanvasChatRequest,
    CanvasImageEditRequest,
    CanvasImageGenerateRequest,
    CanvasModelCatalogResponse,
    CanvasTaskResultResponse,
    CanvasTextResponse,
    CanvasTopazImageRequest,
    CanvasTopazVideoRequest,
    CanvasVideoGenerateRequest,
)
from app.schemas.file import FileUploadResponse
from app.services.canvas_provider_302 import get_canvas_provider_302_service
from app.utils.logging import get_logger
from app.utils.oss import get_oss_uploader

settings = get_settings()
logger = get_logger(__name__)
router = APIRouter(prefix="/canvas", tags=["Canvas BFF"])

OSS_DOMAIN = "musetopia-us.oss-us-east-1.aliyuncs.com"
DISPLAY_DOMAIN = "musetopia-us.museselect.com"


def _replace_oss_domain(url: str) -> str:
    return url.replace(OSS_DOMAIN, DISPLAY_DOMAIN)


def _validate_file_extension(filename: Optional[str]) -> bool:
    if not filename:
        return False

    lower_name = filename.lower()
    return any(lower_name.endswith(f".{ext}") for ext in settings.ALLOWED_EXTENSIONS)


@router.post(
    "/files/upload",
    response_model=ResponseBase[FileUploadResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Upload canvas file",
    description="Upload a canvas asset to OSS and return a public URL.",
)
async def upload_canvas_file(
    file: UploadFile = File(...),
    folder: Optional[str] = Query("canvas", description="OSS folder, defaults to canvas"),
) -> ResponseBase[FileUploadResponse]:
    if not _validate_file_extension(file.filename):
        raise BadRequestException(
            message="文件类型不支持。",
            details={"allowed_extensions": settings.ALLOWED_EXTENSIONS},
        )

    file_data = await file.read()
    file_size = len(file_data)

    if file_size > settings.MAX_UPLOAD_SIZE:
        raise BadRequestException(
            message="文件体积超过限制。",
            details={"max_size": settings.MAX_UPLOAD_SIZE, "actual_size": file_size},
        )

    await file.seek(0)
    uploader = get_oss_uploader()

    try:
        url = uploader.upload_file(
            file_data=file.file,
            filename=file.filename or "canvas-upload",
            folder=folder,
            content_type=file.content_type,
        )
    except Exception as exc:
        logger.error("canvas_file_upload_failed", filename=file.filename, error=str(exc))
        raise InternalServerException(
            message="画布文件上传失败，请稍后重试。",
            details=str(exc),
        ) from exc

    display_url = _replace_oss_domain(url)
    return ResponseBase(
        success=True,
        data=FileUploadResponse(
            url=display_url,
            filename=file.filename or "canvas-upload",
            size=file_size,
            content_type=file.content_type,
            folder=folder,
        ),
    )


@router.post(
    "/ai/chat",
    response_model=ResponseBase[CanvasTextResponse],
    summary="Canvas chat completion",
)
async def canvas_chat(payload: CanvasChatRequest) -> ResponseBase[CanvasTextResponse]:
    service = get_canvas_provider_302_service()
    result = service.chat_text(
        prompt=payload.prompt,
        model=payload.model,
        system_prompt=payload.system_prompt,
    )
    return ResponseBase(success=True, data=CanvasTextResponse(**result))


@router.get(
    "/ai/models",
    response_model=ResponseBase[CanvasModelCatalogResponse],
    summary="Canvas model catalog",
)
async def canvas_model_catalog() -> ResponseBase[CanvasModelCatalogResponse]:
    service = get_canvas_provider_302_service()
    result = service.get_model_catalog()
    return ResponseBase(success=True, data=CanvasModelCatalogResponse(**result))


@router.post(
    "/ai/analyze",
    response_model=ResponseBase[CanvasTextResponse],
    summary="Canvas image analysis",
)
async def canvas_analyze(payload: CanvasAnalyzeRequest) -> ResponseBase[CanvasTextResponse]:
    service = get_canvas_provider_302_service()
    result = service.analyze_image(
        image_src=payload.image_src,
        prompt=payload.prompt,
        model=payload.model,
    )
    return ResponseBase(success=True, data=CanvasTextResponse(**result))


@router.post(
    "/ai/image/generate",
    response_model=ResponseBase[CanvasTaskResultResponse],
    summary="Canvas image generation",
)
async def canvas_generate_image(payload: CanvasImageGenerateRequest) -> ResponseBase[CanvasTaskResultResponse]:
    service = get_canvas_provider_302_service()
    result = service.generate_image(
        prompt=payload.prompt,
        image_sources=payload.image_sources,
        model=payload.model,
        quantity=payload.quantity,
        aspect_ratio=payload.aspect_ratio,
    )
    return ResponseBase(success=True, data=CanvasTaskResultResponse(**result))


@router.post(
    "/ai/image/edit",
    response_model=ResponseBase[CanvasTaskResultResponse],
    summary="Canvas image editing",
)
async def canvas_edit_image(payload: CanvasImageEditRequest) -> ResponseBase[CanvasTaskResultResponse]:
    service = get_canvas_provider_302_service()
    result = service.edit_image(
        prompt=payload.prompt,
        image_sources=payload.image_sources,
        model=payload.model,
        quantity=payload.quantity,
        aspect_ratio=payload.aspect_ratio,
    )
    return ResponseBase(success=True, data=CanvasTaskResultResponse(**result))


@router.post(
    "/ai/video/generate",
    response_model=ResponseBase[CanvasAsyncTaskHandleResponse],
    summary="Canvas video task creation",
)
async def canvas_generate_video(payload: CanvasVideoGenerateRequest) -> ResponseBase[CanvasAsyncTaskHandleResponse]:
    service = get_canvas_provider_302_service()
    result = service.submit_video_task(
        prompt=payload.prompt,
        image_sources=payload.image_sources,
        model=payload.model,
        video_function=payload.video_function,
        aspect_ratio=payload.aspect_ratio,
        resolution=payload.resolution,
        video_duration=payload.video_duration,
        generate_audio=payload.generate_audio,
        seed=payload.seed,
    )
    return ResponseBase(success=True, data=CanvasAsyncTaskHandleResponse(**result))


@router.get(
    "/ai/tasks/{provider}/{task_id:path}",
    response_model=ResponseBase[CanvasTaskResultResponse],
    summary="Canvas async task query",
)
async def canvas_query_task(provider: str, task_id: str) -> ResponseBase[CanvasTaskResultResponse]:
    service = get_canvas_provider_302_service()
    result = service.poll_task(provider=provider, task_id=task_id)
    return ResponseBase(success=True, data=CanvasTaskResultResponse(**result))


@router.post(
    "/ai/topaz/image",
    response_model=ResponseBase[CanvasTaskResultResponse],
    summary="Canvas Topaz image enhancement",
)
async def canvas_topaz_image(payload: CanvasTopazImageRequest) -> ResponseBase[CanvasTaskResultResponse]:
    service = get_canvas_provider_302_service()
    result = service.enhance_image_with_topaz(
        image_src=payload.image_src,
        output_width=payload.output_width,
        output_height=payload.output_height,
    )
    return ResponseBase(success=True, data=CanvasTaskResultResponse(**result))


@router.post(
    "/ai/topaz/video",
    response_model=ResponseBase[CanvasTaskResultResponse],
    summary="Canvas Topaz video enhancement",
)
async def canvas_topaz_video(payload: CanvasTopazVideoRequest) -> ResponseBase[CanvasTaskResultResponse]:
    service = get_canvas_provider_302_service()
    result = service.enhance_video_with_topaz(video_src=payload.video_src)
    return ResponseBase(success=True, data=CanvasTaskResultResponse(**result))
