from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.exceptions.base import AppException
from app.services import canvas_provider_302 as provider302


@pytest.fixture(autouse=True)
def setup_provider_settings(monkeypatch):
    monkeypatch.setattr(provider302.settings, "PROVIDER_302_API_KEY", "test-key", raising=False)
    monkeypatch.setattr(provider302.settings, "PROVIDER_302_BASE_URL", "https://api.302.ai", raising=False)


def make_service():
    return provider302.CanvasProvider302Service()


def test_model_catalog_includes_requested_models():
    service = make_service()

    catalog = service.get_model_catalog()

    image_ids = [entry["id"] for entry in catalog["image_generate"]]
    video_ids = [entry["id"] for entry in catalog["video_generate"]]

    assert image_ids == [
        "gemini-3.1-flash-image-preview",
        "doubao-seedream-5-0-260128",
        "wan2.7-image-pro",
    ]
    assert video_ids == [
        "veo3.1",
        "veo3.1-pro",
        "kling-video-o3-std",
        "kling-video-o3-pro",
        "doubao-seedance-2-0-fast-260128",
        "viduq3-turbo",
    ]
    veo31 = next(entry for entry in catalog["video_generate"] if entry["id"] == "veo3.1")
    assert veo31["parameter_capabilities"]["function_overrides"]["reference-to-video"]["resolutions"] == []
    assert veo31["parameter_capabilities"]["function_overrides"]["reference-to-video"]["best_effort_fields"] == [
        "aspect_ratio",
        "resolution",
    ]


def test_generate_image_uses_gemini_chat_image_endpoint(monkeypatch):
    service = make_service()

    def fake_request(method, path, **kwargs):
        assert method == "POST"
        assert path == "/v1/chat/completions"
        assert kwargs["json_body"]["model"] == "gemini-3.1-flash-image-preview"
        assert kwargs["json_body"]["messages"] == [
            {
                "role": "user",
                "content": [{"type": "text", "text": "a portrait"}],
            }
        ]
        return {"choices": [{"message": {"content": "![image](https://cdn.example.com/generated.png)"}}]}

    monkeypatch.setattr(service, "_request", fake_request)

    result = service.generate_image(
        prompt="a portrait",
        model="gemini-3.1-flash-image-preview",
        quantity=1,
        aspect_ratio="1:1",
    )

    assert result["status"] == "completed"
    assert result["results"] == ["https://cdn.example.com/generated.png"]


def test_edit_image_uses_gemini_chat_image_endpoint_with_all_reference_images(monkeypatch):
    service = make_service()

    monkeypatch.setattr(
        service,
        "ensure_remote_image_urls",
        lambda sources, **kwargs: [
            "https://example.com/person.png",
            "https://example.com/garment.png",
        ],
    )

    def fake_request(method, path, **kwargs):
        assert method == "POST"
        assert path == "/v1/chat/completions"
        assert kwargs["json_body"]["messages"] == [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": "给人物换上这件衣服"},
                    {"type": "image_url", "image_url": {"url": "https://example.com/person.png"}},
                    {"type": "image_url", "image_url": {"url": "https://example.com/garment.png"}},
                ],
            }
        ]
        return {"choices": [{"message": {"content": "https://cdn.example.com/edited.png"}}]}

    monkeypatch.setattr(service, "_request", fake_request)

    result = service.edit_image(
        prompt="给人物换上这件衣服",
        image_sources=[
            "data:image/png;base64,ZmFrZQ==",
            "https://example.com/garment.png",
        ],
        model="gemini-3.1-flash-image-preview",
        quantity=1,
        aspect_ratio="1:1",
    )

    assert result["status"] == "completed"
    assert result["results"] == ["https://cdn.example.com/edited.png"]


def test_generate_image_uses_wan_endpoint(monkeypatch):
    service = make_service()

    def fake_request(method, path, **kwargs):
        assert method == "POST"
        assert path == "/aliyun/api/v1/services/aigc/multimodal-generation/generation"
        assert kwargs["json_body"]["model"] == "wan2.7-image-pro"
        return {"output": {"images": [{"url": "https://cdn.example.com/wan.png"}]}}

    monkeypatch.setattr(service, "_request", fake_request)

    result = service.generate_image(
        prompt="a product photo",
        model="wan2.7-image-pro",
        quantity=1,
        aspect_ratio="16:9",
        resolution="2K",
    )

    assert result["results"] == ["https://cdn.example.com/wan.png"]


def test_ensure_remote_image_urls_uses_project_oss_for_data_urls(monkeypatch):
    service = make_service()

    uploaded = {}

    class FakeUploader:
        def upload_file(self, *, file_data, filename, folder, content_type):
            uploaded["bytes"] = file_data.read()
            uploaded["filename"] = filename
            uploaded["folder"] = folder
            uploaded["content_type"] = content_type
            return "https://musetopia-us.oss-us-east-1.aliyuncs.com/canvas/uploaded.png"

    monkeypatch.setattr(provider302, "get_oss_uploader", lambda: FakeUploader())

    result = service.ensure_remote_image_urls(
        ["data:image/png;base64,ZmFrZQ=="],
        request_id="canvasreq_test",
    )

    assert result == ["https://musetopia-us.museselect.com/canvas/uploaded.png"]
    assert uploaded["filename"].startswith("canvas-upload")
    assert uploaded["folder"] == "canvas"
    assert uploaded["content_type"] == "image/png"
    assert uploaded["bytes"] == b"fake"


