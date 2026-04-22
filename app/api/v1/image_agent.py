from fastapi import APIRouter, BackgroundTasks, status

from app.schemas.base import ResponseBase
from app.schemas.image_agent import (
    ImageAgentChatRequest,
    ImageAgentGenerateRequest,
    ImageAgentGenerateResponse,
    ImageAgentThreadResponse,
)
from app.services.image_agent_service import get_image_agent_service

router = APIRouter(prefix="/canvas/agent/image", tags=["Canvas Image Agent"])


@router.post(
    "/chat",
    response_model=ResponseBase[ImageAgentThreadResponse],
    status_code=status.HTTP_200_OK,
)
async def chat_with_image_agent(payload: ImageAgentChatRequest) -> ResponseBase[ImageAgentThreadResponse]:
    service = get_image_agent_service()
    result = await service.chat(payload)
    return ResponseBase(success=True, data=result)


@router.post(
    "/generate",
    response_model=ResponseBase[ImageAgentGenerateResponse],
    status_code=status.HTTP_200_OK,
)
async def generate_with_image_agent(
    payload: ImageAgentGenerateRequest,
    background_tasks: BackgroundTasks,
) -> ResponseBase[ImageAgentGenerateResponse]:
    service = get_image_agent_service()
    result = await service.enqueue_generate(payload)
    background_tasks.add_task(service.run_generate_job, payload.project_id, payload.agent_node_id, result.job_id)
    return ResponseBase(success=True, data=result)


@router.get(
    "/{agent_node_id}",
    response_model=ResponseBase[ImageAgentThreadResponse],
    status_code=status.HTTP_200_OK,
)
async def get_image_agent_thread(agent_node_id: str) -> ResponseBase[ImageAgentThreadResponse]:
    service = get_image_agent_service()
    result = await service.get_thread(agent_node_id)
    return ResponseBase(success=True, data=result)
