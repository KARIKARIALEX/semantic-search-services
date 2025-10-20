"""Statistics endpoints."""

from fastapi import APIRouter, HTTPException, Depends

from app.core.dependencies import get_settings, verify_mongodb_connection, require_auth
from app.core.config import Settings
from app.services.database import db_manager


router = APIRouter(prefix="/stats", tags=["Statistics"])


@router.get("/{index_name}")
async def get_index_stats(
    index_name: str,
    settings: Settings = Depends(get_settings),
    _: None = Depends(verify_mongodb_connection),
    current_user: dict = Depends(require_auth())
):
    """Get statistics about an index."""
    try:
        stats = await db_manager.get_document_stats(index_name, current_user["id"])
        return {
            "index_name": index_name,
            **stats
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
