"""Index management endpoints."""

from typing import List
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel

from app.core.dependencies import get_settings, verify_mongodb_connection, require_auth
from app.core.config import Settings
from app.services.database import db_manager
from app.models.models import IndexCreate, IndexResponse


router = APIRouter(prefix="/indexes", tags=["Index Management"])


@router.post("", response_model=IndexResponse)
async def create_index(
    index_data: IndexCreate,
    settings: Settings = Depends(get_settings),
    _: None = Depends(verify_mongodb_connection),
    current_user: dict = require_auth()
):
    """Create a new index."""
    try:
        result = await db_manager.create_index(
            index_name=index_data.index_name,
            user_id=current_user["id"],
            description=index_data.description
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("", response_model=List[IndexResponse])
async def list_indexes(
    settings: Settings = Depends(get_settings),
    _: None = Depends(verify_mongodb_connection),
    current_user: dict = require_auth()
):
    """List all available indexes for the current user."""
    try:
        return await db_manager.list_indexes(current_user["id"])
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{index_name}", response_model=IndexResponse)
async def get_index_info(
    index_name: str,
    settings: Settings = Depends(get_settings),
    _: None = Depends(verify_mongodb_connection),
    current_user: dict = require_auth()
):
    """Get information about a specific index."""
    try:
        result = await db_manager.get_index_info(index_name, current_user["id"])
        if not result:
            raise HTTPException(status_code=404, detail=f"Index '{index_name}' not found")
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{index_name}")
async def delete_index(
    index_name: str,
    settings: Settings = Depends(get_settings),
    _: None = Depends(verify_mongodb_connection),
    current_user: dict = require_auth()
):
    """Delete an index and all its documents."""
    try:
        await db_manager.delete_index(index_name, current_user["id"])
        return {"message": f"Index '{index_name}' deleted successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
