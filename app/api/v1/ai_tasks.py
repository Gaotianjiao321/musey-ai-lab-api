"""
AI Task API endpoints.
"""
import asyncio
import json
from typing import Sequence, Optional, Tuple, List, Any, Dict
from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.schemas.ai_task import (
    CreateAITaskRequest,
    CreateAITaskResponse,
    QueryAITaskListRequest,
    QueryAITaskListResponse,
    QueryAITaskListResponseData,
    AITaskListItem,
    ListAllAITasksRequest,
    ListAllAITasksResponse,
    ListAllAITasksResponseData,
    SyncCreateAITaskRequest,
    SyncCreateAITaskResponse,
    SyncCreateAITaskResponseData,
    AITaskState,
)
from app.schemas.base import ResponseBase
from app.utils.ai_service import get_ai_client
from app.api.deps import get_current_user, AuthenticatedUser
from app.core.database import get_session
from app.core.redis import get_redis
from app.models.ai_task_record import AITaskRecord
from app.services.ai_task_record import AITaskRecordService
from app.utils.logging import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/ai-tasks", tags=["AI Tasks"])

# Constants
PUBLIC_USER_ID = 0
PUBLIC_USER_NAME = "KOL_SELECT_AI"

# Redis cache constants
AI_TASK_CACHE_KEY_PREFIX = "ai_task_result"
AI_TASK_SUCCESS_STATE = 2

# Sync task polling constants
SYNC_POLL_INTERVAL_SECONDS = 2  # 轮询间隔
SYNC_POLL_TIMEOUT_SECONDS = 180  # 超时时间（3分钟）

# Domain replacement constants
DOMAIN_EXTERNAL = "musetopia-us.museselect.com"
DOMAIN_INTERNAL_US = "musetopia-us.tiangong.tech"
DOMAIN_INTERNAL_CN = "musetopia-cn.tiangong.tech"


# ============== Helper Functions ==============


def _get_task_cache_key(task_id: str) -> str:
    """Generate Redis cache key for AI task result."""
    return f"{AI_TASK_CACHE_KEY_PREFIX}:{task_id}"


def _replace_domain_in_value(value: Any, old_domain: str, new_domain: str) -> Any:
    """Recursively replace domain in strings within a value (dict, list, or str)."""
    if isinstance(value, str):
        return value.replace(old_domain, new_domain)
    elif isinstance(value, dict):
        return {k: _replace_domain_in_value(v, old_domain, new_domain) for k, v in value.items()}
    elif isinstance(value, list):
        return [_replace_domain_in_value(item, old_domain, new_domain) for item in value]
    return value


def _replace_domains_for_internal(params: Dict[str, Any]) -> Dict[str, Any]:
    """Replace external domain with internal domain for AI service calls."""
    return _replace_domain_in_value(params, DOMAIN_EXTERNAL, DOMAIN_INTERNAL_US)


def _replace_domains_for_external(data: Dict[str, Any] | None) -> Dict[str, Any] | None:
    """Replace internal domains with external domain for API responses."""
    if data is None:
        return None
    # Replace both internal domains with external domain
    result = _replace_domain_in_value(data, DOMAIN_INTERNAL_US, DOMAIN_EXTERNAL)
    result = _replace_domain_in_value(result, DOMAIN_INTERNAL_CN, DOMAIN_EXTERNAL)
    return result


def _merge_filter_params(
    single: Optional[str],
    multi: Optional[Sequence[str]],
) -> Optional[List[str]]:
    """Merge single and list filter parameters."""
    if multi:
        return list(multi)
    if single:
        return [single]
    return None


def _build_task_item(record: AITaskRecord, ai_data: dict | None = None) -> AITaskListItem:
    """Build AITaskListItem from database record and optional AI service data."""
    # Replace internal domains with external domain for API response
    output = ai_data.get("output") if ai_data else None
    input_params = ai_data.get("inputParams") if ai_data else None

    return AITaskListItem(
        task_id=record.task_id,
        model_name=record.model_name,
        task_type=record.task_type,
        biz_type=record.biz_type,
        state=ai_data.get("state") if ai_data else None,
        progress=ai_data.get("progress") if ai_data else None,
        input_params=_replace_domains_for_external(input_params),
        output=_replace_domains_for_external(output),
        message=ai_data.get("message") if ai_data else None,
    )


