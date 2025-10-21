"""Telegram Bot API endpoints."""

from fastapi import APIRouter, HTTPException, Depends, Request
from typing import List, Optional

from app.core.dependencies import get_settings, verify_mongodb_connection, require_auth
from app.core.config import Settings
from app.services.telegram_bot import telegram_bot_service
from app.models.models import (
    TelegramBotCreate, 
    TelegramBotResponse, 
    TelegramBotUpdate, 
    TelegramBotStats,
    TelegramWebhookUpdate
)

router = APIRouter(prefix="/telegram-bots", tags=["Telegram Bots"])


@router.post("/", response_model=TelegramBotResponse)
async def create_telegram_bot(
    request: TelegramBotCreate,
    settings: Settings = Depends(get_settings),
    _: None = Depends(verify_mongodb_connection),
    current_user: dict = Depends(require_auth())
):
    """Create and deploy a new Telegram bot."""
    try:
        # Validate user data
        if not current_user or "id" not in current_user:
            raise HTTPException(
                status_code=401, 
                detail="Invalid user data: user ID not found"
            )
        
        user_id = current_user["id"]
        print(f"Creating Telegram bot for user: {user_id}, index: {request.index_name}")
        
        # Create the bot
        bot_response = await telegram_bot_service.create_bot(
            bot_token=request.bot_token,
            bot_name=request.bot_name,
            index_name=request.index_name,
            webhook_url=request.webhook_url,
            description=request.description,
            user_id=user_id
        )
        
        return bot_response
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error creating Telegram bot: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to create bot: {str(e)}")


@router.get("/", response_model=List[TelegramBotResponse])
async def list_telegram_bots(
    settings: Settings = Depends(get_settings),
    _: None = Depends(verify_mongodb_connection),
    current_user: dict = Depends(require_auth())
):
    """List all Telegram bots for the current user."""
    try:
        # Validate user data
        if not current_user or "id" not in current_user:
            raise HTTPException(
                status_code=401, 
                detail="Invalid user data: user ID not found"
            )
        
        user_id = current_user["id"]
        print(f"Listing Telegram bots for user: {user_id}")
        
        bots = await telegram_bot_service.list_bots(user_id=user_id)
        return bots
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error listing Telegram bots: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to list bots: {str(e)}")


@router.get("/{bot_id}", response_model=TelegramBotResponse)
async def get_telegram_bot(
    bot_id: str,
    settings: Settings = Depends(get_settings),
    _: None = Depends(verify_mongodb_connection),
    current_user: dict = Depends(require_auth())
):
    """Get a specific Telegram bot by ID."""
    try:
        # Validate user data
        if not current_user or "id" not in current_user:
            raise HTTPException(
                status_code=401, 
                detail="Invalid user data: user ID not found"
            )
        
        user_id = current_user["id"]
        print(f"Getting Telegram bot {bot_id} for user: {user_id}")
        
        bot = await telegram_bot_service.get_bot(bot_id)
        if not bot:
            raise HTTPException(status_code=404, detail="Bot not found")
        
        # Verify ownership
        from app.services.database import db_manager
        bot_doc = await db_manager.db.telegram_bots.find_one({"bot_id": bot_id})
        if not bot_doc or bot_doc.get("user_id") != user_id:
            raise HTTPException(status_code=403, detail="Access denied")
        
        return bot
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error getting Telegram bot: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get bot: {str(e)}")


