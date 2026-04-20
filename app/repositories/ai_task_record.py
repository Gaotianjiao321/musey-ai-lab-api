"""
AI Task Record repository for database operations.
"""
from typing import Optional, List, Sequence
from sqlmodel import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.ai_task_record import AITaskRecord
from app.utils.logging import get_logger

logger = get_logger(__name__)


class AITaskRecordRepository:
    """Repository for AI task record database operations

    NOTE: Write operations use flush() instead of commit().
    Transaction management is handled by get_session() in the API layer.
    This prevents double commits and ensures proper connection pool usage.
    """

    def __init__(self, session: AsyncSession):
        """Initialize repository with database session"""
        self.session = session

    async def create(self, task_record: AITaskRecord) -> AITaskRecord:
        """
        Create a new AI task record.

        Args:
            task_record: AI task record to create

        Returns:
            Created AI task record with ID
        """
        self.session.add(task_record)
        await self.session.flush()  # Sync to DB without committing transaction
        await self.session.refresh(task_record)

        logger.info(
            "AI task record created",
            task_id=task_record.task_id,
            user_id=task_record.user_id,
        )

        return task_record

    async def get_by_task_id(self, task_id: str) -> Optional[AITaskRecord]:
        """
        Get AI task record by task_id.

        Args:
            task_id: Task ID to search for

        Returns:
            AI task record if found, None otherwise
        """
        statement = select(AITaskRecord).where(AITaskRecord.task_id == task_id)
        result = await self.session.execute(statement)
        return result.scalar_one_or_none()

    async def get_by_id(self, id: int) -> Optional[AITaskRecord]:
        """
        Get AI task record by primary key ID.

        Args:
            id: Primary key ID

        Returns:
            AI task record if found, None otherwise
        """
        return await self.session.get(AITaskRecord, id)

    async def get_by_user_id(
        self,
        user_id: int,
        skip: int = 0,
        limit: int = 100,
    ) -> List[AITaskRecord]:
        """
        Get AI task records by user_id with pagination.

        Args:
            user_id: User ID
            skip: Number of records to skip
            limit: Maximum number of records to return

        Returns:
            List of AI task records
        """
        statement = (
            select(AITaskRecord)
            .where(AITaskRecord.user_id == user_id)
            .order_by(AITaskRecord.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        result = await self.session.execute(statement)
        return list(result.scalars().all())

    async def query_by_conditions(
        self,
        user_id: int,
        model_names: Optional[Sequence[str]] = None,
        task_types: Optional[Sequence[str]] = None,
        biz_type: Optional[str] = None,
        ne_biz_types: Optional[Sequence[str]] = None,
        skip: int = 0,
        limit: int = 100,
    ) -> List[AITaskRecord]:
        """
        Query AI task records by conditions with pagination.

        Args:
            user_id: User ID
            model_names: Model names (optional, supports multiple)
            task_types: Task types (optional, supports multiple)
            biz_type: Business type (optional)
            ne_biz_types: Business types to exclude (optional)
            skip: Number of records to skip
            limit: Maximum number of records to return

        Returns:
            List of AI task records
        """
        statement = select(AITaskRecord).where(AITaskRecord.user_id == user_id)

        if model_names:
            statement = statement.where(AITaskRecord.model_name.in_(model_names))

        if task_types:
            statement = statement.where(AITaskRecord.task_type.in_(task_types))

        if biz_type:
            statement = statement.where(AITaskRecord.biz_type == biz_type)

        if ne_biz_types:
            statement = statement.where(AITaskRecord.biz_type.not_in(ne_biz_types))

        statement = statement.order_by(AITaskRecord.created_at.desc()).offset(skip).limit(limit)

        result = await self.session.execute(statement)
        return list(result.scalars().all())

    async def query_all_by_conditions(
        self,
        user_id: int,
        model_names: Optional[Sequence[str]] = None,
        task_types: Optional[Sequence[str]] = None,
        biz_type: Optional[str] = None,
        ne_biz_types: Optional[Sequence[str]] = None,
    ) -> List[AITaskRecord]:
        """
        Query all AI task records by conditions without pagination.

        Args:
            user_id: User ID
            model_names: Model names (optional, supports multiple)
            task_types: Task types (optional, supports multiple)
            biz_type: Business type (optional)
            ne_biz_types: Business types to exclude (optional)

        Returns:
            List of all matching AI task records
        """
        statement = select(AITaskRecord).where(AITaskRecord.user_id == user_id)

        if model_names:
            statement = statement.where(AITaskRecord.model_name.in_(model_names))

        if task_types:
            statement = statement.where(AITaskRecord.task_type.in_(task_types))

        if biz_type:
            statement = statement.where(AITaskRecord.biz_type == biz_type)

        if ne_biz_types:
            statement = statement.where(AITaskRecord.biz_type.not_in(ne_biz_types))

        statement = statement.order_by(AITaskRecord.created_at.desc())

        result = await self.session.execute(statement)
        return list(result.scalars().all())

    async def count_by_conditions(
        self,
        user_id: int,
        model_names: Optional[Sequence[str]] = None,
        task_types: Optional[Sequence[str]] = None,
        biz_type: Optional[str] = None,
        ne_biz_types: Optional[Sequence[str]] = None,
    ) -> int:
        """
        Count AI task records by conditions.

        Args:
            user_id: User ID
            model_names: Model names (optional, supports multiple)
            task_types: Task types (optional, supports multiple)
            biz_type: Business type (optional)
            ne_biz_types: Business types to exclude (optional)

        Returns:
            Total count
        """
        from sqlalchemy import func

        statement = (
            select(func.count())
            .select_from(AITaskRecord)
            .where(AITaskRecord.user_id == user_id)
        )

        if model_names:
            statement = statement.where(AITaskRecord.model_name.in_(model_names))

        if task_types:
            statement = statement.where(AITaskRecord.task_type.in_(task_types))

        if biz_type:
            statement = statement.where(AITaskRecord.biz_type == biz_type)

        if ne_biz_types:
            statement = statement.where(AITaskRecord.biz_type.not_in(ne_biz_types))

        result = await self.session.execute(statement)
        return result.scalar_one()

    async def query_public_by_conditions(
        self,
        model_names: Optional[Sequence[str]] = None,
        task_types: Optional[Sequence[str]] = None,
        biz_type: Optional[str] = None,
        ne_biz_types: Optional[Sequence[str]] = None,
        skip: int = 0,
        limit: int = 100,
    ) -> List[AITaskRecord]:
        """
        Query AI task records by conditions for public API (user_id=0).

        Args:
            model_names: Model names (optional, supports multiple)
            task_types: Task types (optional, supports multiple)
            biz_type: Business type (optional)
            ne_biz_types: Business types to exclude (optional)
            skip: Number of records to skip
            limit: Maximum number of records to return

        Returns:
            List of AI task records
        """
        statement = select(AITaskRecord).where(AITaskRecord.user_id == 0)

        if model_names:
            statement = statement.where(AITaskRecord.model_name.in_(model_names))

        if task_types:
            statement = statement.where(AITaskRecord.task_type.in_(task_types))

        if biz_type:
            statement = statement.where(AITaskRecord.biz_type == biz_type)

        if ne_biz_types:
            statement = statement.where(AITaskRecord.biz_type.not_in(ne_biz_types))

        statement = statement.order_by(AITaskRecord.created_at.desc()).offset(skip).limit(limit)

        result = await self.session.execute(statement)
        return list(result.scalars().all())

    async def query_all_public_by_conditions(
        self,
        model_names: Optional[Sequence[str]] = None,
        task_types: Optional[Sequence[str]] = None,
        biz_type: Optional[str] = None,
        ne_biz_types: Optional[Sequence[str]] = None,
    ) -> List[AITaskRecord]:
        """
        Query all AI task records by conditions for public API (user_id=0).

        Args:
            model_names: Model names (optional, supports multiple)
            task_types: Task types (optional, supports multiple)
            biz_type: Business type (optional)
            ne_biz_types: Business types to exclude (optional)

        Returns:
            List of all matching AI task records
        """
        statement = select(AITaskRecord).where(AITaskRecord.user_id == 0)

        if model_names:
            statement = statement.where(AITaskRecord.model_name.in_(model_names))

        if task_types:
            statement = statement.where(AITaskRecord.task_type.in_(task_types))

        if biz_type:
            statement = statement.where(AITaskRecord.biz_type == biz_type)

        if ne_biz_types:
            statement = statement.where(AITaskRecord.biz_type.not_in(ne_biz_types))

        statement = statement.order_by(AITaskRecord.created_at.desc())

        result = await self.session.execute(statement)
        return list(result.scalars().all())

    async def count_public_by_conditions(
        self,
        model_names: Optional[Sequence[str]] = None,
        task_types: Optional[Sequence[str]] = None,
        biz_type: Optional[str] = None,
        ne_biz_types: Optional[Sequence[str]] = None,
    ) -> int:
        """
        Count AI task records by conditions for public API (user_id=0).

        Args:
            model_names: Model names (optional, supports multiple)
            task_types: Task types (optional, supports multiple)
            biz_type: Business type (optional)
            ne_biz_types: Business types to exclude (optional)

        Returns:
            Total count
        """
        from sqlalchemy import func

        statement = (
            select(func.count())
            .select_from(AITaskRecord)
            .where(AITaskRecord.user_id == 0)
        )

        if model_names:
            statement = statement.where(AITaskRecord.model_name.in_(model_names))

        if task_types:
            statement = statement.where(AITaskRecord.task_type.in_(task_types))

        if biz_type:
            statement = statement.where(AITaskRecord.biz_type == biz_type)

        if ne_biz_types:
            statement = statement.where(AITaskRecord.biz_type.not_in(ne_biz_types))

        result = await self.session.execute(statement)
        return result.scalar_one()

    async def update(self, task_record: AITaskRecord) -> AITaskRecord:
        """
        Update an existing AI task record.

        Args:
            task_record: AI task record to update

        Returns:
            Updated AI task record
        """
        await self.session.flush()  # Sync to DB without committing transaction
        await self.session.refresh(task_record)

        logger.info(
            "AI task record updated",
            task_id=task_record.task_id,
        )

        return task_record

    async def delete(self, task_record: AITaskRecord) -> None:
        """
        Delete an AI task record.

        Args:
            task_record: AI task record to delete
        """
        await self.session.delete(task_record)
        await self.session.flush()  # Sync to DB without committing transaction

        logger.info("AI task record deleted", task_id=task_record.task_id)