async def _poll_task_until_completed(
    task_id: str,
    model_name: str,
    task_type: str,
    poll_interval: float = SYNC_POLL_INTERVAL_SECONDS,
    timeout: float = SYNC_POLL_TIMEOUT_SECONDS,
) -> Tuple[dict, bool]:
    """
    Poll AI task until it completes or times out.

    Args:
        task_id: The task ID to poll
        model_name: Model name for the task
        task_type: Task type for the task
        poll_interval: Interval between polls in seconds
        timeout: Maximum time to wait in seconds

    Returns:
        Tuple of (ai_data dict, timed_out bool)
    """
    client = get_ai_client()
    start_time = asyncio.get_event_loop().time()

    while True:
        elapsed = asyncio.get_event_loop().time() - start_time
        if elapsed >= timeout:
            logger.warning(
                "Sync task polling timed out",
                task_id=task_id,
                elapsed_seconds=elapsed,
            )
            # Return last known state with timeout flag
            return {}, True

        try:
            ai_result = await asyncio.to_thread(
                client.query_task,
                task_id=task_id,
                model_name=model_name,
                task_type=task_type,
            )
            ai_data = ai_result.get("data", {})
            state = ai_data.get("state")

            logger.debug(
                "Sync task polled",
                task_id=task_id,
                state=state,
                progress=ai_data.get("progress"),
                elapsed_seconds=elapsed,
            )

            if AITaskState.is_completed(state):
                logger.info(
                    "Sync task completed",
                    task_id=task_id,
                    state=state,
                    elapsed_seconds=elapsed,
                )
                return ai_data, False

        except Exception as e:
            logger.warning(
                "Failed to poll AI service for sync task",
                task_id=task_id,
                error=str(e),
            )
            # Continue polling on error, but check timeout

        await asyncio.sleep(poll_interval)


async def _build_task_items_with_ai_details(
    records: List[AITaskRecord],
) -> List[AITaskListItem]:
    """Build task items with real-time AI service details using parallel requests.

    This function implements a caching strategy:
    1. First check Redis cache for each task
    2. If cached, use cached data (avoiding AI service calls)
    3. If not cached, query AI service
    4. If task state is success (state=2), cache the result in Redis
    """
    if not records:
        return []

    redis_client = get_redis()
    client = get_ai_client()

    async def fetch_one(record: AITaskRecord) -> AITaskListItem:
        """Fetch AI details for a single record with Redis caching."""
        cache_key = _get_task_cache_key(record.task_id)

        # Try to get cached result first
        try:
            cached_data = await redis_client.get(cache_key)
            if cached_data:
                ai_data = json.loads(cached_data)
                logger.debug(
                    "AI task result retrieved from cache",
                    task_id=record.task_id,
                )
                return _build_task_item(record, ai_data)
        except Exception as e:
            logger.warning(
                "Failed to get AI task from cache",
                task_id=record.task_id,
                error=str(e),
            )

        # Cache miss - query AI service
        try:
            ai_result = await asyncio.to_thread(
                client.query_task,
                task_id=record.task_id,
                model_name=record.model_name,
                task_type=record.task_type,
            )
            ai_data = ai_result.get("data", {})

            # Cache result if task is successful (state=2)
            if ai_data.get("state") == AI_TASK_SUCCESS_STATE:
                try:
                    await redis_client.set(
                        cache_key,
                        json.dumps(ai_data),
                    )
                    logger.info(
                        "AI task result cached in Redis",
                        task_id=record.task_id,
                        state=ai_data.get("state"),
                    )
                except Exception as e:
                    logger.warning(
                        "Failed to cache AI task result",
                        task_id=record.task_id,
                        error=str(e),
                    )

            return _build_task_item(record, ai_data)

        except Exception as e:
            logger.warning(
                "Failed to query AI service for task",
                task_id=record.task_id,
                error=str(e),
            )
            return _build_task_item(record)

    # Execute all requests in parallel
    items = await asyncio.gather(*[fetch_one(record) for record in records])
    return list(items)


async def _create_task(
    task_data: CreateAITaskRequest,
    user_id: int,
    user_name: str,
    db: AsyncSession,
    api_type: str = "API",
) -> Tuple[str, dict]:
    """
    Create AI task and database record.

    Returns:
        Tuple of (task_id, ai_result)

    Raises:
        HTTPException: If task creation fails
    """
    try:
        client = get_ai_client()
        # Replace external domain with internal domain for AI service
        internal_params = _replace_domains_for_internal(task_data.params)
        result = client.create_task(
            task_id="",
            model_name=task_data.model_name,
            task_type=task_data.task_type,
            params=internal_params,
            user_name=user_name,
        )

        task_id = result.get("data", {}).get("taskId")

        if not task_id:
            logger.error(
                "AI service did not return task_id",
                user_id=user_id,
                result=result,
            )
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="AI service did not return task_id",
            )

        task_record_service = AITaskRecordService(db)
        await task_record_service.create_task_record(
            task_id=task_id,
            model_name=task_data.model_name,
            task_type=task_data.task_type,
            user_id=user_id,
            biz_type=task_data.biz_type,
        )

        logger.info(
            f"AI task created via {api_type}",
            user_id=user_id,
            task_id=task_id,
            user_name=user_name,
            biz_type=task_data.biz_type,
            successful=result.get("successful"),
        )

        return task_id, result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Failed to create AI task via {api_type}",
            user_id=user_id,
            error=str(e),
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create AI task: {str(e)}",
        )


