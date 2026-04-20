"""
Models module initialization.
"""
from app.models.user import User
from app.models.ai_task_record import AITaskRecord

__all__ = [
    "User",
    "AITaskRecord",
]