@router.put("/{bot_id}", response_model=TelegramBotResponse)
async def update_telegram_bot(
    bot_id: str,
    updates: TelegramBotUpdate,
    settings: Settings = Depends(get_settings),
    _: None = Depends(verify_mongodb_connection),
    current_user: dict = Depends(require_auth())
):
    """Update a Telegram bot configuration."""
    try:
        # Validate user data
        if not current_user or "id" not in current_user:
            raise HTTPException(
                status_code=401, 
                detail="Invalid user data: user ID not found"
            )
        
        user_id = current_user["id"]
        print(f"Updating Telegram bot {bot_id} for user: {user_id}")
        
        # Verify ownership
        from app.services.database import db_manager
        bot_doc = await db_manager.db.telegram_bots.find_one({"bot_id": bot_id})
        if not bot_doc or bot_doc.get("user_id") != user_id:
            raise HTTPException(status_code=403, detail="Access denied")
        
        # Prepare updates
        update_data = {k: v for k, v in updates.dict().items() if v is not None}
        if not update_data:
            raise HTTPException(status_code=400, detail="No updates provided")
        
        # Update the bot
        bot_response = await telegram_bot_service.update_bot(bot_id, update_data)
        if not bot_response:
            raise HTTPException(status_code=404, detail="Bot not found")
        
        return bot_response
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error updating Telegram bot: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to update bot: {str(e)}")


@router.delete("/{bot_id}")
async def delete_telegram_bot(
    bot_id: str,
    settings: Settings = Depends(get_settings),
    _: None = Depends(verify_mongodb_connection),
    current_user: dict = Depends(require_auth())
):
    """Delete a Telegram bot."""
    try:
        # Validate user data
        if not current_user or "id" not in current_user:
            raise HTTPException(
                status_code=401, 
                detail="Invalid user data: user ID not found"
            )
        
        user_id = current_user["id"]
        print(f"Deleting Telegram bot {bot_id} for user: {user_id}")
        
        # Verify ownership
        from app.services.database import db_manager
        bot_doc = await db_manager.db.telegram_bots.find_one({"bot_id": bot_id})
        if not bot_doc or bot_doc.get("user_id") != user_id:
            raise HTTPException(status_code=403, detail="Access denied")
        
        # Delete the bot
        success = await telegram_bot_service.delete_bot(bot_id)
        if not success:
            raise HTTPException(status_code=404, detail="Bot not found")
        
        return {"message": "Bot deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error deleting Telegram bot: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to delete bot: {str(e)}")


@router.get("/{bot_id}/stats", response_model=TelegramBotStats)
async def get_telegram_bot_stats(
    bot_id: str,
    settings: Settings = Depends(get_settings),
    _: None = Depends(verify_mongodb_connection),
    current_user: dict = Depends(require_auth())
):
    """Get statistics for a Telegram bot."""
    try:
        # Validate user data
        if not current_user or "id" not in current_user:
            raise HTTPException(
                status_code=401, 
                detail="Invalid user data: user ID not found"
            )
        
        user_id = current_user["id"]
        print(f"Getting stats for Telegram bot {bot_id} for user: {user_id}")
        
        # Verify ownership
        from app.services.database import db_manager
        bot_doc = await db_manager.db.telegram_bots.find_one({"bot_id": bot_id})
        if not bot_doc or bot_doc.get("user_id") != user_id:
            raise HTTPException(status_code=403, detail="Access denied")
        
        # Get stats
        stats = await telegram_bot_service.get_bot_stats(bot_id)
        if not stats:
            raise HTTPException(status_code=404, detail="Bot not found")
        
        return stats
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error getting Telegram bot stats: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get bot stats: {str(e)}")


@router.post("/{bot_id}/webhook")
async def handle_telegram_webhook(
    bot_id: str,
    request: Request,
    settings: Settings = Depends(get_settings),
    _: None = Depends(verify_mongodb_connection)
):
    """Handle incoming Telegram webhook updates."""
    try:
        print(f"Received webhook for bot {bot_id}")
        
        # Get update data
        update_data = await request.json()
        
        # Process the update
        await telegram_bot_service.handle_webhook_update(bot_id, update_data)
        
        return {"status": "ok"}
        
    except Exception as e:
        print(f"Error handling webhook for bot {bot_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to process webhook: {str(e)}")


