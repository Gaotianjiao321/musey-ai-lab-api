"""
Redis connection management for caching and token blacklist.
"""
from typing import Optional
import redis.asyncio as redis
from app.config import get_settings
from app.utils.logging import get_logger

settings = get_settings()
logger = get_logger(__name__)

# Global Redis client
redis_client: Optional[redis.Redis] = None


async def init_redis() -> redis.Redis:
    """
    Initialize Redis connection.

    Returns:
        Redis client instance

    Raises:
        Exception: If connection fails
    """
    global redis_client
    redis_client = redis.from_url(
        settings.REDIS_URL,
        encoding="utf-8",
        decode_responses=True,  # Return strings instead of bytes
    )

    try:
        # Test connection
        await redis_client.ping()
        logger.info(
            "Redis connected successfully",
            host=settings.REDIS_HOST,
            port=settings.REDIS_PORT,
            db=settings.REDIS_DB,
        )
    except Exception as e:
        logger.error("Redis connection failed", error=str(e))
        raise

    return redis_client


async def close_redis() -> None:
    """
    Close Redis connection.
    Call this on application shutdown.
    """
    global redis_client
    if redis_client:
        await redis_client.close()
        redis_client = None
        logger.info("Redis connection closed")


def get_redis() -> redis.Redis:
    """
    Get Redis client instance.

    Returns:
        Redis client

    Raises:
        RuntimeError: If Redis is not initialized
    """
    if redis_client is None:
        raise RuntimeError("Redis not initialized. Call init_redis() first.")
    return redis_client
