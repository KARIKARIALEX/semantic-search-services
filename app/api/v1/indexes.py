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
    current_user: dict = Depends(require_auth())
):
    """Create a new index."""
    try:
        # Validate user data
        if not current_user or "id" not in current_user:
            raise HTTPException(
                status_code=401, 
                detail="Invalid user data: user ID not found"
            )
        
        user_id = current_user["id"]
        print(f"Creating index '{index_data.index_name}' for user: {user_id}")
        
        result = await db_manager.create_index(
            index_name=index_data.index_name,
            user_id=user_id,
            description=index_data.description
        )
        return result
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        print(f"Error creating index: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to create index: {str(e)}")


@router.get("", response_model=List[IndexResponse])
async def list_indexes(
    settings: Settings = Depends(get_settings),
    _: None = Depends(verify_mongodb_connection),
    current_user: dict = Depends(require_auth())
):
    """List all available indexes for the current user."""
    try:
        # Validate user data
        if not current_user or "id" not in current_user:
            raise HTTPException(
                status_code=401, 
                detail="Invalid user data: user ID not found"
            )
        
        user_id = current_user["id"]
        print(f"Listing indexes for user: {user_id}")
        
        return await db_manager.list_indexes(user_id)
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error listing indexes: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to list indexes: {str(e)}")


@router.get("/{index_name}", response_model=IndexResponse)
async def get_index_info(
    index_name: str,
    settings: Settings = Depends(get_settings),
    _: None = Depends(verify_mongodb_connection),
    current_user: dict = Depends(require_auth())
):
    """Get information about a specific index."""
    try:
        # Validate user data
        if not current_user or "id" not in current_user:
            raise HTTPException(
                status_code=401, 
                detail="Invalid user data: user ID not found"
            )
        
        user_id = current_user["id"]
        print(f"Getting index info for '{index_name}' and user: {user_id}")
        
        result = await db_manager.get_index_info(index_name, user_id)
        if not result:
            raise HTTPException(status_code=404, detail=f"Index '{index_name}' not found")
        return result
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error getting index info: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get index info: {str(e)}")


@router.delete("/{index_name}")
async def delete_index(
    index_name: str,
    settings: Settings = Depends(get_settings),
    _: None = Depends(verify_mongodb_connection),
    current_user: dict = Depends(require_auth())
):
    """Delete an index and all its documents."""
    try:
        # Validate user data
        if not current_user or "id" not in current_user:
            raise HTTPException(
                status_code=401, 
                detail="Invalid user data: user ID not found"
            )
        
        user_id = current_user["id"]
        print(f"Deleting index '{index_name}' for user: {user_id}")
        
        await db_manager.delete_index(index_name, user_id)
        return {"message": f"Index '{index_name}' deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error deleting index: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to delete index: {str(e)}")
