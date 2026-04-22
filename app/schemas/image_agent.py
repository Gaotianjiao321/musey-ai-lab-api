from typing import Literal

from pydantic import BaseModel, Field, model_validator


class ImageAgentError(BaseModel):
    code: str
    message: str
    stage: Literal["chat_understanding", "image_generation", "image_edit"]


class ImageAgentIntent(BaseModel):
    mode: Literal["generate", "edit"] = "generate"
    deliverable_type: Literal[
        "image_visual",
        "poster",
        "web_landing_page",
        "mobile_ui",
        "social_post",
    ] = "image_visual"
    reference_usage: Literal[
        "edit_source_image",
        "hero_visual_reference",
        "identity_reference",
        "style_reference",
    ] = "style_reference"
    semantic_mode: Literal["generate_visual", "generate_mockup", "edit_image"] = "generate_visual"
    transport_mode: Literal["generate", "edit"] = "generate"
    layout_type: Literal["single_visual", "webpage_mockup", "hero_section", "editorial_grid"] = "single_visual"
    text_policy: Literal["no_text", "placeholder_text", "real_copy"] = "no_text"
    page_sections: list[str] = Field(default_factory=list)
    needs_followup: bool = False
    followup_question: str = ""
    subject: str = ""
    scene: str = ""
    style: str = ""
    composition: str = ""
    mood: str = ""
    must_include: list[str] = Field(default_factory=list)
    must_avoid: list[str] = Field(default_factory=list)
    text_in_image: str = ""
    aspect_ratio: str = "1:1"
    background_transparent: bool = False
    reference_images: list[str] = Field(default_factory=list)
    edit_instruction: str = ""

    @model_validator(mode="before")
    @classmethod
    def normalize_nullable_fields(cls, value):
        if not isinstance(value, dict):
            return value
        normalized = dict(value)
        def _normalize_text(raw):
            if raw is None:
                return ""
            if isinstance(raw, str):
                return raw
            if isinstance(raw, bool):
                return ""
            return str(raw)
        def _normalize_enum(raw):
            return _normalize_text(raw).strip().lower().replace(" ", "_").replace("-", "_")
        for key in (
            "followup_question",
            "subject",
            "scene",
            "style",
            "composition",
            "mood",
            "text_in_image",
            "aspect_ratio",
            "edit_instruction",
        ):
            normalized[key] = _normalize_text(normalized.get(key))
        for key in (
            "deliverable_type",
            "reference_usage",
            "semantic_mode",
            "transport_mode",
            "layout_type",
            "text_policy",
        ):
            normalized[key] = _normalize_enum(normalized.get(key))
        for key in ("must_include", "must_avoid", "reference_images"):
            if normalized.get(key) is None:
                normalized[key] = []
        if normalized.get("page_sections") is None:
            normalized["page_sections"] = []
        elif isinstance(normalized.get("page_sections"), list):
            normalized["page_sections"] = [
                _normalize_text(item).strip() for item in normalized["page_sections"] if _normalize_text(item).strip()
            ]
        if normalized.get("background_transparent") is None:
            normalized["background_transparent"] = False
        if normalized.get("needs_followup") is None:
            normalized["needs_followup"] = False
        if normalized.get("mode") is None:
            normalized["mode"] = "generate"
        if not normalized.get("deliverable_type"):
            normalized["deliverable_type"] = "image_visual"
        if not normalized.get("reference_usage"):
            normalized["reference_usage"] = "style_reference"
        if not normalized.get("semantic_mode"):
            normalized["semantic_mode"] = "generate_visual"
        if not normalized.get("transport_mode"):
            normalized["transport_mode"] = "generate"
        if not normalized.get("layout_type"):
            normalized["layout_type"] = "single_visual"
        if not normalized.get("text_policy"):
            normalized["text_policy"] = "no_text"
        return normalized


class ImageAgentMessage(BaseModel):
    id: str
    role: Literal["user", "assistant", "status", "error", "result"]
    content: str
    created_at: int
    images: list[str] = Field(default_factory=list)
    status_kind: Literal["thinking", "generating"] | None = None


class ImageAgentThreadResponse(BaseModel):
    agent_node_id: str
    project_id: str
    status: Literal["idle", "thinking", "waiting_for_followup", "ready_to_generate", "generating", "succeeded", "failed"]
    mode: Literal["generate", "edit"]
    transport_mode: Literal["generate", "edit"] = "generate"
    messages: list[ImageAgentMessage] = Field(default_factory=list)
    intent_json: ImageAgentIntent | None = None
    resolved_prompt: str | None = None
    uploaded_images: list[str] = Field(default_factory=list)
    result_image: str | None = None
    revised_prompt: str | None = None
    latest_job_id: str | None = None
    job_status: Literal["queued", "running", "completed", "failed"] | None = None
    error: ImageAgentError | None = None
    updated_at: int | None = None


class ImageAgentChatRequest(BaseModel):
    agent_node_id: str
    project_id: str
    user_message: str
    uploaded_images: list[str] = Field(default_factory=list)
    client_message_id: str | None = None


class ImageAgentGenerateRequest(BaseModel):
    agent_node_id: str
    project_id: str
    spawn_result_node: bool = False


class ImageAgentGenerateResponse(BaseModel):
    agent_node_id: str
    job_id: str
    status: Literal["generating"] = "generating"
    mode: Literal["generate", "edit"]
    transport_mode: Literal["generate", "edit"] = "generate"
