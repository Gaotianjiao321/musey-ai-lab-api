"""
AI Task Record service for business logic.
"""
from typing import Optional, List, Tuple, Sequence
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.ai_task_record import AITaskRecord
from app.repositories.ai_task_record import AITaskRecordRepository
from app.utils.logging import get_logger

logger = get_logger(__name__)


class AITaskRecordService:
    """Service for AI task record business logic"""

    def __init__(self, session: AsyncSession):
        """Initialize service with database session"""
        self.repository = AITaskRecordRepository(session)

    async def create_task_record(
        self,
        task_id: str,
        model_name: str,
        task_type: str,
        user_id: int,
        biz_type: Optional[str] = None,
    ) -> AITaskRecord:
        """
        Create a new AI task record.

        Args:
            task_id: Task ID from AI service
            model_name: Model name
            task_type: Task type
            user_id: User ID
            biz_type: Business type (optional)

        Returns:
            Created AI task record
        """
        task_record = AITaskRecord(
            task_id=task_id,
            model_name=model_name,
            task_type=task_type,
            user_id=user_id,
            biz_type=biz_type,
        )

        return await self.repository.create(task_record)

    async def get_task_record(self, task_id: str) -> Optional[AITaskRecord]:
        """
        Get AI task record by task_id.

        Args:
            task_id: Task ID

        Returns:
            AI task record if found, None otherwise
        """
        return await self.repository.get_by_task_id(task_id)

    async def query_task_records(
        self,
        user_id: int,
        model_names: Optional[Sequence[str]] = None,
        task_types: Optional[Sequence[str]] = None,
        biz_type: Optional[str] = None,
        ne_biz_types: Optional[Sequence[str]] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> Tuple[List[AITaskRecord], int]:
        """
        Query AI task records by conditions with pagination.

        Args:
            user_id: User ID
            model_names: Model names (optional, supports multiple)
            task_types: Task types (optional, supports multiple)
            biz_type: Business type (optional)
            ne_biz_types: Business types to exclude (optional)
            page: Page number (1-based)
            page_size: Page size

        Returns:
            Tuple of (list of AI task records, total count)
        """
        skip = (page - 1) * page_size

        # Get records and total count
        records = await self.repository.query_by_conditions(
            user_id=user_id,
            model_names=model_names,
            task_types=task_types,
            biz_type=biz_type,
            ne_biz_types=ne_biz_types,
            skip=skip,
            limit=page_size,
        )

        total = await self.repository.count_by_conditions(
            user_id=user_id,
            model_names=model_names,
            task_types=task_types,
            biz_type=biz_type,
            ne_biz_types=ne_biz_types,
        )

        return records, total

    async def list_all_task_records(
        self,
        user_id: int,
        model_names: Optional[Sequence[str]] = None,
        task_types: Optional[Sequence[str]] = None,
        biz_type: Optional[str] = None,
        ne_biz_types: Optional[Sequence[str]] = None,
    ) -> Tuple[List[AITaskRecord], int]:
        """
        List all AI task records by conditions without pagination.

        Args:
            user_id: User ID
            model_names: Model names (optional, supports multiple)
            task_types: Task types (optional, supports multiple)
            biz_type: Business type (optional)
            ne_biz_types: Business types to exclude (optional)

        Returns:
            Tuple of (list of all AI task records, total count)
        """
        records = await self.repository.query_all_by_conditions(
            user_id=user_id,
            model_names=model_names,
            task_types=task_types,
            biz_type=biz_type,
            ne_biz_types=ne_biz_types,
        )

        total = len(records)
        return records, total

    async def query_public_task_records(
        self,
        model_names: Optional[Sequence[str]] = None,
        task_types: Optional[Sequence[str]] = None,
        biz_type: Optional[str] = None,
        ne_biz_types: Optional[Sequence[str]] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> Tuple[List[AITaskRecord], int]:
        """
        Query AI task records for public API (user_id=0).

        Args:
            model_names: Model names (optional, supports multiple)
            task_types: Task types (optional, supports multiple)
            biz_type: Business type (optional)
            ne_biz_types: Business types to exclude (optional)
            page: Page number (1-based)
            page_size: Page size

        Returns:
            Tuple of (list of AI task records, total count)
        """
        skip = (page - 1) * page_size

        records = await self.repository.query_public_by_conditions(
            model_names=model_names,
            task_types=task_types,
            biz_type=biz_type,
            ne_biz_types=ne_biz_types,
            skip=skip,
            limit=page_size,
        )

        total = await self.repository.count_public_by_conditions(
            model_names=model_names,
            task_types=task_types,
            biz_type=biz_type,
            ne_biz_types=ne_biz_types,
        )

        return records, total

    async def list_all_public_task_records(
        self,
        model_names: Optional[Sequence[str]] = None,
        task_types: Optional[Sequence[str]] = None,
        biz_type: Optional[str] = None,
        ne_biz_types: Optional[Sequence[str]] = None,
    ) -> Tuple[List[AITaskRecord], int]:
        """
        List all AI task records for public API (user_id=0).

        Args:
            model_names: Model names (optional, supports multiple)
            task_types: Task types (optional, supports multiple)
            biz_type: Business type (optional)
            ne_biz_types: Business types to exclude (optional)

        Returns:
            Tuple of (list of all AI task records, total count)
        """
        records = await self.repository.query_all_public_by_conditions(
            model_names=model_names,
            task_types=task_types,
            biz_type=biz_type,
            ne_biz_types=ne_biz_types,
        )

        total = len(records)
        return records, total

    async def delete_task_record(self, task_id: str) -> bool:
        """
        Delete AI task record.

        Args:
            task_id: Task ID

        Returns:
            True if deleted, False if not found
        """
        task_record = await self.repository.get_by_task_id(task_id)
        if not task_record:
            return False

        await self.repository.delete(task_record)
        return True
