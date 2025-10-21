"""Telegram Bot service for RAG integration."""

import asyncio
import logging
import os
from datetime import datetime
from typing import Dict, Any, Optional, List
import httpx

# Optional Telegram imports - will be available if python-telegram-bot is installed
try:
    from telegram import Bot, Update, InlineKeyboardButton, InlineKeyboardMarkup
    from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
    from telegram.error import TelegramError
    TELEGRAM_AVAILABLE = True
except ImportError:
    TELEGRAM_AVAILABLE = False
    # Create dummy classes for type hints
    class Bot:
        pass
    class Update:
        pass
    class TelegramError(Exception):
        pass

from app.core.config import settings
from app.services.rag import rag_service
from app.services.database import db_manager
from app.models.models import ChatRequest, TelegramBotResponse, TelegramBotStats
import httpx

logger = logging.getLogger(__name__)


class TelegramBotService:
    """Service for managing Telegram bots with RAG integration."""
    
    def __init__(self):
        self.active_bots: Dict[str, Any] = {}  # Application type when available
        self.bot_configs: Dict[str, Dict[str, Any]] = {}
    
    def _check_telegram_available(self):
        """Check if Telegram library is available."""
        if not TELEGRAM_AVAILABLE:
            raise Exception("Telegram bot functionality requires python-telegram-bot library. Please install it with: pip install python-telegram-bot==21.7")
    
    async def _detect_webhook_url(self, bot_id: str) -> Optional[str]:
        """Automatically detect the best webhook URL for the bot."""
        try:
            # Try to detect if we're running on a cloud platform
            base_url = settings.base_url
            
            # Check if we're running on Google Cloud Run
            if os.getenv("K_SERVICE"):
                # Running on Google Cloud Run
                service_name = os.getenv("K_SERVICE")
                region = os.getenv("GOOGLE_CLOUD_REGION", "europe-west1")
                project_id = os.getenv("GOOGLE_CLOUD_PROJECT")
                if project_id:
                    base_url = f"https://{service_name}-{project_id}.{region}.run.app"
            
            # Check if we're running on Heroku
            elif os.getenv("DYNO"):
                app_name = os.getenv("HEROKU_APP_NAME")
                if app_name:
                    base_url = f"https://{app_name}.herokuapp.com"
            
            # Check if we're running on Railway
            elif os.getenv("RAILWAY_STATIC_URL"):
                base_url = os.getenv("RAILWAY_STATIC_URL")
            
            # Check if we're running on Render
            elif os.getenv("RENDER_EXTERNAL_URL"):
                base_url = os.getenv("RENDER_EXTERNAL_URL")
            
            # Check if we're running on Fly.io
            elif os.getenv("FLY_APP_NAME"):
                app_name = os.getenv("FLY_APP_NAME")
                base_url = f"https://{app_name}.fly.dev"
            
            # For local development, try to detect ngrok
            elif settings.debug and "127.0.0.1" in base_url or "localhost" in base_url:
                try:
                    # Try to get ngrok tunnel info
                    async with httpx.AsyncClient() as client:
                        response = await client.get("http://127.0.0.1:4040/api/tunnels", timeout=2.0)
                        if response.status_code == 200:
                            tunnels = response.json().get("tunnels", [])
                            for tunnel in tunnels:
                                if tunnel.get("proto") == "https":
                                    base_url = tunnel.get("public_url")
                                    break
                except:
                    pass  # ngrok not running or not accessible
            
            # Construct webhook URL
            if base_url and not base_url.startswith("http://127.0.0.1") and not base_url.startswith("http://localhost"):
                webhook_url = f"{base_url}/api/v1/telegram-bots/{bot_id}/webhook"
                logger.info(f"Auto-detected webhook URL: {webhook_url}")
                return webhook_url
            else:
                logger.warning(f"Could not auto-detect public webhook URL. Base URL: {base_url}")
                return None
                
        except Exception as e:
            logger.error(f"Error detecting webhook URL: {e}")
            return None
    
    async def create_bot(self, bot_token: str, bot_name: str, index_name: str, 
                        webhook_url: Optional[str] = None, description: Optional[str] = None,
                        user_id: str = "system") -> TelegramBotResponse:
        """Create and deploy a new Telegram bot."""
        self._check_telegram_available()
        try:
            # Validate bot token by getting bot info
            bot = Bot(token=bot_token)
            bot_info = await bot.get_me()
            
            bot_id = str(bot_info.id)
            bot_username = bot_info.username
            
            # Store bot configuration in database
            bot_config = {
                "bot_id": bot_id,
                "bot_token": bot_token,
                "bot_name": bot_name,
                "bot_username": bot_username,
                "index_name": index_name,
                "webhook_url": webhook_url,
                "description": description,
                "is_active": True,
                "created_at": datetime.utcnow().isoformat(),
                "user_id": user_id,
                "total_messages": 0,
                "active_users": []
            }
            
            # Set up webhook - try provided URL first, then auto-detect
            webhook_set = False
            
            # Try provided webhook URL first
            if (webhook_url and 
                webhook_url not in ["string", "null", "None", ""] and 
                webhook_url.startswith("http") and 
                len(webhook_url) > 10):
                logger.info(f"Setting up provided webhook for bot {bot_id}: {webhook_url}")
                try:
                    await self._set_webhook(bot, webhook_url)
                    webhook_set = True
                except Exception as e:
                    logger.warning(f"Failed to set provided webhook, trying auto-detection: {e}")
                    webhook_url = None
            
            # If no webhook set and auto-webhook is enabled, try to auto-detect
            if not webhook_set and settings.auto_webhook:
                auto_webhook_url = await self._detect_webhook_url(bot_id)
                if auto_webhook_url:
                    logger.info(f"Auto-detected webhook URL for bot {bot_id}: {auto_webhook_url}")
                    try:
                        await self._set_webhook(bot, auto_webhook_url)
                        webhook_url = auto_webhook_url
                        bot_config["webhook_url"] = auto_webhook_url
                        webhook_set = True
                    except Exception as e:
                        logger.warning(f"Failed to set auto-detected webhook: {e}")
                        webhook_url = None
            
            if not webhook_set:
                logger.info(f"No webhook set for bot {bot_id} - bot will not receive messages until webhook is configured")
                webhook_url = None
                bot_config["webhook_url"] = None
            
            # Store in database
            await db_manager.db.telegram_bots.insert_one(bot_config)
            
            # Store in memory for quick access
            self.bot_configs[bot_id] = bot_config
            
            logger.info(f"Created Telegram bot {bot_name} (ID: {bot_id})")
            
            return TelegramBotResponse(
                bot_id=bot_id,
                bot_name=bot_name,
                bot_username=bot_username,
                index_name=index_name,
                is_active=True,
                created_at=bot_config["created_at"],
                webhook_url=webhook_url,
                description=description
            )
            
        except TelegramError as e:
            logger.error(f"Telegram API error: {e}")
            raise Exception(f"Invalid bot token or Telegram API error: {str(e)}")
        except Exception as e:
            logger.error(f"Error creating bot: {e}")
            raise Exception(f"Failed to create bot: {str(e)}")
    
    async def get_bot(self, bot_id: str) -> Optional[TelegramBotResponse]:
        """Get bot information by ID."""
        try:
            bot_doc = await db_manager.db.telegram_bots.find_one({"bot_id": bot_id})
            if not bot_doc:
                return None
            
            return TelegramBotResponse(
                bot_id=bot_doc["bot_id"],
                bot_name=bot_doc["bot_name"],
                bot_username=bot_doc["bot_username"],
                index_name=bot_doc["index_name"],
                is_active=bot_doc["is_active"],
                created_at=bot_doc["created_at"],
                webhook_url=bot_doc.get("webhook_url"),
                description=bot_doc.get("description")
            )
        except Exception as e:
            logger.error(f"Error getting bot {bot_id}: {e}")
            return None
    
    async def list_bots(self, user_id: str = None) -> List[TelegramBotResponse]:
        """List all bots, optionally filtered by user."""
        try:
            query = {"user_id": user_id} if user_id else {}
            bots = await db_manager.db.telegram_bots.find(query).to_list(length=None)
            
            return [
                TelegramBotResponse(
                    bot_id=bot["bot_id"],
                    bot_name=bot["bot_name"],
                    bot_username=bot["bot_username"],
                    index_name=bot["index_name"],
                    is_active=bot["is_active"],
                    created_at=bot["created_at"],
                    webhook_url=bot.get("webhook_url"),
                    description=bot.get("description")
                )
                for bot in bots
            ]
        except Exception as e:
            logger.error(f"Error listing bots: {e}")
            return []
    
    async def update_bot(self, bot_id: str, updates: Dict[str, Any]) -> Optional[TelegramBotResponse]:
        """Update bot configuration."""
        try:
            # Update in database
            result = await db_manager.db.telegram_bots.update_one(
                {"bot_id": bot_id},
                {"$set": updates}
            )
            
            if result.modified_count == 0:
                return None
            
            # Update in memory
            if bot_id in self.bot_configs:
                self.bot_configs[bot_id].update(updates)
            
            # If webhook URL changed, update webhook
            if "webhook_url" in updates and updates["webhook_url"]:
                bot_doc = await db_manager.db.telegram_bots.find_one({"bot_id": bot_id})
                if bot_doc:
                    bot = Bot(token=bot_doc["bot_token"])
                    await self._set_webhook(bot, updates["webhook_url"])
            
            return await self.get_bot(bot_id)
        except Exception as e:
            logger.error(f"Error updating bot {bot_id}: {e}")
            return None
    
    async def delete_bot(self, bot_id: str) -> bool:
        """Delete a bot."""
        try:
            # Remove webhook
            bot_doc = await db_manager.db.telegram_bots.find_one({"bot_id": bot_id})
            if bot_doc:
                bot = Bot(token=bot_doc["bot_token"])
                await bot.delete_webhook()
            
            # Remove from database
            result = await db_manager.db.telegram_bots.delete_one({"bot_id": bot_id})
            
            # Remove from memory
            if bot_id in self.bot_configs:
                del self.bot_configs[bot_id]
            
            return result.deleted_count > 0
        except Exception as e:
            logger.error(f"Error deleting bot {bot_id}: {e}")
            return False
    
    async def get_bot_stats(self, bot_id: str) -> Optional[TelegramBotStats]:
        """Get bot statistics."""
        try:
            bot_doc = await db_manager.db.telegram_bots.find_one({"bot_id": bot_id})
            if not bot_doc:
                return None
            
            return TelegramBotStats(
                bot_id=bot_doc["bot_id"],
                total_messages=bot_doc.get("total_messages", 0),
                active_users=len(bot_doc.get("active_users", [])),
                last_activity=bot_doc.get("last_activity"),
                created_at=bot_doc["created_at"]
            )
        except Exception as e:
            logger.error(f"Error getting bot stats {bot_id}: {e}")
            return None
    
    async def handle_webhook_update(self, bot_id: str, update_data: Dict[str, Any]) -> None:
        """Handle incoming webhook update."""
        self._check_telegram_available()
        try:
            bot_doc = await db_manager.db.telegram_bots.find_one({"bot_id": bot_id})
            if not bot_doc or not bot_doc.get("is_active"):
                return
            
            # Create bot instance
            bot = Bot(token=bot_doc["bot_token"])
            
            # Parse update
            update = Update.de_json(update_data, bot)
            
            if not update or not update.message:
                return
            
            # Process message
            await self._process_message(bot, update, bot_doc)
            
        except Exception as e:
            logger.error(f"Error handling webhook update for bot {bot_id}: {e}")
    
    async def _process_message(self, bot: Bot, update: Update, bot_config: Dict[str, Any]) -> None:
        """Process incoming message and generate RAG response."""
        self._check_telegram_available()
        try:
            message = update.message
            user_id = str(message.from_user.id)
            chat_id = message.chat_id
            text = message.text
            
            if not text:
                await message.reply_text("Please send a text message.")
                return
            
            # Update bot stats
            await self._update_bot_stats(bot_config["bot_id"], user_id)
            
            # Show typing indicator
            await bot.send_chat_action(chat_id=chat_id, action="typing")
            
            # Create chat request
            chat_request = ChatRequest(
                query=text,
                index_name=bot_config["index_name"],
                max_tokens=500,
                temperature=0.1,
                top_k=5
            )
            
            # Generate RAG response
            response = await rag_service.generate_response(chat_request, bot_config["user_id"])
            
            # Send response
            await message.reply_text(response.response)
            
            # If there are sources, send them as a separate message
            if response.sources and len(response.sources) > 0:
                sources_text = "📚 Sources:\n"
                for i, source in enumerate(response.sources[:3], 1):  # Limit to 3 sources
                    filename = source.metadata.get("filename", "Unknown")
                    sources_text += f"{i}. {filename} (Score: {source.similarity_score:.2f})\n"
                
                await message.reply_text(sources_text)
            
        except Exception as e:
            logger.error(f"Error processing message: {e}")
            await message.reply_text("Sorry, I encountered an error processing your message. Please try again.")
    
    async def _update_bot_stats(self, bot_id: str, user_id: str) -> None:
        """Update bot statistics."""
        try:
            await db_manager.db.telegram_bots.update_one(
                {"bot_id": bot_id},
                {
                    "$inc": {"total_messages": 1},
                    "$addToSet": {"active_users": user_id},
                    "$set": {"last_activity": datetime.utcnow().isoformat()}
                }
            )
        except Exception as e:
            logger.error(f"Error updating bot stats: {e}")
    
    async def _set_webhook(self, bot: Bot, webhook_url: str) -> None:
        """Set webhook for the bot."""
        self._check_telegram_available()
        try:
            await bot.set_webhook(url=webhook_url)
            logger.info(f"Webhook set for bot {bot.id}: {webhook_url}")
        except Exception as e:
            logger.error(f"Error setting webhook: {e}")
            raise
    
    async def setup_webhook_for_bot(self, bot_id: str, webhook_url: Optional[str] = None) -> bool:
        """Set up webhook for an existing bot."""
        try:
            bot_doc = await db_manager.db.telegram_bots.find_one({"bot_id": bot_id})
            if not bot_doc:
                logger.error(f"Bot {bot_id} not found")
                return False
            
            # Use provided URL or auto-detect
            if not webhook_url:
                webhook_url = await self._detect_webhook_url(bot_id)
                if not webhook_url:
                    logger.error(f"Could not auto-detect webhook URL for bot {bot_id}")
                    return False
            
            # Set up webhook
            bot = Bot(token=bot_doc["bot_token"])
            await self._set_webhook(bot, webhook_url)
            
            # Update database
            await db_manager.db.telegram_bots.update_one(
                {"bot_id": bot_id},
                {"$set": {"webhook_url": webhook_url}}
            )
            
            logger.info(f"Webhook set up successfully for bot {bot_id}: {webhook_url}")
            return True
            
        except Exception as e:
            logger.error(f"Error setting up webhook for bot {bot_id}: {e}")
            return False


# Global service instance
telegram_bot_service = TelegramBotService()
