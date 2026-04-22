from typing import Any, Literal

from pydantic import BaseModel, Field


class CanvasModelInputRequirement(BaseModel):
    required: list[str] = Field(default_factory=list)
    optional: list[str] = Field(default_factory=list)


class CanvasModelDefinition(BaseModel):
    id: str
    label: str
    kind: Literal["text", "vision", "image", "video"]
    provider_family: str
    supported_functions: list[str] = Field(default_factory=list)
    input_requirements: dict[str, CanvasModelInputRequirement] = Field(default_factory=dict)
    default_params: dict[str, Any] = Field(default_factory=dict)
    parameter_capabilities: dict[str, Any] = Field(default_factory=dict)


class CanvasModelCatalogResponse(BaseModel):
    text: list[CanvasModelDefinition] = Field(default_factory=list)
    vision: list[CanvasModelDefinition] = Field(default_factory=list)
    image_generate: list[CanvasModelDefinition] = Field(default_factory=list)
    image_edit: list[CanvasModelDefinition] = Field(default_factory=list)
    video_generate: list[CanvasModelDefinition] = Field(default_factory=list)


class CanvasTaskError(BaseModel):
    code: str
    message: str
    retryable: bool = False
    status: int | None = None
    detail: str | None = None


class CanvasTaskResultResponse(BaseModel):
    task_id: str | None = None
    status: Literal["queued", "running", "completed", "failed"]
    progress: float | None = None
    results: list[str] = Field(default_factory=list)
    usage: dict[str, Any] | None = None
    error: CanvasTaskError | None = None


class CanvasAsyncTaskHandleResponse(BaseModel):
    provider: str = "302.ai"
    task_id: str
    status: Literal["queued", "running", "completed", "failed"] = "queued"
    model: str


class CanvasTextResponse(BaseModel):
    text: str
    usage: dict[str, Any] | None = None


class CanvasImageGenerateRequest(BaseModel):
    prompt: str
    image_sources: list[str] = Field(default_factory=list)
    model: str | None = None
    quantity: int = 1
    aspect_ratio: str | None = None
    resolution: str | None = None


class CanvasImageEditRequest(BaseModel):
    prompt: str
    image_sources: list[str]
    model: str | None = None
    quantity: int = 1
    aspect_ratio: str | None = None
    resolution: str | None = None


class CanvasAnalyzeRequest(BaseModel):
    image_src: str
    prompt: str
    model: str | None = None


class CanvasChatRequest(BaseModel):
    prompt: str
    model: str | None = None
    system_prompt: str | None = None


class CanvasVideoGenerateRequest(BaseModel):
    prompt: str
    image_sources: list[str] = Field(default_factory=list)
    model: str | None = None
    video_function: str | None = None
    aspect_ratio: str | None = None
    resolution: str | None = None
    video_duration: str | None = None
    generate_audio: bool | None = None
    seed: int | None = None


class CanvasTopazImageRequest(BaseModel):
    image_src: str
    output_width: int
    output_height: int


class CanvasTopazVideoRequest(BaseModel):
    video_src: str
