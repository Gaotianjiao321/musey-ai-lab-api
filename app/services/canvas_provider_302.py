import base64
import mimetypes
import re
import time
from dataclasses import dataclass
from io import BytesIO
from typing import Any, Literal
from urllib.parse import urlencode
from uuid import uuid4

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from app.config import get_settings
from app.exceptions.base import AppException
from app.exceptions.http import BadRequestException, InternalServerException
from app.utils.logging import get_logger
from app.utils.oss import get_oss_uploader

settings = get_settings()
logger = get_logger(__name__)

DEFAULT_TEXT_MODEL = "gpt-4o-mini"
DEFAULT_VISION_MODEL = "gpt-4o-mini"
DEFAULT_IMAGE_MODEL = "gemini-3.1-flash-image-preview"
DEFAULT_IMAGE_EDIT_MODEL = "gemini-3.1-flash-image-preview"
DEFAULT_VIDEO_MODEL = "veo3.1"
REQUEST_ID_PREFIX = "canvasreq_"

IMAGE_MODEL_ALIASES = {
    "gpt-image-2-plus": "gpt-image-2-plus",
    "gemini-3.1-flash-image-preview": "gemini-3.1-flash-image-preview",
    "nanobanana-2": "gemini-3.1-flash-image-preview",
    "doubao-seedream-5-0-260128": "doubao-seedream-5-0-260128",
    "seedream5.0": "doubao-seedream-5-0-260128",
    "wan2.7-image-pro": "wan2.7-image-pro",
}

IMAGE_EDIT_MODEL_ALIASES = IMAGE_MODEL_ALIASES.copy()

TEXT_MODEL_ALIASES = {
    "gpt-4o-mini": "gpt-4o-mini",
    "gpt-4.1-mini": "gpt-4.1-mini",
    "MiniMax-M2.7-highspeed": "MiniMax-M2.7-highspeed",
}

VISION_MODEL_ALIASES = {
    "gpt-4o-mini": "gpt-4o-mini",
    "gpt-4o": "gpt-4o",
}

VIDEO_MODEL_ALIASES = {
    "kling-o3": "kling-video-o3-std",
    "kling-o3-video": "kling-video-o3-std",
    "kling-video-o3-std": "kling-video-o3-std",
    "Kling O3 视频生成": "kling-video-o3-std",
    "kling-video-o3-pro": "kling-video-o3-pro",
    "viduq3-turbo": "viduq3-turbo",
    "vidu-q3-turbo": "viduq3-turbo",
    "veo3.1": "veo3.1",
    "veo3.1-pro": "veo3.1-pro",
    "doubao-seedance-2-0-fast-260128": "doubao-seedance-2-0-fast-260128",
}

ALLOWED_UPSTREAM_ROUTES: dict[str, tuple[re.Pattern[str], ...]] = {
    "POST": (
        re.compile(r"/v1/chat/completions"),
        re.compile(r"/v1/images/generations"),
        re.compile(r"/v1/images/edits"),
        re.compile(r"/aliyun/api/v1/services/aigc/multimodal-generation/generation"),
        re.compile(r"/ws/api/v3/bytedance/seedream-v4"),
        re.compile(r"/ws/api/v3/bytedance/seedream-v4/sequential"),
        re.compile(r"/ws/api/v3/google/veo3\.1/text-to-video"),
        re.compile(r"/ws/api/v3/google/veo3\.1/image-to-video"),
        re.compile(r"/ws/api/v3/google/veo3\.1/reference-to-video"),
        re.compile(r"/ws/api/v3/kwaivgi/kling-video-o3-std/text-to-video"),
        re.compile(r"/ws/api/v3/kwaivgi/kling-video-o3-std/image-to-video"),
        re.compile(r"/ws/api/v3/kwaivgi/kling-video-o3-std/reference-to-video"),
        re.compile(r"/ws/api/v3/kwaivgi/kling-video-o3-std/video-edit"),
        re.compile(r"/ws/api/v3/kwaivgi/kling-video-o3-pro/text-to-video"),
        re.compile(r"/ws/api/v3/kwaivgi/kling-video-o3-pro/image-to-video"),
        re.compile(r"/ws/api/v3/kwaivgi/kling-video-o3-pro/reference-to-video"),
        re.compile(r"/ws/api/v3/kwaivgi/kling-video-o3-pro/video-edit"),
        re.compile(r"/vidu/ent/v2/text2video"),
        re.compile(r"/vidu/ent/v2/img2video"),
        re.compile(r"/vidu/ent/v2/reference2video"),
        re.compile(r"/vidu/ent/v2/start-end2video"),
        re.compile(r"/volcengine/api/v3/contents/generations/tasks"),
        re.compile(r"/302/submit/veo3-pro"),
        re.compile(r"/302/submit/veo3-pro-frames"),
        re.compile(r"/topazlabs/image/v1/enhance-gen/async"),
        re.compile(r"/topazlabs/video"),
    ),
    "GET": (
        re.compile(r"/302/submit/veo3-pro"),
        re.compile(r"/302/submit/veo3-pro-frames"),
        re.compile(r"/ws/api/v3/predictions/[^/?]+/result"),
        re.compile(r"/vidu/ent/v2/tasks/[^/?]+/creations"),
        re.compile(r"/volcengine/api/v3/contents/generations/tasks/[^/?]+"),
        re.compile(r"/topazlabs/image/v1/status/[^/?]+"),
        re.compile(r"/topazlabs/image/v1/download/[^/?]+"),
        re.compile(r"/topazlabs/video/[^/?]+/status"),
    ),
}

ERROR_STATUS_MAP = {
    "MISSING_API_KEY": 500,
    "MODEL_UNSUPPORTED": 400,
    "REQUEST_INVALID": 400,
    "MEDIA_UPLOAD_FAILED": 502,
    "MODEL_UNAVAILABLE": 503,
    "UPSTREAM_UNAVAILABLE": 502,
    "UPSTREAM_BAD_RESPONSE": 502,
    "TASK_TIMEOUT": 504,
    "REQUEST_FAILED": 502,
    "MISSING_MEDIA": 502,
    "TASK_FAILED": 502,
    "INTERNAL_SERVER_ERROR": 500,
}

CAPACITY_ERROR_TOKENS = (
    "no available models",
    "no available channels",
    "temporarily unavailable",
    "capacity",
    "overloaded",
)

UNSUPPORTED_FUNCTIONS = {"avatar-broadcast", "video-stitch"}
VIDEO_UI_TO_CANONICAL = {
    "omni-reference": "reference-to-video",
    "storyboard-reference": "reference-to-video",
    "image-to-video": "image-to-video",
    "video-edit": "video-edit",
    "video-reference": "video-edit",
}


def _normalize_detail(value: str | None) -> str:
    return (value or "").replace("\n", " ").strip()[:240]


def _message_of(value: Any) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, (int, float, bool)):
        return str(value)
    if isinstance(value, list):
        return " | ".join(filter(None, (_message_of(item) for item in value)))
    if isinstance(value, dict):
        for key in ("message", "error", "detail", "details", "msg"):
            nested = _message_of(value.get(key))
            if nested:
                return nested
        return str(value)
    return ""


def _payload_message(payload: Any, fallback: str) -> str:
    return (
        _message_of(getattr(payload, "get", lambda *_: None)("error"))
        or _message_of(getattr(payload, "get", lambda *_: None)("message"))
        or _message_of(getattr(payload, "get", lambda *_: None)("detail"))
        or _message_of(getattr(payload, "get", lambda *_: None)("details"))
        or _message_of(getattr(payload, "get", lambda *_: None)("msg"))
        or fallback
    )


def _sanitize_url_for_log(value: str | None) -> str | None:
    if not value:
        return None
    return value.split("?", 1)[0]


def _build_request_id() -> str:
    return f"{REQUEST_ID_PREFIX}{uuid4().hex[:12]}"


def _extract_request_id(parts: list[str]) -> tuple[list[str], str | None]:
    if parts and parts[-1].startswith(REQUEST_ID_PREFIX):
        return parts[:-1], parts[-1]
    return parts, None


def _infer_error_code(message: str, status: int | None) -> str:
    normalized = _normalize_detail(message).lower()
    if status in (401, 403) or any(
        token in normalized
        for token in ("api key", "unauthorized", "invalid token", "invalid api key")
    ):
        return "MISSING_API_KEY"
    if any(
        token in normalized
        for token in (
            "model unsupported",
            "not support this function",
            "not support this model",
            "功能不支持",
            "不支持当前功能",
        )
    ):
        return "MODEL_UNSUPPORTED"
    if status == 400 or any(
        token in normalized
        for token in (
            "invalid parameter",
            "missing required",
            "bad request",
            "request validation failed",
            "参数错误",
            "参数缺失",
        )
    ):
        return "REQUEST_INVALID"
    if status == 404 or status == 503 or any(token in normalized for token in CAPACITY_ERROR_TOKENS) or any(
        token in normalized
        for token in (
            "model not found",
            "model unavailable",
            "unsupported model",
            "invalid model",
            "模型不可用",
            "模型不存在",
        )
    ):
        return "MODEL_UNAVAILABLE"
    if status == 504 or any(token in normalized for token in ("timed out", "timeout", "超时")):
        return "TASK_TIMEOUT"
    if any(
        token in normalized
        for token in (
            "did not return a task id",
            "returned no image result",
            "completed without media",
            "without download url",
            "无可用结果",
        )
    ):
        return "UPSTREAM_BAD_RESPONSE"
    if status is not None and status >= 500:
        return "UPSTREAM_UNAVAILABLE"
    return "REQUEST_FAILED"


