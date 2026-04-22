import asyncio
import time
from uuid import uuid4

from app.core.redis import get_redis
from app.exceptions.base import AppException
from app.exceptions.http import BadRequestException, NotFoundException
from app.schemas.image_agent import (
    ImageAgentChatRequest,
    ImageAgentError,
    ImageAgentGenerateRequest,
    ImageAgentGenerateResponse,
    ImageAgentIntent,
    ImageAgentMessage,
    ImageAgentThreadResponse,
)
from app.services.canvas_provider_302 import get_canvas_provider_302_service
from app.services.image_agent_openai import IMAGE_AGENT_IMAGE_MODEL, get_image_agent_openai_service
from app.services.image_agent_prompt_builder import (
    assistant_summary_from_intent,
    build_image_agent_messages,
    build_resolved_prompt,
)

THREAD_INDEX_PREFIX = "canvas:image-agent:index:"
THREAD_PREFIX = "canvas:image-agent:"

WEB_PAGE_KEYWORDS = (
    "落地页",
    "landing page",
    "landing",
    "网页",
    "官网",
    "首屏",
    "页面设计",
    "电商页面",
)
MOBILE_UI_KEYWORDS = (
    "mobile ui",
    "app ui",
    "移动端",
    "手机界面",
    "app",
    "小程序",
)
PAGE_CLASS_KEYWORDS = WEB_PAGE_KEYWORDS + MOBILE_UI_KEYWORDS + ("ui",)
EDIT_TASK_KEYWORDS = (
    "换背景",
    "换脸",
    "tryon",
    "试衣",
    "修图",
    "局部编辑",
    "inpaint",
    "retouch",
    "擦除",
    "抠图",
)
IDENTITY_REFERENCE_KEYWORDS = (
    "人物",
    "人像",
    "模特",
    "model",
    "person",
    "face",
    "脸",
    "头像",
    "identity",
    "角色",
)
EDITORIAL_KEYWORDS = ("editorial", "zara", "杂志", "时尚", "极简")
PRODUCT_PAGE_KEYWORDS = ("商品", "转化", "电商", "购买", "product", "cta")
NO_TEXT_KEYWORDS = ("不要文字", "不要标题", "不要任何文案", "无文字", "no text", "without text")
REAL_COPY_KEYWORDS = ("文案", "copy", "标题", "slogan", "cta")


def _now_ms() -> int:
    return int(time.time() * 1000)


def _contains_any(text: str, keywords: tuple[str, ...]) -> bool:
    lowered = (text or "").lower()
    return any(keyword.lower() in lowered for keyword in keywords)


