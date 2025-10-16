"""FastAPI dependencies."""

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, HTTPBearer, HTTPAuthorizationCredentials
from typing import Generator, Optional
import httpx
import os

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


# OAuth2 scheme for token authentication
oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/auth/token",
    scheme_name="OAuth2PasswordBearer"
)

# HTTP Bearer scheme for API key authentication
bearer_scheme = HTTPBearer(auto_error=False)


async def verify_token(token: str, backend_url: str = None) -> dict:
    """Verify token with the backend authentication service."""
    try:
        if not backend_url:
            backend_url = settings.backend_url
        
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{backend_url}/auth/verify-token",
                headers={"Authorization": f"Bearer {token}"},
                timeout=10.0
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid authentication token"
                )
    except httpx.RequestError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication service unavailable"
        )


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme)
) -> dict:
    """Get current authenticated user from bearer token."""
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    return await verify_token(credentials.credentials)


async def get_current_user_optional(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme)
) -> Optional[dict]:
    """Get current authenticated user from bearer token (optional)."""
    if not credentials:
        return None
    
    try:
        return await verify_token(credentials.credentials)
    except HTTPException:
        return None


def require_auth():
    """Dependency that requires authentication."""
    return Depends(get_current_user)


def optional_auth():
    """Dependency that optionally requires authentication."""
    return Depends(get_current_user_optional)
