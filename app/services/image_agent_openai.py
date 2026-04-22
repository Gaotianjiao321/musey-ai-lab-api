import json
from typing import Any

from app.exceptions.http import BadRequestException
from app.schemas.image_agent import ImageAgentIntent
from app.services.canvas_provider_302 import get_canvas_provider_302_service

IMAGE_AGENT_MODEL = "gpt-5.4-nano-2026-03-17"
IMAGE_AGENT_IMAGE_MODEL = "gpt-image-2-plus"


def _extract_json_payload(raw_text: str) -> dict[str, Any]:
    fenced = raw_text
    if "```" in raw_text:
        fenced = raw_text.split("```json", 1)[-1].split("```", 1)[0] if "```json" in raw_text else raw_text.split("```", 1)[-1].split("```", 1)[0]
    start = fenced.find("{")
    end = fenced.rfind("}")
    candidate = fenced[start:end + 1] if start >= 0 and end > start else fenced
    return json.loads(candidate)


class ImageAgentOpenAIService:
    def __init__(self) -> None:
        self.provider = get_canvas_provider_302_service()

    def understand(self, messages: list[dict]) -> ImageAgentIntent:
        payload = self.provider._request(
            "POST",
            "/v1/chat/completions",
            json_body={
                "model": IMAGE_AGENT_MODEL,
                "stream": False,
                "response_format": {"type": "json_object"},
                "messages": messages,
            },
        )
        raw_text = self.provider._extract_chat_text(payload)
        try:
            parsed = _extract_json_payload(raw_text)
        except Exception as exc:  # noqa: BLE001
            raise BadRequestException(message="Image Agent 未返回有效 JSON。", details=str(exc)) from exc
        return ImageAgentIntent.model_validate(parsed)


def get_image_agent_openai_service() -> ImageAgentOpenAIService:
    return ImageAgentOpenAIService()