def _user_message(message: str, code: str) -> str:
    detail = _normalize_detail(message)
    lower = detail.lower()
    if code == "MISSING_API_KEY":
        return "后端未配置有效的 302 API Key，请联系管理员。"
    if code == "MODEL_UNSUPPORTED":
        return detail if re.search(r"[\u4e00-\u9fff]", detail) else "当前模型不支持所选功能，请切换功能或模型后重试。"
    if code == "REQUEST_INVALID":
        return detail if re.search(r"[\u4e00-\u9fff]", detail) else "当前请求参数不成立，请检查输入后重试。"
    if code == "MEDIA_UPLOAD_FAILED":
        return detail if re.search(r"[\u4e00-\u9fff]", detail) else "项目素材上传失败，请稍后重试。"
    if code == "MODEL_UNAVAILABLE":
        return detail if re.search(r"[\u4e00-\u9fff]", detail) else "当前模型暂不可用，请切换模型后重试。"
    if code == "TASK_TIMEOUT":
        return "302 任务处理超时，请稍后重试。"
    if code == "UPSTREAM_UNAVAILABLE":
        return detail if re.search(r"[\u4e00-\u9fff]", detail) else "302 上游服务暂时不可用，请稍后重试。"
    if code in ("UPSTREAM_BAD_RESPONSE", "MISSING_MEDIA"):
        return detail if re.search(r"[\u4e00-\u9fff]", detail) else "302 返回了无效结果，请稍后重试。"
    if "failed to fetch" in lower or "network error" in lower or "fetch failed" in lower:
        return "后端连接 302 官方接口失败，请稍后重试。"
    if detail:
        return detail if re.search(r"[\u4e00-\u9fff]", detail) else f"302 请求失败，请稍后重试。详情：{detail}"
    return "302 请求失败，请稍后重试。"


def _provider_error(
    message: str,
    *,
    code: str | None = None,
    status: int | None = None,
    retryable: bool | None = None,
    request_id: str | None = None,
    upstream_status: int | None = None,
    upstream_path: str | None = None,
) -> dict[str, Any]:
    normalized_code = code or _infer_error_code(message, status)
    http_status = ERROR_STATUS_MAP.get(normalized_code, status or 500)
    return {
        "code": normalized_code,
        "message": _user_message(message, normalized_code),
        "retryable": retryable if retryable is not None else http_status >= 500,
        "status": http_status,
        "detail": _normalize_detail(message) or None,
        "request_id": request_id,
        "upstream_status": upstream_status,
        "upstream_path": upstream_path,
    }


def _raise_provider_error(
    message: str,
    *,
    code: str | None = None,
    status: int | None = None,
    retryable: bool | None = None,
    request_id: str | None = None,
    upstream_status: int | None = None,
    upstream_path: str | None = None,
) -> None:
    error = _provider_error(
        message,
        code=code,
        status=status,
        retryable=retryable,
        request_id=request_id,
        upstream_status=upstream_status,
        upstream_path=upstream_path,
    )
    raise AppException(
        message=error["message"],
        error_code=error["code"],
        status_code=error["status"],
        details=error,
    )


@dataclass(frozen=True)
class CanvasModelMetadata:
    id: str
    label: str
    kind: Literal["text", "vision", "image", "video"]
    provider_family: str
    supported_functions: tuple[str, ...] = ()
    input_requirements: dict[str, dict[str, tuple[str, ...]]] | None = None
    default_params: dict[str, Any] | None = None
    parameter_capabilities: dict[str, Any] | None = None


@dataclass(frozen=True)
class ImageModelConfig:
    metadata: CanvasModelMetadata
    create_endpoint: str
    edit_endpoint: str | None = None
    fetch_endpoint: str | None = None
    endpoint_type: Literal["openai-image", "chat-image", "wavespeed-image", "aliyun-image"] = "openai-image"
    upstream_create_model: str | None = None
    upstream_edit_model: str | None = None


@dataclass(frozen=True)
class VideoModeConfig:
    metadata: CanvasModelMetadata
    endpoint_type: Literal["veo3-pro", "volcengine", "vidu-v2", "wavespeed"]
    endpoint: str | None = None
    endpoint_by_mode: dict[str, str] | None = None
    fetch_endpoint: str | None = None
    supports_audio: bool = False
    upstream_model: str | None = None


DEFAULT_IMAGE_PARAMETER_CAPABILITIES = {
    "aspect_ratios": ["1:1", "4:3", "3:4", "16:9", "9:16", "3:2", "2:3", "21:9"],
    "resolutions": ["2K", "4K"],
    "video_durations": [],
    "supports_generate_audio": False,
    "best_effort_fields": [],
    "function_overrides": {},
}

DEFAULT_VIDEO_PARAMETER_CAPABILITIES = {
    "aspect_ratios": ["9:16", "16:9", "1:1", "4:5", "3:4", "21:9"],
    "resolutions": ["720p", "1080p"],
    "video_durations": ["4", "6", "8"],
    "supports_generate_audio": True,
    "best_effort_fields": [],
    "function_overrides": {},
}


TEXT_MODEL_METADATA: dict[str, CanvasModelMetadata] = {
    "gpt-4o-mini": CanvasModelMetadata(
        id="gpt-4o-mini",
        label="GPT-4o Mini",
        kind="text",
        provider_family="openai-chat",
        supported_functions=("chat",),
        default_params={},
    ),
    "gpt-4.1-mini": CanvasModelMetadata(
        id="gpt-4.1-mini",
        label="GPT-4.1 Mini",
        kind="text",
        provider_family="openai-chat",
        supported_functions=("chat",),
        default_params={},
    ),
}

VISION_MODEL_METADATA: dict[str, CanvasModelMetadata] = {
    "gpt-4o-mini": CanvasModelMetadata(
        id="gpt-4o-mini",
        label="GPT-4o Mini Vision",
        kind="vision",
        provider_family="openai-chat",
        supported_functions=("image-analysis",),
        default_params={},
    ),
    "gpt-4o": CanvasModelMetadata(
        id="gpt-4o",
        label="GPT-4o Vision",
        kind="vision",
        provider_family="openai-chat",
        supported_functions=("image-analysis",),
        default_params={},
    ),
}

