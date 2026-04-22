"""
API v1 router configuration.
Aggregates all v1 API routers.
"""
from fastapi import APIRouter
from app.api.v1 import auth, users, health, files, ai_tasks, canvas, settings, image_agent

api_router = APIRouter()

# Include all v1 routers
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(files.router)
api_router.include_router(ai_tasks.router)
api_router.include_router(canvas.router)
api_router.include_router(image_agent.router)
api_router.include_router(settings.router)
