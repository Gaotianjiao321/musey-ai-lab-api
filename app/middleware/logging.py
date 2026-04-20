"""
Request logging middleware.
Logs all incoming requests and responses.
"""
import time
from typing import Callable
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from app.utils.logging import get_logger

logger = get_logger(__name__)


class LoggingMiddleware(BaseHTTPMiddleware):
    """
    Middleware to log all HTTP requests and responses.
    Records method, path, query parameters, status code, and processing time.
    """

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Record request start time
        start_time = time.perf_counter()

        # Call next handler
        response = await call_next(request)

        # Calculate processing time
        process_time_ms = (time.perf_counter() - start_time) * 1000

        # Log request information
        logger.info(
            "request_completed",
            method=request.method,
            path=request.url.path,
            query=str(request.query_params),
            status_code=response.status_code,
            process_time_ms=f"{process_time_ms:.2f}",
            client_host=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent", ""),
        )

        # Add processing time to response headers
        response.headers["X-Process-Time"] = f"{process_time_ms:.2f}ms"

        return response


def setup_logging_middleware(app) -> None:
    """
    Configure logging middleware for the application.

    Args:
        app: FastAPI application instance
    """
    app.add_middleware(LoggingMiddleware)