IMAGE_MODEL_CONFIGS: dict[str, ImageModelConfig] = {
    "gpt-image-2-plus": ImageModelConfig(
        metadata=CanvasModelMetadata(
            id="gpt-image-2-plus",
            label="GPT Image 2 Plus",
            kind="image",
            provider_family="openai-images",
            supported_functions=("text-to-image", "image-edit"),
            input_requirements={
                "text-to-image": {"required": (), "optional": ("prompt",)},
                "image-edit": {"required": ("image",), "optional": ("prompt",)},
            },
            default_params={"resolution": "1024", "aspect_ratio": "1:1", "quantity": 1},
            parameter_capabilities=DEFAULT_IMAGE_PARAMETER_CAPABILITIES,
        ),
        create_endpoint="/v1/images/generations",
        edit_endpoint="/v1/images/edits",
        endpoint_type="openai-image",
        upstream_create_model="gpt-image-2-plus",
        upstream_edit_model="gpt-image-2-plus",
    ),
    "gemini-3.1-flash-image-preview": ImageModelConfig(
        metadata=CanvasModelMetadata(
            id="gemini-3.1-flash-image-preview",
            label="Gemini 3.1 Flash Image Preview",
            kind="image",
            provider_family="openai-images",
            supported_functions=("text-to-image", "image-edit", "image-variation"),
            input_requirements={
                "text-to-image": {"required": (), "optional": ("prompt",)},
                "image-edit": {"required": ("image",), "optional": ("prompt",)},
                "image-variation": {"required": ("image",), "optional": ("prompt",)},
            },
            default_params={"resolution": "1024", "aspect_ratio": "1:1", "quantity": 1},
            parameter_capabilities=DEFAULT_IMAGE_PARAMETER_CAPABILITIES,
        ),
        create_endpoint="/v1/chat/completions",
        edit_endpoint="/v1/chat/completions",
        endpoint_type="chat-image",
        upstream_create_model="gemini-3.1-flash-image-preview",
        upstream_edit_model="gemini-3.1-flash-image-preview",
    ),
    "doubao-seedream-5-0-260128": ImageModelConfig(
        metadata=CanvasModelMetadata(
            id="doubao-seedream-5-0-260128",
            label="豆包 Seedream 5.0",
            kind="image",
            provider_family="wavespeed-image",
            supported_functions=("text-to-image", "image-edit", "multi-image-reference"),
            input_requirements={
                "text-to-image": {"required": (), "optional": ("prompt",)},
                "image-edit": {"required": ("image",), "optional": ("prompt",)},
                "multi-image-reference": {"required": ("image",), "optional": ("prompt",)},
            },
            default_params={"resolution": "2K", "aspect_ratio": "1:1", "quantity": 1},
            parameter_capabilities=DEFAULT_IMAGE_PARAMETER_CAPABILITIES,
        ),
        create_endpoint="/ws/api/v3/bytedance/seedream-v4",
        edit_endpoint="/ws/api/v3/bytedance/seedream-v4/sequential",
        fetch_endpoint="/ws/api/v3/predictions/{task_id}/result",
        endpoint_type="wavespeed-image",
    ),
    "wan2.7-image-pro": ImageModelConfig(
        metadata=CanvasModelMetadata(
            id="wan2.7-image-pro",
            label="Wan 2.7 Image Pro",
            kind="image",
            provider_family="aliyun-image",
            supported_functions=("text-to-image", "image-edit", "multi-image-reference"),
            input_requirements={
                "text-to-image": {"required": (), "optional": ("prompt",)},
                "image-edit": {"required": ("image",), "optional": ("prompt",)},
                "multi-image-reference": {"required": ("image",), "optional": ("prompt",)},
            },
            default_params={"resolution": "2K", "aspect_ratio": "1:1", "quantity": 1},
            parameter_capabilities=DEFAULT_IMAGE_PARAMETER_CAPABILITIES,
        ),
        create_endpoint="/aliyun/api/v1/services/aigc/multimodal-generation/generation",
        edit_endpoint="/aliyun/api/v1/services/aigc/multimodal-generation/generation",
        endpoint_type="aliyun-image",
        upstream_create_model="wan2.7-image-pro",
        upstream_edit_model="wan2.7-image-pro",
    ),
}

VIDEO_MODEL_CONFIGS: dict[str, VideoModeConfig] = {
    "veo3.1": VideoModeConfig(
        metadata=CanvasModelMetadata(
            id="veo3.1",
            label="Veo 3.1",
            kind="video",
            provider_family="wavespeed-video",
            supported_functions=("text-to-video", "image-to-video", "reference-to-video"),
            input_requirements={
                "text-to-video": {"required": (), "optional": ("prompt",)},
                "image-to-video": {"required": ("image",), "optional": ("prompt",)},
                "reference-to-video": {"required": ("image",), "optional": ("prompt",)},
            },
            default_params={"resolution": "720p", "aspect_ratio": "9:16", "video_duration": "4", "generate_audio": False},
            parameter_capabilities={
                **DEFAULT_VIDEO_PARAMETER_CAPABILITIES,
                "resolutions": ["720p"],
                "function_overrides": {
                    "reference-to-video": {
                        "aspect_ratios": [],
                        "resolutions": [],
                        "best_effort_fields": ["aspect_ratio", "resolution"],
                    }
                },
            },
        ),
        endpoint_type="wavespeed",
        endpoint_by_mode={
            "text-to-video": "/ws/api/v3/google/veo3.1/text-to-video",
            "image-to-video": "/ws/api/v3/google/veo3.1/image-to-video",
            "reference-to-video": "/ws/api/v3/google/veo3.1/reference-to-video",
        },
        fetch_endpoint="/ws/api/v3/predictions/{task_id}/result",
        supports_audio=True,
    ),
    "veo3.1-pro": VideoModeConfig(
        metadata=CanvasModelMetadata(
            id="veo3.1-pro",
            label="Veo 3.1 Pro",
            kind="video",
            provider_family="veo3-pro",
            supported_functions=("text-to-video", "image-to-video"),
            input_requirements={
                "text-to-video": {"required": (), "optional": ("prompt",)},
                "image-to-video": {"required": ("image",), "optional": ("prompt",)},
            },
            default_params={"aspect_ratio": "16:9", "video_duration": "8", "generate_audio": True},
            parameter_capabilities={
                "aspect_ratios": [],
                "resolutions": [],
                "video_durations": [],
                "supports_generate_audio": False,
                "best_effort_fields": ["aspect_ratio", "resolution", "video_duration", "generate_audio"],
                "function_overrides": {},
            },
        ),
        endpoint_type="veo3-pro",
        endpoint_by_mode={
            "text-to-video": "/302/submit/veo3-pro",
            "image-to-video": "/302/submit/veo3-pro-frames",
        },
        fetch_endpoint="/302/submit/veo3-pro",
        supports_audio=True,
    ),
    "kling-video-o3-std": VideoModeConfig(
        metadata=CanvasModelMetadata(
            id="kling-video-o3-std",
            label="Kling O3 Standard",
            kind="video",
            provider_family="wavespeed-video",
            supported_functions=("text-to-video", "image-to-video", "reference-to-video", "video-edit"),
            input_requirements={
                "text-to-video": {"required": (), "optional": ("prompt",)},
                "image-to-video": {"required": ("image",), "optional": ("prompt", "end_image")},
                "reference-to-video": {"required": ("image",), "optional": ("prompt",)},
                "video-edit": {"required": ("video",), "optional": ("prompt",)},
            },
            default_params={"resolution": "1080p", "aspect_ratio": "16:9", "video_duration": "5", "generate_audio": True},
            parameter_capabilities=DEFAULT_VIDEO_PARAMETER_CAPABILITIES,
        ),
        endpoint_type="wavespeed",
        endpoint_by_mode={
            "text-to-video": "/ws/api/v3/kwaivgi/kling-video-o3-std/text-to-video",
            "image-to-video": "/ws/api/v3/kwaivgi/kling-video-o3-std/image-to-video",
            "reference-to-video": "/ws/api/v3/kwaivgi/kling-video-o3-std/reference-to-video",
            "video-edit": "/ws/api/v3/kwaivgi/kling-video-o3-std/video-edit",
        },
        fetch_endpoint="/ws/api/v3/predictions/{task_id}/result",
        supports_audio=True,
    ),
    "kling-video-o3-pro": VideoModeConfig(
        metadata=CanvasModelMetadata(
            id="kling-video-o3-pro",
            label="Kling O3 Pro",
            kind="video",
            provider_family="wavespeed-video",
            supported_functions=("text-to-video", "image-to-video", "reference-to-video", "video-edit"),
            input_requirements={
                "text-to-video": {"required": (), "optional": ("prompt",)},
                "image-to-video": {"required": ("image",), "optional": ("prompt", "end_image")},
                "reference-to-video": {"required": ("image",), "optional": ("prompt",)},
                "video-edit": {"required": ("video",), "optional": ("prompt",)},
            },
            default_params={"resolution": "1080p", "aspect_ratio": "16:9", "video_duration": "5", "generate_audio": True},
            parameter_capabilities=DEFAULT_VIDEO_PARAMETER_CAPABILITIES,
        ),
        endpoint_type="wavespeed",
        endpoint_by_mode={
            "text-to-video": "/ws/api/v3/kwaivgi/kling-video-o3-pro/text-to-video",
            "image-to-video": "/ws/api/v3/kwaivgi/kling-video-o3-pro/image-to-video",
            "reference-to-video": "/ws/api/v3/kwaivgi/kling-video-o3-pro/reference-to-video",
            "video-edit": "/ws/api/v3/kwaivgi/kling-video-o3-pro/video-edit",
        },
        fetch_endpoint="/ws/api/v3/predictions/{task_id}/result",
        supports_audio=True,
    ),
    "doubao-seedance-2-0-fast-260128": VideoModeConfig(
        metadata=CanvasModelMetadata(
            id="doubao-seedance-2-0-fast-260128",
            label="豆包 Seedance 2.0 Fast",
            kind="video",
            provider_family="volcengine-video",
            supported_functions=("text-to-video", "image-to-video", "reference-to-video", "video-edit"),
            input_requirements={
                "text-to-video": {"required": (), "optional": ("prompt",)},
                "image-to-video": {"required": ("image",), "optional": ("prompt",)},
                "reference-to-video": {"required": ("image",), "optional": ("prompt",)},
                "video-edit": {"required": ("video",), "optional": ("prompt", "image")},
            },
            default_params={"resolution": "720p", "aspect_ratio": "16:9", "video_duration": "5", "generate_audio": True},
            parameter_capabilities=DEFAULT_VIDEO_PARAMETER_CAPABILITIES,
        ),
        endpoint_type="volcengine",
        endpoint="/volcengine/api/v3/contents/generations/tasks",
        fetch_endpoint="/volcengine/api/v3/contents/generations/tasks/{task_id}",
        supports_audio=True,
    ),
    "viduq3-turbo": VideoModeConfig(
        metadata=CanvasModelMetadata(
            id="viduq3-turbo",
            label="Vidu Q3 Turbo",
            kind="video",
            provider_family="vidu-v2",
            supported_functions=("text-to-video", "image-to-video", "reference-to-video", "start-end-to-video"),
            input_requirements={
                "text-to-video": {"required": (), "optional": ("prompt",)},
                "image-to-video": {"required": ("image",), "optional": ("prompt",)},
                "reference-to-video": {"required": ("image",), "optional": ("prompt",)},
                "start-end-to-video": {"required": ("image", "last_image"), "optional": ("prompt",)},
            },
            default_params={"resolution": "1080p", "aspect_ratio": "16:9", "video_duration": "5", "generate_audio": True},
            parameter_capabilities=DEFAULT_VIDEO_PARAMETER_CAPABILITIES,
        ),
        endpoint_type="vidu-v2",
        endpoint_by_mode={
            "text-to-video": "/vidu/ent/v2/text2video",
            "image-to-video": "/vidu/ent/v2/img2video",
            "reference-to-video": "/vidu/ent/v2/reference2video",
            "start-end-to-video": "/vidu/ent/v2/start-end2video",
        },
        fetch_endpoint="/vidu/ent/v2/tasks/{task_id}/creations",
        supports_audio=True,
        upstream_model="viduq3-turbo",
    ),
}


