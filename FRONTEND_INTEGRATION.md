# Telegram Bot Integration Guide for Frontend

## 🎯 **Overview**
The backend now supports automatic Telegram bot creation and management with RAG (Retrieval-Augmented Generation) capabilities. Users can create bots that respond to messages using their uploaded documents.

## 🔗 **API Endpoints**

### **1. Create Telegram Bot**
```http
POST /api/v1/telegram-bots/
Authorization: Bearer {token}
Content-Type: application/json

{
  "bot_token": "1234567890:ABCdefGHIjklMNOpqrsTUVwxyz",
  "bot_name": "My Assistant Bot",
  "index_name": "my_documents",
  "webhook_url": "https://your-app.com/webhook", // Optional - auto-detected if not provided
  "description": "Bot that helps with my documents" // Optional
}
```

**Response:**
```json
{
  "bot_id": "1234567890",
  "bot_name": "My Assistant Bot",
  "bot_username": "my_assistant_bot",
  "index_name": "my_documents",
  "is_active": true,
  "created_at": "2025-10-21T10:00:00Z",
  "webhook_url": "https://your-app.com/api/v1/telegram-bots/1234567890/webhook",
  "description": "Bot that helps with my documents"
}
```

### **2. List User's Bots**
```http
GET /api/v1/telegram-bots/
Authorization: Bearer {token}
```

**Response:**
```json
[
  {
    "bot_id": "1234567890",
    "bot_name": "My Assistant Bot",
    "bot_username": "my_assistant_bot",
    "index_name": "my_documents",
    "is_active": true,
    "created_at": "2025-10-21T10:00:00Z",
    "webhook_url": "https://your-app.com/api/v1/telegram-bots/1234567890/webhook",
    "description": "Bot that helps with my documents"
  }
]
```

### **3. Get Bot Details**
```http
GET /api/v1/telegram-bots/{bot_id}
Authorization: Bearer {token}
```

### **4. Update Bot**
```http
PUT /api/v1/telegram-bots/{bot_id}
Authorization: Bearer {token}
Content-Type: application/json

{
  "bot_name": "Updated Bot Name",
  "description": "Updated description",
  "webhook_url": "https://new-webhook-url.com"
}
```

### **5. Delete Bot**
```http
DELETE /api/v1/telegram-bots/{bot_id}
Authorization: Bearer {token}
```

### **6. Auto-Setup Webhook**
```http
POST /api/v1/telegram-bots/{bot_id}/auto-setup-webhook
Authorization: Bearer {token}
```

**Response:**
```json
{
  "message": "Webhook auto-setup successful",
  "webhook_url": "https://your-app.com/api/v1/telegram-bots/1234567890/webhook",
  "bot_id": "1234567890"
}
```

### **7. Get Bot Statistics**
```http
GET /api/v1/telegram-bots/{bot_id}/stats
Authorization: Bearer {token}
```

**Response:**
```json
{
  "bot_id": "1234567890",
  "total_messages": 42,
  "active_users": 5,
  "last_activity": "2025-10-21T10:30:00Z",
  "created_at": "2025-10-21T10:00:00Z"
}
```

## 🎨 **Frontend UI Components Needed**

### **1. Bot Creation Form**
```typescript
interface BotCreateForm {
  bot_token: string;        // Required - from @BotFather
  bot_name: string;         // Required - display name
  index_name: string;       // Required - must exist
  webhook_url?: string;     // Optional - auto-detected
  description?: string;      // Optional
}
```

**Form Fields:**
- **Bot Token**: Text input (required) - Get from @BotFather on Telegram
- **Bot Name**: Text input (required) - Display name for the bot
- **Index**: Dropdown (required) - Select from user's existing indexes
- **Description**: Textarea (optional) - Bot description
- **Webhook URL**: Text input (optional) - Leave empty for auto-detection

### **2. Bot Management Dashboard**
```typescript
interface BotCard {
  bot_id: string;
  bot_name: string;
  bot_username: string;
  index_name: string;
  is_active: boolean;
  webhook_url?: string;
  created_at: string;
  description?: string;
}
```

**Features:**
- List all user's bots
- Show bot status (active/inactive)
- Display webhook status
- Quick actions: Edit, Delete, View Stats
- Test bot link (opens Telegram)

### **3. Bot Statistics Component**
```typescript
interface BotStats {
  total_messages: number;
  active_users: number;
  last_activity?: string;
  created_at: string;
}
```

## 🔧 **Implementation Notes**

### **Bot Token Requirements**
- Users must get bot tokens from @BotFather on Telegram
- Tokens format: `{bot_id}:{token_string}`
- Frontend should validate token format

### **Index Requirements**
- Bot must be linked to an existing index
- Index must have documents uploaded
- Frontend should show available indexes in dropdown

### **Webhook Auto-Detection**
- If no webhook URL provided, system auto-detects
- Works with: Google Cloud Run, Heroku, Railway, Render, Fly.io, ngrok
- Frontend can show "Auto-detecting webhook..." status

### **Error Handling**
```typescript
// Common error responses
{
  "error": "Invalid bot token",
  "detail": "Bot token is invalid or expired"
}

{
  "error": "Index not found", 
  "detail": "The specified index does not exist"
}

{
  "error": "Webhook setup failed",
  "detail": "Could not set up webhook URL"
}
```

## 🎯 **User Flow**

### **Creating a Bot:**
1. User goes to "Create Bot" page
2. Fills out form (token, name, index)
3. Clicks "Create Bot"
4. System creates bot and auto-sets webhook
5. User gets bot link to test on Telegram

### **Managing Bots:**
1. User sees list of their bots
2. Can view bot details, stats, and settings
3. Can edit bot name/description
4. Can delete bots
5. Can manually set webhook if needed

### **Testing Bots:**
1. User clicks "Test Bot" button
2. Opens Telegram with bot username
3. User sends message to bot
4. Bot responds using RAG from their documents

## 📱 **Telegram Bot Features**

### **Bot Capabilities:**
- Responds to text messages
- Uses RAG to answer questions from uploaded documents
- Shows source documents for answers
- Handles multiple users
- Tracks usage statistics

### **Bot Commands:**
- `/start` - Welcome message
- `/help` - Help information
- Any text message - RAG-powered response

## 🚀 **Quick Start for Frontend**

1. **Add bot management to navigation**
2. **Create bot creation form**
3. **Add bot list/dashboard**
4. **Implement bot statistics**
5. **Add error handling for all bot operations**

## 🔗 **Useful Links**

- **Get Bot Token**: Message @BotFather on Telegram
- **Telegram Bot API**: https://core.telegram.org/bots/api
- **Test Bot**: Use bot username (e.g., @your_bot_username)

## ⚠️ **Important Notes**

- Bots require valid webhook URLs to receive messages
- Webhook URLs must be publicly accessible
- Bot tokens are sensitive - handle securely
- Users can only manage their own bots
- Bots are linked to specific document indexes




