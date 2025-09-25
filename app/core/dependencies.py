"""FastAPI dependencies."""

from fastapi import Depends, HTTPException, status
from typing import Generator

from app.core.config import settings


def get_settings():
    """Get application settings."""
    return settings


def verify_mongodb_connection():
    """Verify MongoDB connection is available."""
    if not settings.mongodb_url:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="MongoDB URL not configured"
        )


def verify_openai_key():
    """Verify OpenAI API key is available."""
    if not settings.openai_api_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="OpenAI API key not configured"
        )
