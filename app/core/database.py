"""
Database connection and session management using SQLModel async.
"""
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlmodel import SQLModel
from app.config import get_settings
from app.utils.logging import get_logger

settings = get_settings()
logger = get_logger(__name__)

# Create async engine with optimized pool settings
# Key changes to prevent connection exhaustion:
# - pool_pre_ping: Check connection health before use (handles stale connections)
# - pool_recycle: Recycle connections to prevent MySQL-side timeout
# - Reduced pool_size to leave headroom for other connections
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,  # Log SQL queries in debug mode
    pool_pre_ping=True,  # Enable connection health checks - CRITICAL for preventing stale connections
    pool_size=100,  # Reduced from 10 - leave headroom for monitoring/migrations
    max_overflow=200,  # Reduced from 10 - total max connections: 10
    pool_recycle=1800,  # Reduced from 1800 to 5 minutes - prevent MySQL wait_timeout issues
    pool_timeout=60,  # Reduced from 30 - fail faster when pool exhausted
    connect_args={
        "connect_timeout": 10,  # Reduced from 20 - fail faster on network issues
        "autocommit": False,  # Explicit transaction control
    },
)

# Create async session factory
async_session_maker = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,  # Don't expire objects after commit
    autoflush=False,  # Don't autoflush before queries
)


async def init_db() -> None:
    """
    Initialize database tables.
    Only use this in development environment.
    In production, use Alembic migrations instead.
    """
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)
    logger.info("Database tables created")


async def close_db() -> None:
    """
    Close database connection pool.
    Call this on application shutdown.
    """
    await engine.dispose()
    logger.info("Database connection pool closed")


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Dependency for getting async database sessions.

    IMPORTANT: This function handles transaction lifecycle automatically.
    - Commits on success
    - Rolls back on exception
    - Always closes the session

    Repository methods should NOT call commit() - use flush() instead.
    This prevents double commits and ensures proper transaction handling.

    Yields:
        AsyncSession: Database session

    Usage:
        @router.get("/items")
        async def get_items(session: AsyncSession = Depends(get_session)):
            ...
    """
    async with async_session_maker() as session:
        try:
            yield session
            # Only commit if there are pending changes
            if session.in_transaction():
                await session.commit()
        except Exception as e:
            # Log the error before rollback
            logger.warning(
                "Session exception, rolling back",
                error=str(e),
                error_type=type(e).__name__,
            )
            await session.rollback()
            raise
        finally:
            # Always ensure session is properly closed and returned to pool
            await session.close()


def get_pool_status() -> dict:
    """
    Get current connection pool status for monitoring.

    Returns:
        dict with pool statistics
    """
    pool = engine.pool
    status = {
        "pool_size": pool.size(),
        "checked_in": pool.checkedin(),
        "checked_out": pool.checkedout(),
        "overflow": pool.overflow(),
        "invalidated": pool.invalidatedcount(),
    }