class ImageAgentService:
    def __init__(self) -> None:
        self.provider = get_canvas_provider_302_service()
        self.openai = get_image_agent_openai_service()

    def _thread_key(self, project_id: str, agent_node_id: str) -> str:
        return f"{THREAD_PREFIX}{project_id}:{agent_node_id}"

    def _index_key(self, agent_node_id: str) -> str:
        return f"{THREAD_INDEX_PREFIX}{agent_node_id}"

    async def _get_redis(self):
        try:
            return get_redis()
        except RuntimeError as exc:
            raise AppException("Image Agent 依赖 Redis，会话服务当前不可用。", "REDIS_UNAVAILABLE", 503, str(exc)) from exc

    def _default_thread(self, project_id: str, agent_node_id: str) -> ImageAgentThreadResponse:
        return ImageAgentThreadResponse(
            agent_node_id=agent_node_id,
            project_id=project_id,
            status="idle",
            mode="generate",
            transport_mode="generate",
            messages=[],
            uploaded_images=[],
            latest_job_id=None,
            job_status=None,
            updated_at=None,
        )

    async def _save_thread(self, thread: ImageAgentThreadResponse) -> None:
        redis = await self._get_redis()
        await redis.set(self._thread_key(thread.project_id, thread.agent_node_id), thread.model_dump_json())
        await redis.set(self._index_key(thread.agent_node_id), thread.project_id)

    async def _load_thread_by_node(self, agent_node_id: str) -> ImageAgentThreadResponse:
        redis = await self._get_redis()
        project_id = await redis.get(self._index_key(agent_node_id))
        if not project_id:
            raise NotFoundException(message="未找到该 Image Agent 会话。")
        raw = await redis.get(self._thread_key(project_id, agent_node_id))
        if not raw:
            raise NotFoundException(message="未找到该 Image Agent 会话。")
        return ImageAgentThreadResponse.model_validate_json(raw)

    def _append_message(
        self,
        thread: ImageAgentThreadResponse,
        role: str,
        content: str,
        *,
        images: list[str] | None = None,
        status_kind: str | None = None,
    ) -> None:
        thread.messages.append(
            ImageAgentMessage(
                id=uuid4().hex,
                role=role,
                content=content,
                created_at=_now_ms(),
                images=images or [],
                status_kind=status_kind,  # type: ignore[arg-type]
            )
        )

    def _build_transcript(self, thread: ImageAgentThreadResponse) -> list[dict[str, str]]:
        transcript: list[dict[str, str]] = []
        for message in thread.messages[-20:]:
            if message.role == "user":
                transcript.append({"role": "user", "content": message.content})
            elif message.role == "assistant":
                transcript.append({"role": "assistant", "content": message.content})
        return transcript

    def _has_page_intent(self, user_message: str) -> bool:
        return _contains_any(user_message, PAGE_CLASS_KEYWORDS)

    def _has_mobile_ui_intent(self, user_message: str) -> bool:
        return _contains_any(user_message, MOBILE_UI_KEYWORDS)

    def _has_edit_intent(self, user_message: str) -> bool:
        return _contains_any(user_message, EDIT_TASK_KEYWORDS)

    def _has_identity_subject(self, user_message: str, intent: ImageAgentIntent) -> bool:
        searchable = " ".join(filter(None, [user_message, intent.subject, intent.scene, intent.edit_instruction]))
        return _contains_any(searchable, IDENTITY_REFERENCE_KEYWORDS)

    def _has_editorial_intent(self, user_message: str, intent: ImageAgentIntent) -> bool:
        searchable = " ".join(filter(None, [user_message, intent.style, intent.mood]))
        return _contains_any(searchable, EDITORIAL_KEYWORDS)

    def _has_product_page_intent(self, user_message: str, intent: ImageAgentIntent) -> bool:
        searchable = " ".join(filter(None, [user_message, intent.scene, intent.must_include and ",".join(intent.must_include) or ""]))
        return _contains_any(searchable, PRODUCT_PAGE_KEYWORDS)

    def _explicit_no_text(self, user_message: str) -> bool:
        return _contains_any(user_message, NO_TEXT_KEYWORDS)

    def derive_display_mode(self, intent: ImageAgentIntent) -> str:
        return "edit" if intent.semantic_mode == "edit_image" else "generate"

    def resolve_transport_mode(self, intent: ImageAgentIntent, uploaded_images: list[str]) -> str:
        if not uploaded_images:
            return "generate"
        if intent.reference_usage == "edit_source_image":
            return "edit"
        if intent.reference_usage in {"hero_visual_reference", "identity_reference", "style_reference"}:
            return "edit"
        return "generate"

    def normalize_intent(self, intent: ImageAgentIntent, uploaded_images: list[str], user_message: str) -> ImageAgentIntent:
        normalized = intent.model_copy(deep=True)
        user_message = user_message or ""
        page_like = self._has_page_intent(user_message)
        mobile_like = self._has_mobile_ui_intent(user_message)
        edit_like = self._has_edit_intent(user_message)
        editorial_like = self._has_editorial_intent(user_message, normalized)
        product_like = self._has_product_page_intent(user_message, normalized)
        identity_like = self._has_identity_subject(user_message, normalized)

        if page_like and not edit_like:
            normalized.deliverable_type = "mobile_ui" if mobile_like else "web_landing_page"
            normalized.semantic_mode = "generate_mockup"
        elif edit_like:
            normalized.semantic_mode = "edit_image"
            if normalized.deliverable_type not in {"poster", "social_post"}:
                normalized.deliverable_type = "image_visual"
        elif normalized.deliverable_type in {"web_landing_page", "mobile_ui"}:
            normalized.semantic_mode = "generate_mockup"
        elif normalized.semantic_mode not in {"generate_visual", "generate_mockup", "edit_image"}:
            normalized.semantic_mode = "generate_visual"

        if uploaded_images:
            if normalized.semantic_mode == "edit_image":
                normalized.reference_usage = "edit_source_image"
            elif normalized.deliverable_type == "web_landing_page":
                normalized.reference_usage = "identity_reference" if identity_like else "hero_visual_reference"
            elif normalized.deliverable_type == "mobile_ui":
                normalized.reference_usage = "identity_reference" if identity_like else "style_reference"
            else:
                if identity_like:
                    normalized.reference_usage = "identity_reference"
                elif normalized.reference_usage not in {
                    "hero_visual_reference",
                    "identity_reference",
                }:
                    normalized.reference_usage = "hero_visual_reference"
            normalized.reference_images = uploaded_images
        else:
            normalized.reference_usage = "style_reference"
            normalized.reference_images = []

        if normalized.deliverable_type == "web_landing_page":
            if normalized.layout_type == "single_visual":
                normalized.layout_type = "hero_section" if "首屏" in user_message or "hero" in user_message.lower() else "webpage_mockup"
            default_sections = ["hero", "headline area", "subheadline area", "CTA area"]
            for section in default_sections:
                if section not in normalized.page_sections:
                    normalized.page_sections.append(section)
            if editorial_like and "editorial image block" not in normalized.page_sections:
                normalized.page_sections.append("editorial image block")
            if product_like and "product highlight section" not in normalized.page_sections:
                normalized.page_sections.append("product highlight section")
            if editorial_like and "minimal navigation" not in normalized.page_sections:
                normalized.page_sections.append("minimal navigation")
            if self._explicit_no_text(user_message):
                normalized.text_policy = "no_text"
            elif normalized.text_in_image:
                normalized.text_policy = "real_copy"
            else:
                normalized.text_policy = "placeholder_text"
            if not normalized.aspect_ratio or normalized.aspect_ratio == "1:1":
                normalized.aspect_ratio = "16:9"
        elif normalized.deliverable_type == "mobile_ui":
            if normalized.layout_type == "single_visual":
                normalized.layout_type = "hero_section"
            if self._explicit_no_text(user_message):
                normalized.text_policy = "no_text"
            elif normalized.text_in_image:
                normalized.text_policy = "real_copy"
            else:
                normalized.text_policy = "placeholder_text"
            if not normalized.aspect_ratio or normalized.aspect_ratio == "1:1":
                normalized.aspect_ratio = "9:16"
        else:
            if self._explicit_no_text(user_message):
                normalized.text_policy = "no_text"
            elif normalized.text_in_image or _contains_any(user_message, REAL_COPY_KEYWORDS):
                normalized.text_policy = "real_copy"
            elif normalized.text_policy not in {"no_text", "placeholder_text", "real_copy"}:
                normalized.text_policy = "no_text"
            if normalized.semantic_mode != "edit_image" and normalized.layout_type not in {
                "single_visual",
                "editorial_grid",
            }:
                normalized.layout_type = "single_visual"
            if normalized.deliverable_type == "poster" and (not normalized.aspect_ratio or normalized.aspect_ratio == "1:1"):
                normalized.aspect_ratio = "3:4"
            elif normalized.deliverable_type == "social_post" and (not normalized.aspect_ratio or normalized.aspect_ratio == "1:1"):
                normalized.aspect_ratio = "4:5"

        if normalized.semantic_mode == "edit_image" and uploaded_images and not normalized.edit_instruction:
            normalized.edit_instruction = "请基于上传图片完成编辑。"

        normalized.transport_mode = self.resolve_transport_mode(normalized, uploaded_images)
        normalized.mode = self.derive_display_mode(normalized)  # compat display field
        return normalized

    def _reject_transparent_background(self, intent: ImageAgentIntent) -> None:
        if intent.background_transparent:
            raise BadRequestException(
                message="gpt-image-2-plus 当前不支持透明背景，请移除透明背景要求后重试。",
                details={"stage": "chat_understanding", "code": "TRANSPARENT_BACKGROUND_UNSUPPORTED"},
            )

    async def chat(self, payload: ImageAgentChatRequest) -> ImageAgentThreadResponse:
        redis = await self._get_redis()
        raw = await redis.get(self._thread_key(payload.project_id, payload.agent_node_id))
        thread = ImageAgentThreadResponse.model_validate_json(raw) if raw else self._default_thread(payload.project_id, payload.agent_node_id)
        thread.project_id = payload.project_id
        thread.agent_node_id = payload.agent_node_id
        thread.uploaded_images = payload.uploaded_images or thread.uploaded_images
        transcript = self._build_transcript(thread)
        thread.status = "thinking"
        thread.error = None
        self._append_message(thread, "user", payload.user_message, images=thread.uploaded_images)
        self._append_message(thread, "status", "正在理解需求...", status_kind="thinking")
        await self._save_thread(thread)

        try:
            intent = await asyncio.to_thread(
                self.openai.understand,
                build_image_agent_messages(transcript, payload.user_message, thread.uploaded_images),
            )
            intent = self.normalize_intent(intent, thread.uploaded_images, payload.user_message)
            self._reject_transparent_background(intent)
            resolved_prompt = build_resolved_prompt(intent, thread.uploaded_images)
            thread.intent_json = intent
            thread.resolved_prompt = resolved_prompt
            thread.mode = self.derive_display_mode(intent)  # compat display field
            thread.transport_mode = intent.transport_mode
            if intent.needs_followup:
                thread.status = "waiting_for_followup"
                self._append_message(thread, "assistant", intent.followup_question or "还需要补充一点信息。")
            else:
                thread.status = "ready_to_generate"
                self._append_message(thread, "assistant", assistant_summary_from_intent(intent, resolved_prompt))
            thread.updated_at = _now_ms()
            await self._save_thread(thread)
            return thread
        except AppException as exc:
            thread.status = "failed"
            thread.error = ImageAgentError(
                code=exc.error_code,
                message=exc.message,
                stage="chat_understanding",
            )
            self._append_message(thread, "error", exc.message)
            thread.updated_at = _now_ms()
            await self._save_thread(thread)
            return thread
        except Exception as exc:  # noqa: BLE001
            thread.status = "failed"
            thread.error = ImageAgentError(
                code="CHAT_FAILED",
                message=str(exc) or "Image Agent 对话理解失败。",
                stage="chat_understanding",
            )
            self._append_message(thread, "error", thread.error.message)
            thread.updated_at = _now_ms()
            await self._save_thread(thread)
            return thread

    async def enqueue_generate(self, payload: ImageAgentGenerateRequest) -> ImageAgentGenerateResponse:
        thread = await self._load_thread_by_node(payload.agent_node_id)
        if thread.project_id != payload.project_id:
            raise NotFoundException(message="Image Agent 会话与当前项目不匹配。")
        if thread.status != "ready_to_generate" or not thread.intent_json or not thread.resolved_prompt:
            raise BadRequestException(message="当前会话还未准备好生成图片。")

        job_id = uuid4().hex
        thread.latest_job_id = job_id
        thread.job_status = "queued"
        thread.status = "generating"
        thread.error = None
        thread.transport_mode = thread.intent_json.transport_mode
        self._append_message(thread, "status", "正在生成图片...", status_kind="generating")
        thread.updated_at = _now_ms()
        await self._save_thread(thread)
        return ImageAgentGenerateResponse(
            agent_node_id=thread.agent_node_id,
            job_id=job_id,
            mode=thread.mode,
            transport_mode=thread.transport_mode,
        )

    async def run_generate_job(self, project_id: str, agent_node_id: str, job_id: str) -> None:
        thread = await self._load_thread_by_node(agent_node_id)
        if thread.project_id != project_id or thread.latest_job_id != job_id:
            return

        thread.job_status = "running"
        thread.status = "generating"
        thread.updated_at = _now_ms()
        await self._save_thread(thread)

        transport_mode = (
            thread.transport_mode
            or (thread.intent_json.transport_mode if thread.intent_json else None)
            or ("edit" if thread.mode == "edit" else "generate")
        )

        try:
            if transport_mode == "edit":
                result = await asyncio.to_thread(
                    self.provider.edit_image,
                    thread.resolved_prompt or "",
                    thread.uploaded_images,
                    IMAGE_AGENT_IMAGE_MODEL,
                    1,
                    thread.intent_json.aspect_ratio if thread.intent_json else None,
                    None,
                )
            else:
                result = await asyncio.to_thread(
                    self.provider.generate_image,
                    thread.resolved_prompt or "",
                    [],
                    IMAGE_AGENT_IMAGE_MODEL,
                    1,
                    thread.intent_json.aspect_ratio if thread.intent_json else None,
                    None,
                )
            results = result.get("results") or []
            thread.result_image = results[0] if results else None
            thread.revised_prompt = (result.get("usage") or {}).get("revised_prompt") if isinstance(result.get("usage"), dict) else None
            thread.job_status = "completed"
            thread.status = "succeeded"
            thread.error = None
            if thread.result_image:
                self._append_message(thread, "result", "图片生成完成。", images=[thread.result_image])
            thread.updated_at = _now_ms()
            await self._save_thread(thread)
        except AppException as exc:
            thread.job_status = "failed"
            thread.status = "failed"
            thread.error = ImageAgentError(
                code=exc.error_code,
                message=exc.message,
                stage="image_edit" if thread.mode == "edit" else "image_generation",
            )
            self._append_message(thread, "error", exc.message)
            thread.updated_at = _now_ms()
            await self._save_thread(thread)
        except Exception as exc:  # noqa: BLE001
            thread.job_status = "failed"
            thread.status = "failed"
            thread.error = ImageAgentError(
                code="IMAGE_AGENT_GENERATE_FAILED",
                message=str(exc) or "图片生成失败。",
                stage="image_edit" if thread.mode == "edit" else "image_generation",
            )
            self._append_message(thread, "error", thread.error.message)
            thread.updated_at = _now_ms()
            await self._save_thread(thread)

    async def get_thread(self, agent_node_id: str) -> ImageAgentThreadResponse:
        return await self._load_thread_by_node(agent_node_id)


def get_image_agent_service() -> ImageAgentService:
    return ImageAgentService()
