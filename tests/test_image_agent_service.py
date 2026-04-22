from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.schemas.image_agent import ImageAgentChatRequest, ImageAgentIntent
from app.services.image_agent_prompt_builder import build_image_agent_messages
from app.services.image_agent_service import ImageAgentService


class FakeRedis:
    def __init__(self):
        self.values = {}

    async def get(self, key):
        return self.values.get(key)

    async def set(self, key, value):
        self.values[key] = value


def make_service():
    return ImageAgentService()


def test_build_messages_with_uploaded_images_uses_neutral_reference_hint():
    messages = build_image_agent_messages(
        transcript=[],
        user_message="上传一张人物图，为这个人生成一个 Zara 风格的落地页",
        uploaded_images=["https://example.com/person.png"],
    )

    user_content = messages[-1]["content"]
    system_hint = next(part["text"] for part in user_content if part["type"] == "text" and "系统补充" in part["text"])
    assert "不要因为上传图片就默认把任务理解成 edit_image" in system_hint
    assert "必须按 edit 模式理解需求" not in system_hint


def test_normalize_intent_for_landing_page_with_uploaded_person_image():
    service = make_service()
    intent = ImageAgentIntent(
        deliverable_type="image_visual",
        reference_usage="style_reference",
        semantic_mode="generate_visual",
        transport_mode="generate",
        layout_type="single_visual",
        text_policy="no_text",
        mode="generate",
        subject="人物",
        style="Zara 风格，冷白极简",
    )

    normalized = service.normalize_intent(
        intent,
        ["https://example.com/person.png"],
        "上传一张人物图，为这个人生成一个 Zara 风格的落地页，冷白极简",
    )

    assert normalized.deliverable_type == "web_landing_page"
    assert normalized.reference_usage == "identity_reference"
    assert normalized.semantic_mode == "generate_mockup"
    assert normalized.transport_mode == "edit"
    assert normalized.mode == "generate"
    assert normalized.text_policy == "placeholder_text"
    assert normalized.layout_type in {"webpage_mockup", "hero_section"}
    assert {"hero", "headline area", "subheadline area", "CTA area"}.issubset(set(normalized.page_sections))


def test_normalize_intent_for_poster_with_uploaded_person_image():
    service = make_service()
    intent = ImageAgentIntent(
        deliverable_type="poster",
        reference_usage="style_reference",
        semantic_mode="generate_visual",
        transport_mode="generate",
        layout_type="single_visual",
        text_policy="no_text",
        mode="generate",
        subject="人物海报",
    )

    normalized = service.normalize_intent(
        intent,
        ["https://example.com/person.png"],
        "用这张人物图做一张极简时尚海报",
    )

    assert normalized.deliverable_type == "poster"
    assert normalized.reference_usage == "identity_reference"
    assert normalized.semantic_mode == "generate_visual"
    assert normalized.transport_mode == "edit"
    assert normalized.mode == "generate"


def test_normalize_intent_for_tryon_with_uploaded_image():
    service = make_service()
    intent = ImageAgentIntent(
        deliverable_type="image_visual",
        reference_usage="style_reference",
        semantic_mode="generate_visual",
        transport_mode="generate",
        layout_type="single_visual",
        text_policy="no_text",
        mode="generate",
    )

    normalized = service.normalize_intent(
        intent,
        ["https://example.com/person.png", "https://example.com/garment.png"],
        "请做 tryon，把这件衣服穿到这个人物身上",
    )

    assert normalized.reference_usage == "edit_source_image"
    assert normalized.semantic_mode == "edit_image"
    assert normalized.transport_mode == "edit"
    assert normalized.mode == "edit"


def test_normalize_intent_for_pure_text_to_image():
    service = make_service()
    intent = ImageAgentIntent(
        deliverable_type="image_visual",
        reference_usage="style_reference",
        semantic_mode="generate_visual",
        transport_mode="generate",
        layout_type="single_visual",
        text_policy="no_text",
        mode="generate",
    )

    normalized = service.normalize_intent(
        intent,
        [],
        "生成一张冷白色极简风的人像主视觉",
    )

    assert normalized.deliverable_type == "image_visual"
    assert normalized.semantic_mode == "generate_visual"
    assert normalized.transport_mode == "generate"
    assert normalized.mode == "generate"


def test_normalize_intent_for_mobile_ui_with_uploaded_reference_image():
    service = make_service()
    intent = ImageAgentIntent(
        deliverable_type="image_visual",
        reference_usage="style_reference",
        semantic_mode="generate_visual",
        transport_mode="generate",
        layout_type="single_visual",
        text_policy="no_text",
        mode="generate",
    )

    normalized = service.normalize_intent(
        intent,
        ["https://example.com/reference.png"],
        "参考这张图做一个冷白极简的 mobile UI 首页",
    )

    assert normalized.deliverable_type == "mobile_ui"
    assert normalized.semantic_mode == "generate_mockup"
    assert normalized.transport_mode == "edit"
    assert normalized.mode == "generate"
    assert normalized.text_policy == "placeholder_text"


@pytest.mark.asyncio
async def test_chat_flow_keeps_display_mode_generate_for_landing_page_reference(monkeypatch):
    service = make_service()
    fake_redis = FakeRedis()

    async def fake_get_redis():
        return fake_redis

    def fake_understand(_messages):
        return ImageAgentIntent(
            deliverable_type="image_visual",
            reference_usage="style_reference",
            semantic_mode="generate_visual",
            transport_mode="generate",
            layout_type="single_visual",
            text_policy="no_text",
            mode="generate",
            subject="人物",
            style="Zara 风格，冷白极简",
        )

    monkeypatch.setattr(service, "_get_redis", fake_get_redis)
    monkeypatch.setattr(service.openai, "understand", fake_understand)

    result = await service.chat(
        ImageAgentChatRequest(
            agent_node_id="agent-node-1",
            project_id="project-1",
            user_message="上传一张人物图，为这个人生成一个 Zara 风格的 landing page",
            uploaded_images=["https://example.com/person.png"],
        )
    )

    assert result.status == "ready_to_generate"
    assert result.mode == "generate"
    assert result.transport_mode == "edit"
    assert result.intent_json is not None
    assert result.intent_json.deliverable_type == "web_landing_page"
    assert result.intent_json.semantic_mode == "generate_mockup"


@pytest.mark.asyncio
async def test_chat_rejects_transparent_background_even_after_normalization(monkeypatch):
    service = make_service()
    fake_redis = FakeRedis()

    async def fake_get_redis():
        return fake_redis

    def fake_understand(_messages):
        return ImageAgentIntent(
            deliverable_type="web_landing_page",
            reference_usage="hero_visual_reference",
            semantic_mode="generate_mockup",
            transport_mode="generate",
            layout_type="webpage_mockup",
            text_policy="placeholder_text",
            mode="generate",
            background_transparent=True,
        )

    monkeypatch.setattr(service, "_get_redis", fake_get_redis)
    monkeypatch.setattr(service.openai, "understand", fake_understand)

    result = await service.chat(
        ImageAgentChatRequest(
            agent_node_id="agent-node-2",
            project_id="project-2",
            user_message="做一个透明背景的 landing page mockup",
            uploaded_images=[],
        )
    )

    assert result.status == "failed"
    assert result.error is not None
    assert result.error.stage == "chat_understanding"
    assert "不支持透明背景" in result.error.message
