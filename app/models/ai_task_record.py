"""
AI Task Record database model - simplified version for task tracking.
"""
from datetime import datetime
from typing import Optional
from sqlmodel import SQLModel, Field
from sqlalchemy import Column, BigInteger, Index


class AITaskRecord(SQLModel, table=True):
    """
    AI Task record model for tracking task execution.
    Only stores core fields - other details queried from AI service.
    """

    __tablename__ = "ai_task_record"

    # Primary key
    id: Optional[int] = Field(
        default=None,
        sa_column=Column(BigInteger, primary_key=True, autoincrement=True),
    )

    # Core fields only
    task_id: str = Field(max_length=255, unique=True, index=True, nullable=False, description="AI服务生成的任务ID")
    model_name: str = Field(max_length=255, nullable=False, description="模型名称")
    task_type: str = Field(max_length=255, nullable=False, description="任务类型")
    user_id: int = Field(sa_column=Column(BigInteger, nullable=False, index=True), description="用户ID")
    biz_type: Optional[str] = Field(default=None, max_length=100, description="业务类型（可选）")

    # Timestamp
    created_at: datetime = Field(
        default_factory=datetime.utcnow,
        nullable=False,
        description="创建时间"
    )

    # Indexes for common query patterns
    __table_args__ = (
        # Filter by user_id, order by created_at
        Index("ix_ai_task_record_user_created", "user_id", "created_at"),
        # Filter by model_name and task_type
        Index("ix_ai_task_record_model_type", "model_name", "task_type"),
        # Filter by biz_type
        Index("ix_ai_task_record_biz_type", "biz_type"),
    )

    class Config:
        json_schema_extra = {
            "example": {
                "task_id": "uuid-from-ai-service",
                "model_name": "dify",
                "task_type": "sdp_tryon3",
                "user_id": 1,
                "biz_type": "virtual_tryon",
                "created_at": "2026-04-09T10:30:00",
            }
        }