# ============== Authenticated API Endpoints ==============


@router.post(
    "/create",
    response_model=ResponseBase[CreateAITaskResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Create AI task",
    description="Create an AI task for processing. UserName is automatically added as KOL_SELECT_{username}",
)
async def create_ai_task(
    task_data: CreateAITaskRequest,
    auth: AuthenticatedUser = Depends(get_current_user),
) -> ResponseBase[CreateAITaskResponse]:
    """Create an AI task with authentication."""
    user_name = f"USER_{auth.user.id}"
    _, result = await _create_task(task_data, auth.user.id, user_name, auth.session)
    return ResponseBase(success=True, data=CreateAITaskResponse(**result))


@router.post(
    "/query",
    response_model=QueryAITaskListResponse,
    status_code=status.HTTP_200_OK,
    summary="Query AI task list",
    description="Query AI task list with pagination, supports filtering by model_name(s) and task_type(s)",
)
async def query_ai_task_list(
    query_data: QueryAITaskListRequest,
    auth: AuthenticatedUser = Depends(get_current_user),
) -> QueryAITaskListResponse:
    """Query AI task list with pagination."""
    model_names = _merge_filter_params(query_data.model_name, query_data.model_name_list)
    task_types = _merge_filter_params(query_data.task_type, query_data.task_type_list)

    task_record_service = AITaskRecordService(auth.session)
    records, total = await task_record_service.query_task_records(
        user_id=auth.user.id,
        model_names=model_names,
        task_types=task_types,
        biz_type=query_data.biz_type,
        ne_biz_types=query_data.ne_biz_type_list,
        page=query_data.page,
        page_size=query_data.page_size,
    )

    items = await _build_task_items_with_ai_details(records)

    logger.info(
        "AI task list queried via API",
        user_id=auth.user.id,
        model_names=model_names,
        task_types=task_types,
        biz_type=query_data.biz_type,
        total=total,
        page=query_data.page,
    )

    return QueryAITaskListResponse(
        success=True,
        data=QueryAITaskListResponseData(
            items=items,
            total=total,
            page=query_data.page,
            page_size=query_data.page_size,
        ),
    )


@router.post(
    "/list",
    response_model=ListAllAITasksResponse,
    status_code=status.HTTP_200_OK,
    summary="List all AI tasks",
    description="List all AI tasks without pagination, supports filtering by model_name(s) and task_type(s)",
)
async def list_all_ai_tasks(
    query_data: ListAllAITasksRequest,
    auth: AuthenticatedUser = Depends(get_current_user),
) -> ListAllAITasksResponse:
    """List all AI tasks without pagination."""
    model_names = _merge_filter_params(query_data.model_name, query_data.model_name_list)
    task_types = _merge_filter_params(query_data.task_type, query_data.task_type_list)

    task_record_service = AITaskRecordService(auth.session)
    records, total = await task_record_service.list_all_task_records(
        user_id=auth.user.id,
        model_names=model_names,
        task_types=task_types,
        biz_type=query_data.biz_type,
        ne_biz_types=query_data.ne_biz_type_list,
    )

    items = await _build_task_items_with_ai_details(records)

    logger.info(
        "All AI tasks listed via API",
        user_id=auth.user.id,
        model_names=model_names,
        task_types=task_types,
        biz_type=query_data.biz_type,
        total=total,
    )

    return ListAllAITasksResponse(
        success=True,
        data=ListAllAITasksResponseData(items=items, total=total),
    )


# ============== Public API Endpoints (No Authentication) ==============


@router.post(
    "/public/create",
    response_model=ResponseBase[CreateAITaskResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Create AI task (public, no auth)",
    description="Create an AI task without authentication. UserName is set to KOL_SELECT_AI.",
)
async def create_ai_task_public(
    task_data: CreateAITaskRequest,
    db: AsyncSession = Depends(get_session),
) -> ResponseBase[CreateAITaskResponse]:
    """Create an AI task without authentication."""
    _, result = await _create_task(
        task_data, PUBLIC_USER_ID, PUBLIC_USER_NAME, db, api_type="public API"
    )
    return ResponseBase(success=True, data=CreateAITaskResponse(**result))


@router.post(
    "/public/query",
    response_model=QueryAITaskListResponse,
    status_code=status.HTTP_200_OK,
    summary="Query AI task list (public, no auth)",
    description="Query AI task list with pagination without authentication",
)
async def query_ai_task_list_public(
    query_data: QueryAITaskListRequest,
    db: AsyncSession = Depends(get_session),
) -> QueryAITaskListResponse:
    """Query AI task list with pagination without authentication."""
    model_names = _merge_filter_params(query_data.model_name, query_data.model_name_list)
    task_types = _merge_filter_params(query_data.task_type, query_data.task_type_list)

    task_record_service = AITaskRecordService(db)
    records, total = await task_record_service.query_public_task_records(
        model_names=model_names,
        task_types=task_types,
        biz_type=query_data.biz_type,
        ne_biz_types=query_data.ne_biz_type_list,
        page=query_data.page,
        page_size=query_data.page_size,
    )

    items = await _build_task_items_with_ai_details(records)

    logger.info(
        "AI task list queried via public API",
        model_names=model_names,
        task_types=task_types,
        biz_type=query_data.biz_type,
        total=total,
        page=query_data.page,
    )

    return QueryAITaskListResponse(
        success=True,
        data=QueryAITaskListResponseData(
            items=items,
            total=total,
            page=query_data.page,
            page_size=query_data.page_size,
        ),
    )


@router.post(
    "/public/list",
    response_model=ListAllAITasksResponse,
    status_code=status.HTTP_200_OK,
    summary="List all AI tasks (public, no auth)",
    description="List all AI tasks without pagination and without authentication",
)
async def list_all_ai_tasks_public(
    query_data: ListAllAITasksRequest,
    db: AsyncSession = Depends(get_session),
) -> ListAllAITasksResponse:
    """List all AI tasks without pagination and without authentication."""
    model_names = _merge_filter_params(query_data.model_name, query_data.model_name_list)
    task_types = _merge_filter_params(query_data.task_type, query_data.task_type_list)

    task_record_service = AITaskRecordService(db)
    records, total = await task_record_service.list_all_public_task_records(
        model_names=model_names,
        task_types=task_types,
        biz_type=query_data.biz_type,
        ne_biz_types=query_data.ne_biz_type_list,
    )

    items = await _build_task_items_with_ai_details(records)

    logger.info(
        "All AI tasks listed via public API",
        model_names=model_names,
        task_types=task_types,
        biz_type=query_data.biz_type,
        total=total,
    )

    return ListAllAITasksResponse(
        success=True,
        data=ListAllAITasksResponseData(items=items, total=total),
    )


@router.post(
    "/public/create-sync",
    response_model=SyncCreateAITaskResponse,
    status_code=status.HTTP_200_OK,
    summary="Create AI task synchronously (public, no auth)",
    description="Create an AI task without authentication and wait for completion. "
    "The endpoint polls the task status until it completes or times out (180s).",
)
async def create_ai_task_sync_public(
    task_data: SyncCreateAITaskRequest,
    db: AsyncSession = Depends(get_session),
) -> SyncCreateAITaskResponse:
    """Create an AI task and wait for completion synchronously."""
    # 1. Create the task
    task_id, _ = await _create_task(
        task_data, PUBLIC_USER_ID, PUBLIC_USER_NAME, db, api_type="sync public API"
    )

    # 2. Poll until completion or timeout
    ai_data, timed_out = await _poll_task_until_completed(
        task_id=task_id,
        model_name=task_data.model_name,
        task_type=task_data.task_type,
    )

    # 3. Build response
    if timed_out:
        return SyncCreateAITaskResponse(
            success=False,
            message="Task polling timed out after 180 seconds",
            timed_out=True,
        )

    state = ai_data.get("state", AITaskState.PENDING)
    input_params = ai_data.get("inputParams")
    output = ai_data.get("output")
    message = ai_data.get("message", "")

    # Determine success based on state
    is_success = state == AITaskState.SUCCESS

    return SyncCreateAITaskResponse(
        success=is_success,
        message=message if message else AITaskState.get_description(state),
        data=SyncCreateAITaskResponseData(
            task_id=task_id,
            model_name=task_data.model_name,
            task_type=task_data.task_type,
            biz_type=task_data.biz_type,
            state=state,
            progress=ai_data.get("progress"),
            input_params=_replace_domains_for_external(input_params),
            output=_replace_domains_for_external(output),
            message=message,
        ),
        timed_out=False,
    )