@router.post("/{bot_id}/set-webhook")
async def set_telegram_webhook(
    bot_id: str,
    webhook_url: str,
    settings: Settings = Depends(get_settings),
    _: None = Depends(verify_mongodb_connection),
    current_user: dict = Depends(require_auth())
):
    """Set webhook URL for a Telegram bot."""
    try:
        # Validate user data
        if not current_user or "id" not in current_user:
            raise HTTPException(
                status_code=401, 
                detail="Invalid user data: user ID not found"
            )
        
        user_id = current_user["id"]
        print(f"Setting webhook for bot {bot_id} for user: {user_id}")
        
        # Verify ownership
        from app.services.database import db_manager
        bot_doc = await db_manager.db.telegram_bots.find_one({"bot_id": bot_id})
        if not bot_doc or bot_doc.get("user_id") != user_id:
            raise HTTPException(status_code=403, detail="Access denied")
        
        # Update webhook URL
        updates = {"webhook_url": webhook_url}
        bot_response = await telegram_bot_service.update_bot(bot_id, updates)
        if not bot_response:
            raise HTTPException(status_code=404, detail="Bot not found")
        
        return {"message": "Webhook set successfully", "webhook_url": webhook_url}
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error setting webhook for bot {bot_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to set webhook: {str(e)}")


@router.post("/{bot_id}/auto-setup-webhook")
async def auto_setup_telegram_webhook(
    bot_id: str,
    settings: Settings = Depends(get_settings),
    _: None = Depends(verify_mongodb_connection),
    current_user: dict = Depends(require_auth())
):
    """Automatically set up webhook for a Telegram bot."""
    try:
        # Validate user data
        if not current_user or "id" not in current_user:
            raise HTTPException(
                status_code=401, 
                detail="Invalid user data: user ID not found"
            )
        
        user_id = current_user["id"]
        print(f"Auto-setting up webhook for bot {bot_id} for user: {user_id}")
        
        # Verify ownership
        from app.services.database import db_manager
        bot_doc = await db_manager.db.telegram_bots.find_one({"bot_id": bot_id})
        if not bot_doc or bot_doc.get("user_id") != user_id:
            raise HTTPException(status_code=403, detail="Access denied")
        
        # Auto-setup webhook
        success = await telegram_bot_service.setup_webhook_for_bot(bot_id)
        if not success:
            raise HTTPException(status_code=500, detail="Failed to auto-setup webhook")
        
        # Get updated bot info
        bot_response = await telegram_bot_service.get_bot(bot_id)
        if not bot_response:
            raise HTTPException(status_code=404, detail="Bot not found")
        
        return {
            "message": "Webhook auto-setup successful", 
            "webhook_url": bot_response.webhook_url,
            "bot_id": bot_id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error auto-setting up webhook for bot {bot_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to auto-setup webhook: {str(e)}")


@router.delete("/{bot_id}/webhook")
async def delete_telegram_webhook(
    bot_id: str,
    settings: Settings = Depends(get_settings),
    _: None = Depends(verify_mongodb_connection),
    current_user: dict = Depends(require_auth())
):
    """Remove webhook for a Telegram bot."""
    try:
        # Validate user data
        if not current_user or "id" not in current_user:
            raise HTTPException(
                status_code=401, 
                detail="Invalid user data: user ID not found"
            )
        
        user_id = current_user["id"]
        print(f"Removing webhook for bot {bot_id} for user: {user_id}")
        
        # Verify ownership
        from app.services.database import db_manager
        bot_doc = await db_manager.db.telegram_bots.find_one({"bot_id": bot_id})
        if not bot_doc or bot_doc.get("user_id") != user_id:
            raise HTTPException(status_code=403, detail="Access denied")
        
        # Remove webhook
        try:
            from telegram import Bot
            bot = Bot(token=bot_doc["bot_token"])
            await bot.delete_webhook()
        except ImportError:
            raise HTTPException(status_code=500, detail="Telegram bot functionality requires python-telegram-bot library")
        
        # Update database
        updates = {"webhook_url": None}
        await telegram_bot_service.update_bot(bot_id, updates)
        
        return {"message": "Webhook removed successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error removing webhook for bot {bot_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to remove webhook: {str(e)}")
