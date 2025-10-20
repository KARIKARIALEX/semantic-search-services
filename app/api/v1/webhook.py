"""Webhook handlers for external services."""

from fastapi import APIRouter, Request, HTTPException, Depends
from typing import Dict, Any

from app.core.dependencies import verify_mongodb_connection
from app.services.telegram_bot import telegram_bot_service

router = APIRouter(prefix="/webhook", tags=["Webhooks"])


@router.post("/telegram/{bot_id}")
async def telegram_webhook(
    bot_id: str,
    request: Request,
    _: None = Depends(verify_mongodb_connection)
):
    """Handle incoming Telegram webhook updates for a specific bot."""
    try:
        print(f"Received Telegram webhook for bot {bot_id}")
        
        # Get update data
        update_data = await request.json()
        
        # Process the update
        await telegram_bot_service.handle_webhook_update(bot_id, update_data)
        
        return {"status": "ok"}
        
    except Exception as e:
        print(f"Error handling Telegram webhook for bot {bot_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to process webhook: {str(e)}")


@router.get("/telegram/{bot_id}")
async def telegram_webhook_verify(
    bot_id: str,
    request: Request
):
    """Verify Telegram webhook setup."""
    try:
        # Telegram sends a GET request to verify the webhook
        print(f"Telegram webhook verification for bot {bot_id}")
        
        # Return a simple response
        return {"status": "webhook_verified", "bot_id": bot_id}
        
    except Exception as e:
        print(f"Error verifying Telegram webhook for bot {bot_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to verify webhook: {str(e)}")
