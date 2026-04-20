"""
Health check API endpoints.
"""
from fastapi import APIRouter, status, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from app.schemas.common import HealthCheckResponse
from app.schemas.base import ResponseBase
from app.config import get_settings
from app.core.redis import get_redis
from app.core.database import get_session, get_pool_status
from app.utils.logging import get_logger

logger = get_logger(__name__)
router = APIRouter(tags=["Health"])
settings = get_settings()


@router.get(
    "/health",
    response_model=ResponseBase[HealthCheckResponse],
    status_code=status.HTTP_200_OK,
    summary="Health check",
    description="Check application and services health status",
)
async def health_check(
    session: AsyncSession = Depends(get_session),
) -> ResponseBase[HealthCheckResponse]:
    """Health check endpoint with database pool monitoring."""
    services = {}

    # Check Redis
    try:
        redis = get_redis()
        await redis.ping()
        services["redis"] = "healthy"
    except Exception as e:
        services["redis"] = "unhealthy"
        logger.warning("Redis health check failed", error=str(e))

    # Check database connectivity and pool status
    try:
        # Execute a simple query to verify connection
        await session.execute(text("SELECT 1"))
        services["database"] = "healthy"

        # Get pool status for monitoring
        pool_status = get_pool_status()
        logger.debug(
            "Database pool status",
            pool_size=pool_status["pool_size"],
            checked_out=pool_status["checked_out"],
            overflow=pool_status["overflow"],
        )

        # Warn if pool is near exhaustion
        total_capacity = pool_status["pool_size"] + pool_status["overflow"]
        if pool_status["checked_out"] >= total_capacity * 0.8:
            logger.warning(
                "Database pool near exhaustion",
                checked_out=pool_status["checked_out"],
                capacity=total_capacity,
            )

    except Exception as e:
        services["database"] = "unhealthy"
        logger.error("Database health check failed", error=str(e))

    return ResponseBase(
        success=True,
        data=HealthCheckResponse(
            status="healthy" if all(v == "healthy" for v in services.values()) else "degraded",
            version=settings.APP_VERSION,
            environment=settings.ENVIRONMENT,
            services=services,
        ),
    )


@router.get(
    "/pool-status",
    summary="Database pool status",
    description="Get detailed database connection pool statistics",
)
async def pool_status() -> dict:
    """
    Get database connection pool status for debugging.

    Returns:
        Pool statistics including size, checked out connections, overflow, etc.
    """
    return get_pool_status()
