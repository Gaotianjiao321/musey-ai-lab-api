"""
User service for user management business logic.
"""
from sqlmodel.ext.asyncio.session import AsyncSession

from app.models.user import User
from app.repositories.user import UserRepository
from app.schemas.user import UserRegister, UserUpdate
from app.utils.password import verify_password, get_password_hash
from app.exceptions.auth import InvalidCredentialsError
from app.exceptions.http import NotFoundException
from app.utils.logging import get_logger

logger = get_logger(__name__)


class UserService:
    """Service for user management business logic"""

    def __init__(self, session: AsyncSession):
        self.session = session
        self.user_repo = UserRepository(session)

    async def register(self, user_data: UserRegister) -> User:
        """
        Register a new user.

        Args:
            user_data: User registration data

        Returns:
            Created user instance

        Raises:
            UserAlreadyExistsError: If email already registered
        """
        # Check if email already exists
        existing = await self.user_repo.get_by_email(user_data.email)
        if existing:
            from app.exceptions.auth import UserAlreadyExistsError
            raise UserAlreadyExistsError("Email already registered")

        # Hash password
        hashed_password = get_password_hash(user_data.password)

        # Create user
        user = await self.user_repo.create(user_data, hashed_password)

        logger.info("User registered", user_id=user.id, email=user.email)
        return user

    async def authenticate(self, email: str, password: str) -> User:
        """
        Authenticate user with email and password.

        Args:
            email: Email address
            password: Password

        Returns:
            User instance if authenticated

        Raises:
            InvalidCredentialsError: If credentials are invalid
        """
        user = await self.user_repo.get_by_email(email)

        if not user:
            raise InvalidCredentialsError("Invalid email or password")

        if not verify_password(password, user.password):
            raise InvalidCredentialsError("Invalid email or password")

        logger.info("User authenticated", user_id=user.id, email=user.email)
        return user

    async def get_user(self, user_id: int) -> User:
        """
        Get user by ID.

        Args:
            user_id: User ID

        Returns:
            User instance

        Raises:
            NotFoundException: If user not found
        """
        user = await self.user_repo.get_by_id(user_id)
        if not user:
            raise NotFoundException("User not found")
        return user

    async def update_user(self, user_id: int, user_data: UserUpdate) -> User:
        """
        Update user information.

        Args:
            user_id: User ID
            user_data: User update data

        Returns:
            Updated user instance

        Raises:
            NotFoundException: If user not found
        """
        user = await self.user_repo.update(user_id, user_data)
        if not user:
            raise NotFoundException("User not found")

        logger.info("User updated", user_id=user.id)
        return user

    async def change_password(
        self,
        user_id: int,
        old_password: str,
        new_password: str,
    ) -> bool:
        """
        Change user password.

        Args:
            user_id: User ID
            old_password: Current password
            new_password: New password

        Returns:
            True if password changed

        Raises:
            InvalidCredentialsError: If old password is incorrect
            NotFoundException: If user not found
        """
        user = await self.user_repo.get_by_id(user_id)
        if not user:
            raise NotFoundException("User not found")

        if not verify_password(old_password, user.password):
            raise InvalidCredentialsError("Invalid old password")

        hashed_password = get_password_hash(new_password)
        await self.user_repo.update_password(user_id, hashed_password)

        logger.info("User password changed", user_id=user_id)
        return True