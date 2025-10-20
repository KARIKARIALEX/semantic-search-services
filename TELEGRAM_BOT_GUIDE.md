# Telegram Bot Integration Guide

This guide explains how to use the new Telegram bot functionality that integrates with your RAG chat system.

## Overview

The Telegram bot feature allows you to:
- Deploy Telegram bots that can answer questions using your RAG system
- Each bot is connected to a specific index in your system
- Bots can be managed through REST API endpoints
- Support for webhook-based message handling

## Quick Start

### 1. Create a Telegram Bot

First, create a bot with BotFather on Telegram:
1. Message `@BotFather` on Telegram
2. Send `/newbot`
3. Follow the instructions to get your bot token

### 2. Deploy Your Bot

Use the API to create and deploy your bot:

```bash
POST /api/v1/telegram-bots/
{
    "bot_token": "YOUR_BOT_TOKEN",
    "bot_name": "My RAG Bot",
    "index_name": "your_index_name",
    "webhook_url": "https://yourdomain.com/api/v1/webhook/telegram/BOT_ID",
    "description": "A bot that answers questions about my documents"
}
```

### 3. Set Up Webhook (Optional)

If you want to use webhooks instead of polling:

```bash
POST /api/v1/telegram-bots/{bot_id}/set-webhook
{
    "webhook_url": "https://yourdomain.com/api/v1/webhook/telegram/{bot_id}"
}
```

## API Endpoints

### Bot Management

#### Create Bot
```http
POST /api/v1/telegram-bots/
Content-Type: application/json
Authorization: Bearer YOUR_TOKEN

{
    "bot_token": "string",
    "bot_name": "string",
    "index_name": "string",
    "webhook_url": "string (optional)",
    "description": "string (optional)"
}
```

#### List Bots
```http
GET /api/v1/telegram-bots/
Authorization: Bearer YOUR_TOKEN
```

#### Get Bot Details
```http
GET /api/v1/telegram-bots/{bot_id}
Authorization: Bearer YOUR_TOKEN
```

#### Update Bot
```http
PUT /api/v1/telegram-bots/{bot_id}
Content-Type: application/json
Authorization: Bearer YOUR_TOKEN

{
    "bot_name": "string (optional)",
    "index_name": "string (optional)",
    "webhook_url": "string (optional)",
    "description": "string (optional)",
    "is_active": "boolean (optional)"
}
```

#### Delete Bot
```http
DELETE /api/v1/telegram-bots/{bot_id}
Authorization: Bearer YOUR_TOKEN
```

#### Get Bot Statistics
```http
GET /api/v1/telegram-bots/{bot_id}/stats
Authorization: Bearer YOUR_TOKEN
```

### Webhook Management

#### Set Webhook
```http
POST /api/v1/telegram-bots/{bot_id}/set-webhook
Content-Type: application/json
Authorization: Bearer YOUR_TOKEN

{
    "webhook_url": "https://yourdomain.com/api/v1/webhook/telegram/{bot_id}"
}
```

#### Remove Webhook
```http
DELETE /api/v1/telegram-bots/{bot_id}/webhook
Authorization: Bearer YOUR_TOKEN
```

### Webhook Endpoints

#### Telegram Webhook Handler
```http
POST /api/v1/webhook/telegram/{bot_id}
Content-Type: application/json

{
    "update_id": 123456789,
    "message": {
        "message_id": 1,
        "from": {...},
        "chat": {...},
        "date": 1234567890,
        "text": "Hello, bot!"
    }
}
```

## How It Works

### Message Processing Flow

1. **User sends message** to your Telegram bot
2. **Webhook receives** the message (or polling retrieves it)
3. **Bot service processes** the message and extracts the text
4. **RAG service generates** response using your index
5. **Bot sends response** back to the user
6. **Sources are included** if available

### Integration with RAG System

The bot integrates seamlessly with your existing RAG system:
- Uses the same `rag_service.generate_response()` method
- Supports all your existing indexes
- Maintains user context and authentication
- Provides source citations when available

### Database Storage

Bot configurations are stored in MongoDB:
- `telegram_bots` collection stores bot metadata
- User ownership is enforced
- Statistics are tracked (message count, active users, etc.)

## Configuration

### Environment Variables

No additional environment variables are required. The system uses your existing:
- MongoDB connection
- OpenAI API key
- Authentication system

### Bot Token Security

- Bot tokens are stored securely in the database
- Access is restricted to bot owners
- Tokens are not exposed in API responses

## Usage Examples

### Example 1: Basic Bot Creation

```python
import requests

# Create a bot
response = requests.post(
    "https://your-api.com/api/v1/telegram-bots/",
    headers={"Authorization": "Bearer YOUR_TOKEN"},
    json={
        "bot_token": "1234567890:ABCdefGHIjklMNOpqrsTUVwxyz",
        "bot_name": "Document Assistant",
        "index_name": "my_documents",
        "description": "Answers questions about company documents"
    }
)

bot = response.json()
print(f"Bot created: {bot['bot_username']}")
```

### Example 2: Setting Up Webhook

```python
# Set webhook for the bot
webhook_url = f"https://your-api.com/api/v1/webhook/telegram/{bot['bot_id']}"

response = requests.post(
    f"https://your-api.com/api/v1/telegram-bots/{bot['bot_id']}/set-webhook",
    headers={"Authorization": "Bearer YOUR_TOKEN"},
    json={"webhook_url": webhook_url}
)

print("Webhook set successfully")
```

### Example 3: Getting Bot Statistics

```python
# Get bot statistics
response = requests.get(
    f"https://your-api.com/api/v1/telegram-bots/{bot_id}/stats",
    headers={"Authorization": "Bearer YOUR_TOKEN"}
)

stats = response.json()
print(f"Total messages: {stats['total_messages']}")
print(f"Active users: {stats['active_users']}")
```

## Error Handling

The system includes comprehensive error handling:
- Invalid bot tokens are rejected
- User ownership is verified for all operations
- Webhook errors are logged and handled gracefully
- RAG errors are caught and user-friendly messages are sent

## Security Considerations

1. **Authentication**: All API endpoints require valid authentication
2. **Authorization**: Users can only manage their own bots
3. **Token Security**: Bot tokens are stored securely and not exposed
4. **Webhook Security**: Consider implementing webhook signature verification for production

## Troubleshooting

### Common Issues

1. **Bot not responding**: Check if the bot is active and webhook is set correctly
2. **Invalid token error**: Verify the bot token with BotFather
3. **Webhook not working**: Ensure your server is accessible and SSL is configured
4. **RAG errors**: Check if the index exists and has documents

### Debug Mode

Enable debug logging to see detailed information:
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

## Production Deployment

For production deployment:

1. **Use HTTPS**: Webhooks require HTTPS
2. **Set up monitoring**: Monitor bot performance and error rates
3. **Rate limiting**: Consider implementing rate limiting for webhook endpoints
4. **Backup**: Regular backups of bot configurations
5. **Scaling**: Consider load balancing for high-traffic bots

## Support

For issues or questions:
1. Check the API documentation at `/docs`
2. Review the logs for error messages
3. Verify your bot token and webhook configuration
4. Ensure your RAG system is working correctly