def test_submit_video_task_rejects_missing_video_input():
    service = make_service()

    with pytest.raises(AppException) as exc_info:
        service.submit_video_task(
            prompt="test",
            image_sources=["https://example.com/reference.png"],
            model="kling-video-o3-pro",
            video_function="video-edit",
            aspect_ratio="16:9",
            resolution="1080p",
            video_duration="5",
            generate_audio=True,
            seed=1,
        )

    assert exc_info.value.error_code == "REQUEST_INVALID"
    assert exc_info.value.status_code == 400


def test_submit_video_task_wavespeed_success(monkeypatch):
    service = make_service()

    def fake_request(method, path, **kwargs):
        assert method == "POST"
        assert path == "/ws/api/v3/google/veo3.1/image-to-video"
        assert kwargs["json_body"]["image"] == "https://example.com/input.png"
        return {
            "data": {
                "id": "pred-1",
                "urls": {"get": "https://api.302.ai/ws/api/v3/predictions/pred-1/result"},
            }
        }

    monkeypatch.setattr(service, "_request", fake_request)

    result = service.submit_video_task(
        prompt="test",
        image_sources=["https://example.com/input.png"],
        model="veo3.1",
        video_function="image-to-video",
        aspect_ratio="16:9",
        resolution="1080p",
        video_duration="5",
        generate_audio=True,
        seed=1,
    )

    assert result["provider"] == "302.ai"
    assert result["task_id"].startswith("wavespeed|pred-1|https://api.302.ai/ws/api/v3/predictions/pred-1/result|canvasreq_")


def test_submit_video_task_vidu_v2_success(monkeypatch):
    service = make_service()

    def fake_request(method, path, **kwargs):
        assert method == "POST"
        assert path == "/vidu/ent/v2/reference2video"
        assert kwargs["json_body"]["model"] == "viduq3-turbo"
        assert kwargs["json_body"]["images"] == [
            "https://example.com/a.png",
            "https://example.com/b.png",
        ]
        return {"task_id": "vidu-task-1", "state": "created"}

    monkeypatch.setattr(service, "_request", fake_request)

    result = service.submit_video_task(
        prompt="test",
        image_sources=["https://example.com/a.png", "https://example.com/b.png"],
        model="viduq3-turbo",
        video_function="omni-reference",
        aspect_ratio="16:9",
        resolution="1080p",
        video_duration="5",
        generate_audio=True,
        seed=1,
    )

    assert result["task_id"].startswith("vidu-v2|vidu-task-1|canvasreq_")


def test_submit_video_task_veo3_pro_success(monkeypatch):
    service = make_service()

    def fake_request(method, path, **kwargs):
        assert method == "POST"
        assert path == "/302/submit/veo3-pro-frames"
        assert kwargs["json_body"]["input_image"] == "https://example.com/frame.png"
        return {"task_id": "veo-pro-task-1"}

    monkeypatch.setattr(service, "_request", fake_request)

    result = service.submit_video_task(
        prompt="test",
        image_sources=["https://example.com/frame.png"],
        model="veo3.1-pro",
        video_function="image-to-video",
        aspect_ratio="16:9",
        resolution="1080p",
        video_duration="8",
        generate_audio=True,
        seed=1,
    )

    assert result["task_id"].startswith("veo3-pro|frames|veo-pro-task-1|canvasreq_")


def test_request_maps_upstream_503_to_model_unavailable(monkeypatch):
    service = make_service()

    class FakeResponse:
        status_code = 503
        ok = False

        @staticmethod
        def json():
            return {"error": {"message": "No available models currently"}}

    monkeypatch.setattr(service.session, "request", lambda **kwargs: FakeResponse())

    with pytest.raises(AppException) as exc_info:
        service._request("POST", "/vidu/ent/v2/text2video", request_id="canvasreq_test")

    assert exc_info.value.error_code == "MODEL_UNAVAILABLE"
    assert exc_info.value.status_code == 503


def test_poll_wavespeed_completed_without_media_raises_bad_response(monkeypatch):
    service = make_service()

    monkeypatch.setattr(
        service,
        "_request",
        lambda method, path, **kwargs: {"data": {"status": "succeeded", "outputs": []}},
    )

    with pytest.raises(AppException) as exc_info:
        service.poll_task(
            provider="302.ai",
            task_id="wavespeed|pred-1|https://api.302.ai/ws/api/v3/predictions/pred-1/result|canvasreq_test",
        )

    assert exc_info.value.error_code == "UPSTREAM_BAD_RESPONSE"
    assert exc_info.value.status_code == 502


def test_poll_vidu_failed_payload_returns_structured_error(monkeypatch):
    service = make_service()

    monkeypatch.setattr(
        service,
        "_request",
        lambda method, path, **kwargs: {
            "state": "failed",
            "err_code": "503",
            "message": "No available channels currently",
        },
    )

    result = service.poll_task(
        provider="302.ai",
        task_id="vidu-v2|task-1|canvasreq_test",
    )

    assert result["status"] == "failed"
    assert result["error"]["code"] == "MODEL_UNAVAILABLE"
    assert result["error"]["status"] == 503
