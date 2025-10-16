"""Authentication endpoints."""

from fastapi import APIRouter, HTTPException, Depends, Form
from fastapi.security import OAuth2PasswordRequestForm
from typing import Optional
import httpx
import os

from app.core.dependencies import get_current_user, oauth2_scheme
from app.core.config import Settings


router = APIRouter(prefix="/auth", tags=["Account-Services"])


@router.post("/token")
async def login_for_access_token(
    form_data: OAuth2PasswordRequestForm = Depends(),
    settings: Settings = Depends()
):
    """Login for access token - proxy to backend authentication service."""
    try:
        # Prepare form data for backend
        form_data_dict = {
            "username": form_data.username,
            "password": form_data.password
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{settings.backend_url}/auth/token",
                data=form_data_dict,
                headers={"Content-Type": "application/x-www-form-urlencoded"},
                timeout=10.0
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                raise HTTPException(
                    status_code=response.status_code,
                    detail="Invalid credentials"
                )
    except httpx.RequestError:
        raise HTTPException(
            status_code=500,
            detail="Authentication service unavailable"
        )


@router.post("/register")
async def register_user(
    username: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    full_name: Optional[str] = Form(None),
    settings: Settings = Depends()
):
    """Register a new user - proxy to backend authentication service."""
    try:
        form_data = {
            "username": username,
            "email": email,
            "password": password,
        }
        if full_name:
            form_data["full_name"] = full_name
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{settings.backend_url}/auth/register",
                data=form_data,
                headers={"Content-Type": "application/x-www-form-urlencoded"},
                timeout=10.0
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                raise HTTPException(
                    status_code=response.status_code,
                    detail=response.text
                )
    except httpx.RequestError:
        raise HTTPException(
            status_code=500,
            detail="Authentication service unavailable"
        )


@router.get("/verify-token")
async def verify_token(
    current_user: dict = Depends(get_current_user)
):
    """Verify if the current token is valid."""
    return current_user


@router.get("/me")
async def get_current_user_info(
    current_user: dict = Depends(get_current_user)
):
    """Get current user information."""
    return current_user


@router.get("/debug-token")
async def debug_token_info(
    current_user: dict = Depends(get_current_user)
):
    """Debug endpoint to inspect token data structure."""
    return {
        "message": "Token debug information",
        "user_data": current_user,
        "available_fields": list(current_user.keys()) if isinstance(current_user, dict) else "Not a dict",
        "user_id": current_user.get("id", "NOT_FOUND"),
        "user_id_type": type(current_user.get("id", None)).__name__
    }