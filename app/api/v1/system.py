"""System health and status endpoints."""

import os
from datetime import datetime
from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.core.dependencies import get_settings
from app.core.config import Settings
from app.services.database import db_manager
from app.services.embeddings import embedding_service


class HealthResponse(BaseModel):
    """Health check response model."""
    status: str
    version: str
    timestamp: str
    services: dict[str, str]


router = APIRouter(prefix="/system", tags=["System"])


@router.get("/health", response_model=HealthResponse)
async def health_check(settings: Settings = Depends(get_settings)):
    """Health check endpoint."""
    try:
        # Test database connection
        await db_manager.client.admin.command('ping')
        db_status = "healthy"
    except Exception:
        db_status = "unhealthy"
    
    try:
        # Test OpenAI connection
        await embedding_service.get_embedding("test")
        openai_status = "healthy"
    except Exception:
        openai_status = "unhealthy"
    
    return HealthResponse(
        status="healthy" if db_status == "healthy" and openai_status == "healthy" else "unhealthy",
        version=settings.app_version,
        timestamp=datetime.utcnow().isoformat(),
        services={
            "database": db_status,
            "openai": openai_status
        }
    )


@router.get("/config")
async def get_config(settings: Settings = Depends(get_settings)):
    """Get current server configuration (for debugging)."""
    return {
        "allowed_file_types": settings.allowed_file_types,
        "max_file_size": settings.max_file_size,
        "app_version": settings.app_version,
        "debug": settings.debug,
        "environment_vars": {
            "ALLOWED_FILE_TYPES": os.getenv("ALLOWED_FILE_TYPES", "not set")
        }
    }