class CanvasProvider302Service:
    def __init__(self) -> None:
        self.base_url = settings.PROVIDER_302_BASE_URL.rstrip("/")
        self.session = requests.Session()
        self.session.mount(
            "https://",
            HTTPAdapter(
                pool_connections=10,
                pool_maxsize=50,
                max_retries=Retry(
                    total=2,
                    backoff_factor=0.4,
                    status_forcelist=[429, 500, 502, 503, 504],
                    allowed_methods=["GET", "POST"],
                ),
            ),
        )

    def _require_api_key(self) -> str:
        api_key = settings.PROVIDER_302_API_KEY.strip()
        if not api_key:
            raise InternalServerException(
                message="后端未配置 302 API Key，请联系管理员。",
                details={"code": "MISSING_API_KEY"},
            )
        return api_key

    def _ensure_allowed(self, method: str, path: str) -> None:
        patterns = ALLOWED_UPSTREAM_ROUTES.get(method.upper(), ())
        if not any(pattern.fullmatch(path) for pattern in patterns):
            raise InternalServerException(
                message="未授权的 302 上游路径。",
                details={"method": method.upper(), "path": path},
            )

    def _build_url(self, path: str, query: dict[str, Any] | None = None) -> str:
        query = {key: value for key, value in (query or {}).items() if value is not None}
        query_string = urlencode(query, doseq=True)
        return f"{self.base_url}{path}{f'?{query_string}' if query_string else ''}"

    def _request(
        self,
        method: str,
        path: str,
        *,
        json_body: dict[str, Any] | None = None,
        form_data: dict[str, Any] | None = None,
        files: dict[str, Any] | None = None,
        query: dict[str, Any] | None = None,
        timeout: int = 600,
        request_id: str | None = None,
    ) -> Any:
        self._require_api_key()
        self._ensure_allowed(method, path)
        headers = {
            "Accept": "application/json",
            "Authorization": f"Bearer {settings.PROVIDER_302_API_KEY}",
        }
        try:
            response = self.session.request(
                method=method.upper(),
                url=self._build_url(path, query),
                headers=headers,
                json=json_body,
                data=form_data,
                files=files,
                timeout=timeout,
            )
        except requests.RequestException as exc:
            logger.warning(
                "canvas_302_upstream_network_error",
                request_id=request_id,
                upstream_path=path,
                error=str(exc),
            )
            _raise_provider_error(
                str(exc),
                code="UPSTREAM_UNAVAILABLE",
                status=502,
                retryable=True,
                request_id=request_id,
                upstream_path=path,
            )

        try:
            payload = response.json()
        except ValueError:
            payload = {}

        if not response.ok:
            message = _payload_message(payload, f"302 request failed ({response.status_code})")
            logger.warning(
                "canvas_302_upstream_http_error",
                request_id=request_id,
                upstream_path=path,
                upstream_status=response.status_code,
                error=message,
            )
            _raise_provider_error(
                message,
                status=response.status_code,
                request_id=request_id,
                upstream_status=response.status_code,
                upstream_path=path,
            )

        if isinstance(payload, dict):
            err_code = payload.get("err_code")
            if (isinstance(err_code, int) and err_code != 0) or payload.get("success") is False:
                message = _payload_message(payload, "302 request failed")
                logger.warning(
                    "canvas_302_upstream_payload_error",
                    request_id=request_id,
                    upstream_path=path,
                    upstream_status=response.status_code,
                    error=message,
                )
                _raise_provider_error(
                    message,
                    status=response.status_code,
                    request_id=request_id,
                    upstream_status=response.status_code,
                    upstream_path=path,
                )

        return payload

    def _to_data_url(self, source: str) -> str:
        if source.startswith("data:"):
            return source
        raise BadRequestException(message="当前仅支持 data URL 或公网 URL 素材。")

    def _decode_data_url(self, source: str) -> tuple[str, bytes]:
        match = re.match(r"^data:([^;]+);base64,(.+)$", source, re.DOTALL)
        if not match:
            raise BadRequestException(message="无效的 data URL。")
        mime_type = match.group(1)
        try:
            data = base64.b64decode(match.group(2))
        except Exception as exc:  # noqa: BLE001
            raise BadRequestException(message="data URL 解析失败。", details=str(exc)) from exc
        return mime_type, data

    def _replace_oss_domain(self, url: str) -> str:
        return url.replace("musetopia-us.oss-us-east-1.aliyuncs.com", "musetopia-us.museselect.com")

    def _upload_data_url_to_oss(self, source: str, *, folder: str, request_id: str | None = None) -> str:
        mime_type, data = self._decode_data_url(source)
        extension = mimetypes.guess_extension(mime_type) or ".bin"
        try:
            uploaded_url = get_oss_uploader().upload_file(
                file_data=BytesIO(data),
                filename=f"canvas-upload{extension}",
                folder=folder,
                content_type=mime_type,
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "canvas_media_upload_failed",
                request_id=request_id,
                folder=folder,
                content_type=mime_type,
                error=str(exc),
            )
            _raise_provider_error(
                f"OSS upload failed: {exc}",
                code="MEDIA_UPLOAD_FAILED",
                status=502,
                retryable=True,
                request_id=request_id,
            )

        public_url = self._replace_oss_domain(uploaded_url)
        logger.info(
            "canvas_media_upload_succeeded",
            request_id=request_id,
            folder=folder,
            content_type=mime_type,
            public_url=_sanitize_url_for_log(public_url),
        )
        return public_url

    def ensure_public_urls(self, sources: list[str] | None, *, request_id: str | None = None) -> list[str]:
        if not sources:
            return []
        resolved: list[str] = []
        for source in sources:
            if re.match(r"^https?://", source, re.I):
                resolved.append(source)
                continue
            if source.startswith("data:image/") or source.startswith("data:video/"):
                resolved.append(self._upload_data_url_to_oss(source, folder="canvas", request_id=request_id))
                continue
            resolved.append(self._to_data_url(source))
        return resolved

    def ensure_remote_image_urls(self, sources: list[str] | None, *, request_id: str | None = None) -> list[str]:
        if not sources:
            return []
        resolved: list[str] = []
        for source in sources:
            if re.match(r"^https?://", source, re.I):
                resolved.append(source)
                continue
            if source.startswith("data:image/"):
                resolved.append(self._upload_data_url_to_oss(source, folder="canvas", request_id=request_id))
                continue
            raise BadRequestException(message="当前仅支持 data URL 或公网 URL 图片素材。")
        return resolved

    def _extract_image_urls_from_text(self, value: str) -> list[str]:
        urls: list[str] = []
        for match in re.findall(r"!\[[^\]]*]\((https?://[^)\s]+)\)", value):
            urls.append(match)
        for match in re.findall(r"https?://[^\s)]+", value):
            if any(token in match.lower() for token in (".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".svg")):
                urls.append(match)
        return urls

    def _extract_chat_text(self, payload: Any) -> str:
        content = (((payload or {}).get("choices") or [{}])[0].get("message") or {}).get("content")
        if isinstance(content, str):
            return content
        if isinstance(content, list):
            parts: list[str] = []
            for entry in content:
                if isinstance(entry, str):
                    parts.append(entry)
                elif isinstance(entry, dict) and entry.get("type") == "text":
                    parts.append(str(entry.get("text") or ""))
            return "\n".join(filter(None, parts))
        return ""

    def _extract_image_results(self, payload: Any) -> list[str]:
        results: list[str] = []
        if isinstance(payload, dict):
            data = payload.get("data")
            if isinstance(data, list):
                for entry in data:
                    if not isinstance(entry, dict):
                        continue
                    url = entry.get("url")
                    if isinstance(url, str):
                        results.append(url)
                    b64 = entry.get("b64_json") or entry.get("bs64_json") or entry.get("bs62_json")
                    if isinstance(b64, str):
                        results.append(f"data:image/png;base64,{b64}")

            nested_data = payload.get("data") if isinstance(payload.get("data"), dict) else {}
            outputs = payload.get("outputs") or nested_data.get("outputs")
            if isinstance(outputs, list):
                for entry in outputs:
                    if isinstance(entry, str):
                        results.append(entry)
                    elif isinstance(entry, dict):
                        url = entry.get("url")
                        if isinstance(url, str):
                            results.append(url)

            output = payload.get("output")
            if isinstance(output, dict):
                for key in ("images", "results"):
                    entries = output.get(key)
                    if isinstance(entries, list):
                        for entry in entries:
                            if isinstance(entry, str):
                                results.append(entry)
                            elif isinstance(entry, dict):
                                url = entry.get("url")
                                if isinstance(url, str):
                                    results.append(url)

            choices = payload.get("choices")
            if isinstance(choices, list):
                for choice in choices:
                    if not isinstance(choice, dict):
                        continue
                    message = choice.get("message")
                    if not isinstance(message, dict):
                        continue
                    content = message.get("content")
                    if isinstance(content, str):
                        results.extend(self._extract_image_urls_from_text(content))
                    elif isinstance(content, list):
                        for entry in content:
                            if isinstance(entry, str):
                                results.extend(self._extract_image_urls_from_text(entry))
                                continue
                            if not isinstance(entry, dict):
                                continue
                            image_url = entry.get("image_url")
                            if isinstance(image_url, dict) and isinstance(image_url.get("url"), str):
                                results.append(image_url["url"])
                            elif isinstance(image_url, str):
                                results.append(image_url)
                            url = entry.get("url")
                            if isinstance(url, str):
                                results.append(url)
                            text = entry.get("text")
                            if isinstance(text, str):
                                results.extend(self._extract_image_urls_from_text(text))

        return list(dict.fromkeys(results))

    def _extract_video_results(self, payload: Any) -> list[str]:
        results: list[str] = []
        candidates = [
            payload.get("video_url") if isinstance(payload, dict) else None,
            payload.get("upsample_video_url") if isinstance(payload, dict) else None,
            payload.get("output") if isinstance(payload, dict) else None,
            payload.get("url") if isinstance(payload, dict) else None,
            payload.get("result", {}).get("video_url") if isinstance(payload, dict) and isinstance(payload.get("result"), dict) else None,
        ]
        for candidate in candidates:
            if isinstance(candidate, str):
                results.append(candidate)

        if isinstance(payload, dict):
            outputs = payload.get("outputs") or payload.get("data", {}).get("outputs")
            if isinstance(outputs, list):
                results.extend([item for item in outputs if isinstance(item, str)])
            creations = payload.get("creations")
            if isinstance(creations, list):
                for creation in creations:
                    if isinstance(creation, dict) and isinstance(creation.get("url"), str):
                        results.append(creation["url"])

        return list(dict.fromkeys(results))

    def _normalize_status(self, value: str | None) -> str:
        normalized = (value or "").lower()
        if any(token in normalized for token in ("success", "completed", "done", "succeeded")):
            return "completed"
        if any(token in normalized for token in ("fail", "error", "cancel")):
            return "failed"
        if any(token in normalized for token in ("run", "process", "progress", "created", "pending", "queue")):
            return "running"
        return "queued"

    def _resolve_text_model(self, model: str | None) -> str:
        return TEXT_MODEL_ALIASES.get(model or DEFAULT_TEXT_MODEL, model or DEFAULT_TEXT_MODEL)

    def _resolve_vision_model(self, model: str | None) -> str:
        return VISION_MODEL_ALIASES.get(model or DEFAULT_VISION_MODEL, model or DEFAULT_VISION_MODEL)

    def _resolve_image_model(self, model: str | None) -> str:
        return IMAGE_MODEL_ALIASES.get(model or DEFAULT_IMAGE_MODEL, model or DEFAULT_IMAGE_MODEL)

    def _resolve_image_edit_model(self, model: str | None) -> str:
        return IMAGE_EDIT_MODEL_ALIASES.get(model or DEFAULT_IMAGE_EDIT_MODEL, model or DEFAULT_IMAGE_EDIT_MODEL)

    def _resolve_video_model(self, model: str | None) -> str:
        return VIDEO_MODEL_ALIASES.get(model or DEFAULT_VIDEO_MODEL, model or DEFAULT_VIDEO_MODEL)

    def _normalize_aspect_ratio(self, aspect_ratio: str | None, *, fallback: str = "1:1") -> str:
        return aspect_ratio or fallback

    def _map_video_resolution(self, resolution: str | None) -> str:
        value = (resolution or "").lower()
        if value in {"1080", "1080p"}:
            return "1080p"
        if value in {"540", "540p"}:
            return "540p"
        return "720p"

    def _map_image_size(self, aspect_ratio: str | None, resolution: str | None, *, provider: str) -> str:
        ratio = self._normalize_aspect_ratio(aspect_ratio)
        if provider == "openai":
            mapping = {
                "1:1": "1024x1024",
                "16:9": "1536x1024",
                "9:16": "1024x1536",
                "4:3": "1536x1152",
                "3:4": "1152x1536",
            }
            return mapping.get(ratio, "1024x1024")

        if provider == "wan":
            if (resolution or "").upper() == "4K":
                return "2048*2048" if ratio == "1:1" else "1280*720" if ratio == "16:9" else "720*1280" if ratio == "9:16" else "1024*1024"
            mapping = {
                "1:1": "1024*1024",
                "16:9": "1280*720",
                "9:16": "720*1280",
                "4:3": "1024*1024",
                "3:4": "1024*1024",
            }
            return mapping.get(ratio, "1024*1024")

        return "1024"

    def _is_video_source(self, source: str) -> bool:
        lower = source.lower()
        return any(token in lower for token in (".mp4", ".mov", ".webm", ".mkv", ".m4v")) or lower.startswith("data:video/")

    def _canonical_video_mode(self, video_function: str | None, images: list[str], videos: list[str], model_id: str) -> str:
        if video_function in UNSUPPORTED_FUNCTIONS:
            _raise_provider_error("当前模型不支持所选的视频功能，请切换模型或功能后重试。", code="MODEL_UNSUPPORTED", status=400, retryable=False)

        if video_function:
            canonical = VIDEO_UI_TO_CANONICAL.get(video_function, video_function)
            if canonical == "image-to-video" and model_id == "viduq3-turbo" and len(images) >= 2:
                return "start-end-to-video"
            return canonical

        if videos:
            return "video-edit"
        if model_id == "viduq3-turbo" and len(images) >= 2:
            return "start-end-to-video"
        if images:
            return "image-to-video"
        return "text-to-video"

    def _validate_video_request(
        self,
        *,
        config: VideoModeConfig,
        request_mode: str,
        images: list[str],
        videos: list[str],
        request_id: str,
    ) -> None:
        supported = set(config.metadata.supported_functions)
        if request_mode not in supported:
            _raise_provider_error(
                f"{config.metadata.label} 不支持当前功能：{request_mode}",
                code="MODEL_UNSUPPORTED",
                status=400,
                retryable=False,
                request_id=request_id,
            )
        if request_mode in {"image-to-video", "reference-to-video"} and not images:
            _raise_provider_error(
                "当前功能需要至少一张参考图片。",
                code="REQUEST_INVALID",
                status=400,
                retryable=False,
                request_id=request_id,
            )
        if request_mode == "start-end-to-video" and len(images) < 2:
            _raise_provider_error(
                "起止帧模式至少需要两张图片。",
                code="REQUEST_INVALID",
                status=400,
                retryable=False,
                request_id=request_id,
            )
        if request_mode == "video-edit" and not videos:
            _raise_provider_error(
                "视频编辑需要至少一个视频输入。",
                code="REQUEST_INVALID",
                status=400,
                retryable=False,
                request_id=request_id,
            )
        if videos and request_mode != "video-edit":
            _raise_provider_error(
                "当前功能不接受视频输入，请检查素材连接。",
                code="REQUEST_INVALID",
                status=400,
                retryable=False,
                request_id=request_id,
            )

    def _task_error_from_payload(
        self,
        payload: Any,
        fallback: str,
        *,
        request_id: str | None = None,
        code: str | None = None,
        status: int | None = None,
        retryable: bool = True,
    ) -> dict[str, Any]:
        return _provider_error(
            _payload_message(payload, fallback),
            code=code,
            status=status,
            retryable=retryable,
            request_id=request_id,
        )

    def _fetch_remote_file(self, source: str) -> tuple[str, bytes]:
        try:
            response = requests.get(source, timeout=60)
            response.raise_for_status()
        except requests.RequestException as exc:
            raise BadRequestException(message="远程素材下载失败。", details=str(exc)) from exc
        content_type = (response.headers.get("Content-Type") or "").split(";")[0].strip() or "application/octet-stream"
        return content_type, response.content

    def _source_to_file_tuple(self, source: str, *, filename_prefix: str) -> tuple[str, bytes, str]:
        if source.startswith("data:"):
            mime_type, data = self._decode_data_url(source)
        elif re.match(r"^https?://", source, re.I):
            mime_type, data = self._fetch_remote_file(source)
        else:
            raise BadRequestException(message="当前仅支持 data URL 或公网 URL 素材。")
        extension = mimetypes.guess_extension(mime_type) or ".bin"
        return (f"{filename_prefix}{extension}", data, mime_type)

    def _poll_wavespeed_media(
        self,
        task_id: str,
        fetch_endpoint: str,
        *,
        request_id: str,
        expected: Literal["image", "video"],
    ) -> list[str]:
        for _ in range(60):
            payload = self._request(
                "GET",
                fetch_endpoint.format(task_id=task_id),
                request_id=request_id,
            )
            status = self._normalize_status(payload.get("data", {}).get("status") or payload.get("status"))
            if status == "completed":
                results = self._extract_image_results(payload) if expected == "image" else self._extract_video_results(payload)
                if not results:
                    _raise_provider_error(
                        f"Wavespeed {expected} task completed without media",
                        code="UPSTREAM_BAD_RESPONSE",
                        status=502,
                        retryable=True,
                        request_id=request_id,
                        upstream_path=fetch_endpoint,
                    )
                return results
            if status == "failed":
                _raise_provider_error(
                    _payload_message(payload, f"Wavespeed {expected} task failed"),
                    status=503,
                    request_id=request_id,
                    upstream_path=fetch_endpoint,
                )
            time.sleep(3)
        _raise_provider_error(
            f"Wavespeed {expected} task timed out",
            code="TASK_TIMEOUT",
            status=504,
            retryable=True,
            request_id=request_id,
            upstream_path=fetch_endpoint,
        )

    def _model_definition(self, metadata: CanvasModelMetadata) -> dict[str, Any]:
        return {
            "id": metadata.id,
            "label": metadata.label,
            "kind": metadata.kind,
            "provider_family": metadata.provider_family,
            "supported_functions": list(metadata.supported_functions),
            "input_requirements": {
                key: {
                    "required": list(value.get("required", ())),
                    "optional": list(value.get("optional", ())),
                }
                for key, value in (metadata.input_requirements or {}).items()
            },
            "default_params": metadata.default_params or {},
            "parameter_capabilities": metadata.parameter_capabilities or {},
        }

    def get_model_catalog(self) -> dict[str, Any]:
        image_models = [self._model_definition(config.metadata) for config in IMAGE_MODEL_CONFIGS.values()]
        return {
            "text": [self._model_definition(metadata) for metadata in TEXT_MODEL_METADATA.values()],
            "vision": [self._model_definition(metadata) for metadata in VISION_MODEL_METADATA.values()],
            "image_generate": image_models,
            "image_edit": image_models,
            "video_generate": [self._model_definition(config.metadata) for config in VIDEO_MODEL_CONFIGS.values()],
        }

    def chat_text(self, prompt: str, model: str | None = None, system_prompt: str | None = None) -> dict[str, Any]:
        messages: list[dict[str, Any]] = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        payload = self._request(
            "POST",
            "/v1/chat/completions",
            json_body={
                "model": self._resolve_text_model(model),
                "stream": False,
                "messages": messages,
            },
        )
        return {"text": self._extract_chat_text(payload), "usage": payload.get("usage")}

    def analyze_image(self, image_src: str, prompt: str, model: str | None = None) -> dict[str, Any]:
        request_id = _build_request_id()
        [public_image] = self.ensure_public_urls([image_src], request_id=request_id)
        payload = self._request(
            "POST",
            "/v1/chat/completions",
            json_body={
                "model": self._resolve_vision_model(model),
                "stream": False,
                "messages": [{
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {"url": public_image}},
                    ],
                }],
            },
        )
        return {"text": self._extract_chat_text(payload), "usage": payload.get("usage")}

    def generate_image(
        self,
        prompt: str,
        image_sources: list[str] | None = None,
        model: str | None = None,
        quantity: int = 1,
        aspect_ratio: str | None = None,
        resolution: str | None = None,
    ) -> dict[str, Any]:
        if image_sources:
            return self.edit_image(prompt, image_sources, model, quantity, aspect_ratio, resolution)

        request_id = _build_request_id()
        resolved_model = self._resolve_image_model(model)
        config = IMAGE_MODEL_CONFIGS.get(resolved_model)
        if not config:
            _raise_provider_error(
                f"{resolved_model} 暂不支持图片生成。",
                code="MODEL_UNSUPPORTED",
                status=400,
                retryable=False,
                request_id=request_id,
            )

        if config.endpoint_type == "openai-image":
            payload = self._request(
                "POST",
                config.create_endpoint,
                json_body={
                    "model": config.upstream_create_model or resolved_model,
                    "prompt": prompt,
                    "n": max(1, quantity),
                    "size": self._map_image_size(aspect_ratio, resolution, provider="openai"),
                    "response_format": "url",
                },
                request_id=request_id,
            )
            results = self._extract_image_results(payload)
        elif config.endpoint_type == "chat-image":
            results: list[str] = []
            for _ in range(max(1, quantity)):
                payload = self._request(
                    "POST",
                    config.create_endpoint,
                    json_body={
                        "model": config.upstream_create_model or resolved_model,
                        "stream": False,
                        "messages": [
                            {
                                "role": "user",
                                "content": [{"type": "text", "text": prompt}],
                            }
                        ],
                    },
                    request_id=request_id,
                )
                results.extend(self._extract_image_results(payload))
                if len(results) >= max(1, quantity):
                    break
            results = results[:max(1, quantity)]
        elif config.endpoint_type == "wavespeed-image":
            payload = self._request(
                "POST",
                config.create_endpoint,
                json_body={
                    "prompt": prompt,
                    "aspect_ratio": self._normalize_aspect_ratio(aspect_ratio),
                    "seed": -1,
                },
                request_id=request_id,
            )
            task_id = payload.get("data", {}).get("id") or payload.get("id")
            if not isinstance(task_id, str):
                _raise_provider_error(
                    "Seedream image task did not return a task id",
                    code="UPSTREAM_BAD_RESPONSE",
                    status=502,
                    retryable=True,
                    request_id=request_id,
                    upstream_path=config.create_endpoint,
                )
            results = self._poll_wavespeed_media(task_id, config.fetch_endpoint or "/ws/api/v3/predictions/{task_id}/result", request_id=request_id, expected="image")
        else:
            payload = self._request(
                "POST",
                config.create_endpoint,
                json_body={
                    "model": config.upstream_create_model or resolved_model,
                    "input": {
                        "messages": [
                            {
                                "role": "user",
                                "content": [{"text": prompt}],
                            }
                        ]
                    },
                    "parameters": {
                        "size": self._map_image_size(aspect_ratio, resolution, provider="wan"),
                        "n": max(1, quantity),
                    },
                },
                request_id=request_id,
            )
            results = self._extract_image_results(payload)

        if not results:
            _raise_provider_error("302 returned no image result", code="UPSTREAM_BAD_RESPONSE", status=502, retryable=True, request_id=request_id)
        return {"status": "completed", "results": results, "usage": payload.get("usage") if isinstance(payload, dict) else None}

    def edit_image(
        self,
        prompt: str,
        image_sources: list[str],
        model: str | None = None,
        quantity: int = 1,
        aspect_ratio: str | None = None,
        resolution: str | None = None,
    ) -> dict[str, Any]:
        request_id = _build_request_id()
        resolved_model = self._resolve_image_edit_model(model)
        config = IMAGE_MODEL_CONFIGS.get(resolved_model)
        if not config or not config.edit_endpoint:
            _raise_provider_error(
                f"{resolved_model} 暂不支持图片编辑。",
                code="MODEL_UNSUPPORTED",
                status=400,
                retryable=False,
                request_id=request_id,
            )

        public_sources = self.ensure_public_urls(image_sources, request_id=request_id)

        if config.endpoint_type == "openai-image":
            first_source = image_sources[0]
            file_tuple = self._source_to_file_tuple(first_source, filename_prefix="canvas-image")
            payload = self._request(
                "POST",
                config.edit_endpoint,
                form_data={
                    "model": config.upstream_edit_model or resolved_model,
                    "prompt": prompt,
                    "n": str(max(1, quantity)),
                    "size": self._map_image_size(aspect_ratio, resolution, provider="openai"),
                    "response_format": "url",
                },
                files={"image": file_tuple},
                request_id=request_id,
            )
            results = self._extract_image_results(payload)
        elif config.endpoint_type == "chat-image":
            remote_sources = self.ensure_remote_image_urls(image_sources, request_id=request_id)
            results: list[str] = []
            content = [{"type": "text", "text": prompt}]
            content.extend({"type": "image_url", "image_url": {"url": source}} for source in remote_sources)
            for _ in range(max(1, quantity)):
                payload = self._request(
                    "POST",
                    config.edit_endpoint,
                    json_body={
                        "model": config.upstream_edit_model or resolved_model,
                        "stream": False,
                        "messages": [
                            {
                                "role": "user",
                                "content": content,
                            }
                        ],
                    },
                    request_id=request_id,
                )
                results.extend(self._extract_image_results(payload))
                if len(results) >= max(1, quantity):
                    break
            results = results[:max(1, quantity)]
        elif config.endpoint_type == "wavespeed-image":
            body: dict[str, Any] = {
                "prompt": prompt,
                "seed": -1,
            }
            if len(public_sources) == 1:
                body["image"] = public_sources[0]
            else:
                body["images"] = public_sources
            payload = self._request(
                "POST",
                config.edit_endpoint,
                json_body=body,
                request_id=request_id,
            )
            task_id = payload.get("data", {}).get("id") or payload.get("id")
            if not isinstance(task_id, str):
                _raise_provider_error(
                    "Seedream image edit task did not return a task id",
                    code="UPSTREAM_BAD_RESPONSE",
                    status=502,
                    retryable=True,
                    request_id=request_id,
                    upstream_path=config.edit_endpoint,
                )
            results = self._poll_wavespeed_media(task_id, config.fetch_endpoint or "/ws/api/v3/predictions/{task_id}/result", request_id=request_id, expected="image")
        else:
            content: list[dict[str, Any]] = []
            for source in public_sources:
                content.append({"image": source})
            if prompt:
                content.append({"text": prompt})
            payload = self._request(
                "POST",
                config.edit_endpoint,
                json_body={
                    "model": config.upstream_edit_model or resolved_model,
                    "input": {
                        "messages": [
                            {
                                "role": "user",
                                "content": content,
                            }
                        ]
                    },
                    "parameters": {
                        "size": self._map_image_size(aspect_ratio, resolution, provider="wan"),
                        "n": max(1, quantity),
                    },
                },
                request_id=request_id,
            )
            results = self._extract_image_results(payload)

        if not results:
            _raise_provider_error("302 returned no image result", code="UPSTREAM_BAD_RESPONSE", status=502, retryable=True, request_id=request_id)
        return {"status": "completed", "results": results, "usage": payload.get("usage") if isinstance(payload, dict) else None}

    def submit_video_task(
        self,
        prompt: str,
        image_sources: list[str] | None,
        model: str | None,
        video_function: str | None,
        aspect_ratio: str | None,
        resolution: str | None,
        video_duration: str | None,
        generate_audio: bool | None,
        seed: int | None,
    ) -> dict[str, Any]:
        request_id = _build_request_id()
        resolved_model = self._resolve_video_model(model)
        config = VIDEO_MODEL_CONFIGS.get(resolved_model)
        if not config:
            _raise_provider_error(
                f"{resolved_model} 暂不支持视频生成。",
                code="MODEL_UNSUPPORTED",
                status=400,
                retryable=False,
                request_id=request_id,
            )

        public_sources = self.ensure_public_urls(image_sources, request_id=request_id)
        images = [src for src in public_sources if not self._is_video_source(src)]
        videos = [src for src in public_sources if self._is_video_source(src)]
        request_mode = self._canonical_video_mode(video_function, images, videos, resolved_model)
        self._validate_video_request(
            config=config,
            request_mode=request_mode,
            images=images,
            videos=videos,
            request_id=request_id,
        )

        logger.info(
            "canvas_video_submit_start",
            request_id=request_id,
            model=resolved_model,
            video_function=video_function or request_mode,
            request_mode=request_mode,
            aspect_ratio=aspect_ratio,
            resolution=resolution,
            video_duration=video_duration,
            generate_audio=generate_audio,
            image_count=len(images),
            video_count=len(videos),
            endpoint_type=config.endpoint_type,
        )

        if config.endpoint_type == "wavespeed":
            endpoint = (config.endpoint_by_mode or {}).get(request_mode)
            if not endpoint:
                _raise_provider_error("当前模型未配置可用的视频端点。", code="INTERNAL_SERVER_ERROR", status=500, retryable=False, request_id=request_id)

            request_body: dict[str, Any] = {
                "prompt": prompt,
                "aspect_ratio": self._normalize_aspect_ratio(aspect_ratio, fallback="16:9"),
                "duration": int(video_duration or str(config.metadata.default_params.get("video_duration", "5"))),
                "resolution": resolution or str(config.metadata.default_params.get("resolution", "1080p")),
                "seed": -1 if seed is None else seed,
            }
            if config.supports_audio:
                request_body["generate_audio"] = True if generate_audio is None else generate_audio
            if resolved_model.startswith("kling-video-o3"):
                request_body["sound"] = True if generate_audio is None else generate_audio
            if request_mode == "image-to-video":
                request_body["image"] = images[0]
                if len(images) > 1:
                    request_body["end_image"] = images[1]
            elif request_mode == "reference-to-video":
                request_body["images"] = images
            elif request_mode == "video-edit":
                request_body["video"] = videos[0]

            logger.info(
                "canvas_video_submit_request_body",
                request_id=request_id,
                upstream_path=endpoint,
                aspect_ratio=request_body.get("aspect_ratio"),
                resolution=request_body.get("resolution"),
                duration=request_body.get("duration"),
                generate_audio=request_body.get("generate_audio"),
                sound=request_body.get("sound"),
                image_count=len(request_body.get("images", [])) if isinstance(request_body.get("images"), list) else (1 if request_body.get("image") else 0),
                has_video=bool(request_body.get("video")),
            )

            payload = self._request("POST", endpoint, json_body=request_body, request_id=request_id)
            task_id = payload.get("data", {}).get("id") or payload.get("id")
            result_url = payload.get("data", {}).get("urls", {}).get("get") or payload.get("urls", {}).get("get")
            if not isinstance(task_id, str):
                _raise_provider_error("Wavespeed endpoint did not return a task id", code="UPSTREAM_BAD_RESPONSE", status=502, retryable=True, request_id=request_id, upstream_path=endpoint)
            return {
                "provider": "302.ai",
                "task_id": f"wavespeed|{task_id}|{result_url or ''}|{request_id}",
                "status": "queued",
                "model": resolved_model,
            }

        if config.endpoint_type == "volcengine":
            content: list[dict[str, Any]] = []
            if prompt:
                content.append({"type": "text", "text": prompt})
            if request_mode == "video-edit":
                content.extend({"type": "video_url", "video_url": {"url": src}} for src in videos)
            elif request_mode in {"image-to-video", "reference-to-video"}:
                content.extend({"type": "image_url", "image_url": {"url": src}} for src in images)

            payload = self._request(
                "POST",
                config.endpoint or "/volcengine/api/v3/contents/generations/tasks",
                json_body={
                    "model": resolved_model,
                    "content": content,
                    "resolution": self._map_video_resolution(resolution),
                    "ratio": self._normalize_aspect_ratio(aspect_ratio, fallback="16:9"),
                    "duration": int(video_duration or str(config.metadata.default_params.get("video_duration", "5"))),
                    "watermark": False,
                    "generate_audio": True if generate_audio is None else generate_audio,
                    "seed": seed,
                },
                request_id=request_id,
            )
            task_id = payload.get("id") or payload.get("task_id")
            if not isinstance(task_id, str):
                _raise_provider_error("Volcengine video task did not return an id", code="UPSTREAM_BAD_RESPONSE", status=502, retryable=True, request_id=request_id, upstream_path=config.endpoint)
            return {
                "provider": "302.ai",
                "task_id": f"volcengine|{task_id}|{request_id}",
                "status": "queued",
                "model": resolved_model,
            }

        if config.endpoint_type == "vidu-v2":
            endpoint = (config.endpoint_by_mode or {}).get(request_mode)
            if not endpoint:
                _raise_provider_error("当前模型未配置可用的视频端点。", code="INTERNAL_SERVER_ERROR", status=500, retryable=False, request_id=request_id)

            request_body: dict[str, Any] = {
                "model": config.upstream_model or "viduq3-turbo",
                "prompt": prompt,
                "duration": str(int(video_duration or str(config.metadata.default_params.get("video_duration", "5")))),
                "seed": str(seed if seed is not None else 0),
                "resolution": resolution or str(config.metadata.default_params.get("resolution", "1080p")),
                "aspect_ratio": self._normalize_aspect_ratio(aspect_ratio, fallback="16:9"),
                "movement_amplitude": "auto",
                "audio_type": "all" if (True if generate_audio is None else generate_audio) else "mute",
            }
            if request_mode == "text-to-video":
                pass
            elif request_mode == "image-to-video":
                request_body["images"] = [images[0]]
            elif request_mode == "reference-to-video":
                request_body["images"] = images
            elif request_mode == "start-end-to-video":
                request_body["images"] = images[:2]

            payload = self._request("POST", endpoint, json_body=request_body, request_id=request_id)
            task_id = payload.get("task_id") or payload.get("id")
            if not isinstance(task_id, str):
                _raise_provider_error("Vidu task did not return a task id", code="UPSTREAM_BAD_RESPONSE", status=502, retryable=True, request_id=request_id, upstream_path=endpoint)
            return {
                "provider": "302.ai",
                "task_id": f"vidu-v2|{task_id}|{request_id}",
                "status": "queued",
                "model": resolved_model,
            }

        endpoint = (config.endpoint_by_mode or {}).get(request_mode)
        if not endpoint:
            _raise_provider_error("当前模型未配置可用的视频端点。", code="INTERNAL_SERVER_ERROR", status=500, retryable=False, request_id=request_id)
        body: dict[str, Any] = {"text_prompt": prompt}
        if request_mode == "image-to-video":
            body["input_image"] = images[0]
        payload = self._request("POST", endpoint, json_body=body, request_id=request_id)
        task_id = payload.get("task_id") or payload.get("id")
        if not isinstance(task_id, str):
            _raise_provider_error("Veo3 Pro task did not return a task id", code="UPSTREAM_BAD_RESPONSE", status=502, retryable=True, request_id=request_id, upstream_path=endpoint)
        endpoint_key = "frames" if request_mode == "image-to-video" else "text"
        return {
            "provider": "302.ai",
            "task_id": f"veo3-pro|{endpoint_key}|{task_id}|{request_id}",
            "status": "queued",
            "model": resolved_model,
        }

    def poll_task(self, provider: str, task_id: str) -> dict[str, Any]:
        if provider != "302.ai":
            raise BadRequestException(message="Unsupported provider.", details={"provider": provider})

        raw_parts = task_id.split("|")
        parts, request_id = _extract_request_id(raw_parts)
        task_type = parts[0]
        logger.info("canvas_video_poll_start", request_id=request_id, task_id=task_id, task_type=task_type)

        if task_type == "wavespeed":
            real_id = parts[1]
            result_url = parts[2] if len(parts) > 2 and parts[2] else f"{self.base_url}/ws/api/v3/predictions/{real_id}/result"
            path = re.sub(rf"^{re.escape(self.base_url)}", "", result_url)
            payload = self._request("GET", path, request_id=request_id)
            status = self._normalize_status(payload.get("data", {}).get("status") or payload.get("status"))
            results = self._extract_video_results(payload) if status == "completed" else []
            if status == "completed" and not results:
                _raise_provider_error("Wavespeed video task completed without media", code="UPSTREAM_BAD_RESPONSE", status=502, retryable=True, request_id=request_id, upstream_path=path)
            return {
                "task_id": task_id,
                "status": status,
                "results": results,
                "error": self._task_error_from_payload(payload, "Wavespeed video task failed", request_id=request_id, status=503 if status == "failed" else None) if status == "failed" else None,
            }

        if task_type == "volcengine":
            real_id = parts[1]
            payload = self._request("GET", f"/volcengine/api/v3/contents/generations/tasks/{real_id}", request_id=request_id)
            status = self._normalize_status(payload.get("status") or payload.get("data", {}).get("status"))
            results = self._extract_video_results(payload) if status == "completed" else []
            if status == "completed" and not results:
                _raise_provider_error("Seedance video task completed without media", code="UPSTREAM_BAD_RESPONSE", status=502, retryable=True, request_id=request_id)
            return {
                "task_id": task_id,
                "status": status,
                "results": results,
                "error": self._task_error_from_payload(payload, "Seedance video task failed", request_id=request_id, status=503 if status == "failed" else None) if status == "failed" else None,
            }

        if task_type == "vidu-v2":
            real_id = parts[1]
            payload = self._request("GET", f"/vidu/ent/v2/tasks/{real_id}/creations", request_id=request_id)
            status = self._normalize_status(payload.get("state") or payload.get("status"))
            results = self._extract_video_results(payload) if status == "completed" else []
            if status == "completed" and not results:
                _raise_provider_error("Vidu task completed without media", code="UPSTREAM_BAD_RESPONSE", status=502, retryable=True, request_id=request_id)
            return {
                "task_id": task_id,
                "status": status,
                "results": results,
                "error": self._task_error_from_payload(payload, "Vidu task failed", request_id=request_id, status=503 if status == "failed" else None) if status == "failed" else None,
            }

        if task_type == "veo3-pro":
            endpoint_key = parts[1]
            real_id = parts[2]
            path = "/302/submit/veo3-pro-frames" if endpoint_key == "frames" else "/302/submit/veo3-pro"
            payload = self._request("GET", path, query={"request_id": real_id}, request_id=request_id)
            status = self._normalize_status(payload.get("status"))
            results = self._extract_video_results(payload) if status == "completed" else []
            if status == "completed" and not results:
                _raise_provider_error("Veo3 Pro task completed without media", code="UPSTREAM_BAD_RESPONSE", status=502, retryable=True, request_id=request_id)
            return {
                "task_id": task_id,
                "status": status,
                "results": results,
                "error": self._task_error_from_payload(payload, "Veo3 Pro task failed", request_id=request_id, status=503 if status == "failed" else None) if status == "failed" else None,
            }

        raise BadRequestException(message="Unsupported task type.", details={"task_id": task_id})

    def enhance_image_with_topaz(self, image_src: str, output_width: int, output_height: int) -> dict[str, Any]:
        filename, data, mime_type = self._source_to_file_tuple(image_src, filename_prefix="topaz-image")
        payload = self._request(
            "POST",
            "/topazlabs/image/v1/enhance-gen/async",
            form_data={
                "model": "Redefine",
                "output_format": "png",
                "subject_detection": "All",
                "face_enhancement": "true",
                "face_enhancement_creativity": "0",
                "face_enhancement_strength": "0.8",
                "output_width": str(output_width),
                "output_height": str(output_height),
                "crop_to_fill": "false",
            },
            files={"image": (filename, data, mime_type)},
        )
        process_id = payload.get("process_id")
        if not isinstance(process_id, str):
            _raise_provider_error("Topaz image task did not return process id", code="UPSTREAM_BAD_RESPONSE", status=502, retryable=True)
        for _ in range(60):
            status_payload = self._request("GET", f"/topazlabs/image/v1/status/{process_id}")
            status = str(status_payload.get("status") or "").lower()
            if "success" in status or "complete" in status:
                download_payload = self._request("GET", f"/topazlabs/image/v1/download/{process_id}")
                download_url = download_payload.get("download_url") or download_payload.get("url")
                if not isinstance(download_url, str):
                    _raise_provider_error("Topaz image task completed without download url", code="UPSTREAM_BAD_RESPONSE", status=502, retryable=True)
                return {"task_id": process_id, "status": "completed", "results": [download_url]}
            if "fail" in status or "error" in status:
                return {
                    "task_id": process_id,
                    "status": "failed",
                    "results": [],
                    "error": self._task_error_from_payload(status_payload, "Topaz image enhancement failed", status=502),
                }
            time.sleep(3)
        _raise_provider_error("Topaz image enhancement timed out", code="TASK_TIMEOUT", status=504, retryable=True)

    def enhance_video_with_topaz(self, video_src: str) -> dict[str, Any]:
        request_id = _build_request_id()
        [public_video_url] = self.ensure_public_urls([video_src], request_id=request_id)
        payload = self._request(
            "POST",
            "/topazlabs/video",
            json_body={
                "file": public_video_url,
                "filters": [{"model": "prob-4"}],
                "output": {
                    "resolution": {"width": 3840, "height": 2160},
                    "frameRate": 24,
                    "audioCodec": "AAC",
                    "audioTransfer": "Copy",
                    "videoEncoder": "H264",
                    "dynamicCompressionLevel": "Mid",
                },
            },
        )
        request_id = payload.get("requestId")
        if not isinstance(request_id, str):
            _raise_provider_error("Topaz video task did not return request id", code="UPSTREAM_BAD_RESPONSE", status=502, retryable=True)
        for _ in range(60):
            status_payload = self._request("GET", f"/topazlabs/video/{request_id}/status")
            status = str(status_payload.get("status") or status_payload.get("message") or "").lower()
            download = status_payload.get("download", {}).get("url") or status_payload.get("data", {}).get("download", {}).get("url")
            if isinstance(download, str):
                return {"task_id": request_id, "status": "completed", "results": [download]}
            if "fail" in status or "error" in status:
                return {
                    "task_id": request_id,
                    "status": "failed",
                    "results": [],
                    "error": self._task_error_from_payload(status_payload, "Topaz video enhancement failed", status=502),
                }
            time.sleep(3)
        _raise_provider_error("Topaz video enhancement timed out", code="TASK_TIMEOUT", status=504, retryable=True)


def get_canvas_provider_302_service() -> CanvasProvider302Service:
    return CanvasProvider302Service()
