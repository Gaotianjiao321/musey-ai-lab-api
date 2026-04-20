"""
FastAPI application entry point.
Main application initialization and lifecycle management.
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.gzip import GZipMiddleware
from app.config import get_settings
from app.core.database import init_db, close_db
from app.core.redis import init_redis, close_redis
from app.middleware.cors import setup_cors
from app.middleware.logging import setup_logging_middleware
from app.middleware.error_handler import setup_exception_handlers
from app.api.v1.router import api_router
from app.utils.logging import setup_logging, get_logger
from app.utils.ai_service import close_ai_client

settings = get_settings()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager.
    Handles startup and shutdown events.
    """
    # Startup
    logger.info(
        "Application starting",
        app_name=settings.APP_NAME,
        version=settings.APP_VERSION,
        environment=settings.ENVIRONMENT,
    )

    # Initialize logging
    setup_logging()

    # Initialize Redis (optional - gracefully handle if not available)
    try:
        await init_redis()
    except Exception as e:
        logger.warning(
            "Redis connection failed - running without cache",
            error=str(e),
        )

    # Initialize database (only in development)
    if settings.ENVIRONMENT == "development":
        logger.info("Development mode: Creating database tables")
        try:
            await init_db()
        except Exception as e:
            logger.warning(
                "Database initialization failed",
                error=str(e),
            )

    logger.info("Application started successfully")

    yield

    # Shutdown
    logger.info("Application shutting down")
    try:
        await close_redis()
    except Exception:
        pass
    await close_db()
    close_ai_client()  # Close HTTP connection pool
    logger.info("Application shutdown complete")


# Create FastAPI application
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="FastAPI template with User authentication, AI Tasks, and File upload",
    docs_url="/api/docs" if settings.ENVIRONMENT != "production" else None,
    redoc_url="/api/redoc" if settings.ENVIRONMENT != "production" else None,
    openapi_url="/api/openapi.json" if settings.ENVIRONMENT != "production" else None,
    lifespan=lifespan,
)

# Setup middleware
setup_cors(app)
setup_logging_middleware(app)

# Add GZip compression
app.add_middleware(GZipMiddleware, minimum_size=1000)

# Setup exception handlers
setup_exception_handlers(app)

# Include API routers
app.include_router(api_router, prefix="/api/v1")


# Root endpoint
@app.get("/", tags=["Root"])
async def root():
    """Root endpoint"""
    return {
        "message": f"Welcome to {settings.APP_NAME}",
        "version": settings.APP_VERSION,
        "docs": "/api/docs" if settings.ENVIRONMENT != "production" else "disabled",
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.SERVER_HOST,
        port=settings.SERVER_PORT,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower(),
    )
