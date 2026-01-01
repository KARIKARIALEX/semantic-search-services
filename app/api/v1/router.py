"""Main API router that includes all v1 routes."""

from fastapi import APIRouter

from app.api.v1.system import router as system_router
from app.api.v1.auth import router as auth_router
from app.api.v1.indexes import router as indexes_router
from app.api.v1.documents import router as documents_router
from app.api.v1.search import router as search_router
from app.api.v1.chat import router as chat_router
from app.api.v1.stats import router as stats_router
from app.api.v1.images import router as images_router
from app.api.v1.telegram_bots import router as telegram_bots_router
from app.api.v1.webhook import router as webhook_router
from app.api.v1.whatsapp import router as whatsapp_router
from app.api.v1.tools import router as tools_router

# Create main API router
api_router = APIRouter(prefix="/api/v1")

# Include all route modules
api_router.include_router(system_router)
api_router.include_router(auth_router)
api_router.include_router(indexes_router)
api_router.include_router(documents_router)
api_router.include_router(search_router)
api_router.include_router(chat_router)
api_router.include_router(stats_router)
api_router.include_router(images_router)
api_router.include_router(telegram_bots_router)
api_router.include_router(webhook_router)
api_router.include_router(whatsapp_router)
api_router.include_router(tools_router)
