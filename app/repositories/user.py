"""
User repository for database operations.
"""
from typing import Optional
from datetime import datetime
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.models.user import User
from app.schemas.user import UserRegister, UserUpdate
from app.utils.logging import get_logger

logger = get_logger(__name__)


class UserRepository:
    """Repository for user database operations

    NOTE: Write operations use flush() instead of commit().
    Transaction management is handled by get_session() in the API layer.
    """

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(
        self,
        user_data: UserRegister,
        hashed_password: str,
    ) -> User:
        """
        Create a new user.

        Args:
            user_data: User registration data
            hashed_password: Hashed password

        Returns:
            Created user instance
        """
        user = User(
            email=user_data.email,
            password=hashed_password,
            first_name=user_data.first_name,
            last_name=user_data.last_name,
        )
        self.session.add(user)
        await self.session.flush()
        await self.session.refresh(user)
        logger.info("User created", user_id=user.id, email=user.email)
        return user

    async def get_by_id(self, user_id: int) -> Optional[User]:
        """
        Get user by ID.

        Args:
            user_id: User ID

        Returns:
            User instance or None
        """
        result = await self.session.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()

    async def get_by_email(self, email: str) -> Optional[User]:
        """
        Get user by email.

        Args:
            email: Email address

        Returns:
            User instance or None
        """
        result = await self.session.execute(select(User).where(User.email == email))
        return result.scalar_one_or_none()

    async def update(
        self,
        user_id: int,
        user_data: UserUpdate,
    ) -> Optional[User]:
        """
        Update user information.

        Args:
            user_id: User ID
            user_data: User update data

        Returns:
            Updated user instance or None
        """
        user = await self.get_by_id(user_id)
        if not user:
            return None

        update_data = user_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(user, field, value)

        user.updated_at = datetime.utcnow()

        await self.session.flush()
        await self.session.refresh(user)
        logger.info("User updated", user_id=user.id)
        return user

    async def update_password(
        self,
        user_id: int,
        hashed_password: str,
    ) -> bool:
        """
        Update user password.

        Args:
            user_id: User ID
            hashed_password: New hashed password

        Returns:
            True if updated, False if not found
        """
        user = await self.get_by_id(user_id)
        if not user:
            return False

        user.password = hashed_password
        user.updated_at = datetime.utcnow()

        await self.session.flush()
        logger.info("User password updated", user_id=user_id)
        return True

    async def delete(self, user_id: int) -> bool:
        """
        Delete a user.

        Args:
            user_id: User ID

        Returns:
            True if deleted, False if not found
        """
        user = await self.get_by_id(user_id)
        if not user:
            return False

        await self.session.delete(user)
        await self.session.flush()
        logger.info("User deleted", user_id=user_id)
        return True