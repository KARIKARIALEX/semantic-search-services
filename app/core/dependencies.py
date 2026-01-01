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


# Reusable HTTP client for auth (connection pooling)
_auth_client = None

def get_auth_client():
    """Get or create reusable HTTP client for auth."""
    global _auth_client
    if _auth_client is None:
        _auth_client = httpx.AsyncClient(timeout=5.0, limits=httpx.Limits(max_keepalive_connections=10))
    return _auth_client

async def verify_token(token: str, backend_url: str = None) -> dict:
    """Verify token with the backend authentication service."""
    try:
        if not backend_url:
            backend_url = settings.backend_url
        
        client = get_auth_client()
        response = await client.get(
            f"{backend_url}/auth/verify-token",
            headers={"Authorization": f"Bearer {token}"},
            timeout=5.0
        )
        
        print(f"Auth service response status: {response.status_code}")
        
        if response.status_code == 200:
            user_data = response.json()
            print(f"Auth service returned user data: {list(user_data.keys()) if isinstance(user_data, dict) else type(user_data)}")
            return user_data
        else:
            print(f"Auth service error: {response.status_code} - {response.text}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Invalid authentication token: {response.text}"
            )
    except httpx.RequestError as e:
        print(f"Request error when verifying token: {e}")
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
    
    try:
        user_data = await verify_token(credentials.credentials)
        
        # Ensure the user data has an 'id' field for compatibility
        # Check common field names that might contain the user ID
        user_id = None
        if 'id' in user_data:
            user_id = user_data['id']
        elif 'user_id' in user_data:
            user_id = user_data['user_id']
        elif 'sub' in user_data:  # JWT standard subject field
            user_id = user_data['sub']
        elif 'user' in user_data and isinstance(user_data['user'], dict):
            # If user data is nested under 'user' key
            user_obj = user_data['user']
            if 'id' in user_obj:
                user_id = user_obj['id']
            elif 'user_id' in user_obj:
                user_id = user_obj['user_id']
        
        if not user_id:
            print(f"Warning: No user ID found in token response. Available fields: {list(user_data.keys())}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token: user ID not found"
            )
        
        # Ensure 'id' field exists for backward compatibility
        user_data['id'] = str(user_id)
        
        return user_data
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error processing user token: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token"
        )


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
    return get_current_user


def optional_auth():
    """Dependency that optionally requires authentication."""
    return get_current_user_optional
