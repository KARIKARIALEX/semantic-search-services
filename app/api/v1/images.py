"""Image serving endpoints."""

import os
from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import FileResponse
from app.core.dependencies import require_auth

router = APIRouter(prefix="/images", tags=["Images"])


@router.get("/{user_id}/{index_name}/{filename}")
async def serve_image(
    user_id: str,
    index_name: str,
    filename: str,
    current_user: dict = Depends(require_auth)
):
    """Serve uploaded images."""
    try:
        # Verify user has access to this image
        if current_user["id"] != user_id:
            raise HTTPException(status_code=403, detail="Access denied")
        
        # Construct image path
        from app.core.config import settings
        image_path = os.path.join(settings.image_storage_path, user_id, index_name, filename)
        
        # Check if file exists
        if not os.path.exists(image_path):
            raise HTTPException(status_code=404, detail="Image not found")
        
        # Determine media type based on file extension
        file_extension = filename.lower().split('.')[-1] if '.' in filename else ''
        media_types = {
            'jpg': 'image/jpeg',
            'jpeg': 'image/jpeg',
            'png': 'image/png',
            'gif': 'image/gif',
            'bmp': 'image/bmp',
            'tiff': 'image/tiff',
            'webp': 'image/webp'
        }
        
        media_type = media_types.get(file_extension, 'application/octet-stream')
        
        return FileResponse(
            path=image_path,
            media_type=media_type,
            filename=filename
        )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error serving image: {str(e)}")
