#!/usr/bin/env python3
"""
Test script for Telegram bot integration.
This script demonstrates how to use the Telegram bot API endpoints.
"""

import asyncio
import httpx
import json
from typing import Dict, Any

# Configuration
API_BASE_URL = "http://localhost:8000/api/v1"
AUTH_TOKEN = "your_auth_token_here"  # Replace with actual token
BOT_TOKEN = "your_bot_token_here"    # Replace with actual bot token from BotFather
INDEX_NAME = "your_index_name"       # Replace with actual index name

class TelegramBotTester:
    """Test client for Telegram bot API."""
    
    def __init__(self, base_url: str, auth_token: str):
        self.base_url = base_url
        self.headers = {
            "Authorization": f"Bearer {auth_token}",
            "Content-Type": "application/json"
        }
    
    async def create_bot(self, bot_token: str, bot_name: str, index_name: str) -> Dict[str, Any]:
        """Create a new Telegram bot."""
        url = f"{self.base_url}/telegram-bots/"
        data = {
            "bot_token": bot_token,
            "bot_name": bot_name,
            "index_name": index_name,
            "description": f"Test bot for {index_name} index"
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(url, headers=self.headers, json=data)
            response.raise_for_status()
            return response.json()
    
    async def list_bots(self) -> list:
        """List all bots."""
        url = f"{self.base_url}/telegram-bots/"
        
        async with httpx.AsyncClient() as client:
            response = await client.get(url, headers=self.headers)
            response.raise_for_status()
            return response.json()
    
    async def get_bot(self, bot_id: str) -> Dict[str, Any]:
        """Get bot details."""
        url = f"{self.base_url}/telegram-bots/{bot_id}"
        
        async with httpx.AsyncClient() as client:
            response = await client.get(url, headers=self.headers)
            response.raise_for_status()
            return response.json()
    
    async def set_webhook(self, bot_id: str, webhook_url: str) -> Dict[str, Any]:
        """Set webhook for bot."""
        url = f"{self.base_url}/telegram-bots/{bot_id}/set-webhook"
        data = {"webhook_url": webhook_url}
        
        async with httpx.AsyncClient() as client:
            response = await client.post(url, headers=self.headers, json=data)
            response.raise_for_status()
            return response.json()
    
    async def get_bot_stats(self, bot_id: str) -> Dict[str, Any]:
        """Get bot statistics."""
        url = f"{self.base_url}/telegram-bots/{bot_id}/stats"
        
        async with httpx.AsyncClient() as client:
            response = await client.get(url, headers=self.headers)
            response.raise_for_status()
            return response.json()
    
    async def delete_bot(self, bot_id: str) -> Dict[str, Any]:
        """Delete a bot."""
        url = f"{self.base_url}/telegram-bots/{bot_id}"
        
        async with httpx.AsyncClient() as client:
            response = await client.delete(url, headers=self.headers)
            response.raise_for_status()
            return response.json()


async def main():
    """Main test function."""
    print("🤖 Telegram Bot Integration Test")
    print("=" * 40)
    
    # Initialize tester
    tester = TelegramBotTester(API_BASE_URL, AUTH_TOKEN)
    
    try:
        # Test 1: Create a bot
        print("\n1. Creating Telegram bot...")
        bot = await tester.create_bot(
            bot_token=BOT_TOKEN,
            bot_name="Test RAG Bot",
            index_name=INDEX_NAME
        )
        print(f"✅ Bot created successfully!")
        print(f"   Bot ID: {bot['bot_id']}")
        print(f"   Bot Username: @{bot['bot_username']}")
        print(f"   Index: {bot['index_name']}")
        
        # Test 2: List bots
        print("\n2. Listing all bots...")
        bots = await tester.list_bots()
        print(f"✅ Found {len(bots)} bot(s)")
        for bot_info in bots:
            print(f"   - {bot_info['bot_name']} (@{bot_info['bot_username']})")
        
        # Test 3: Get bot details
        print(f"\n3. Getting bot details for {bot['bot_id']}...")
        bot_details = await tester.get_bot(bot['bot_id'])
        print(f"✅ Bot details retrieved")
        print(f"   Name: {bot_details['bot_name']}")
        print(f"   Active: {bot_details['is_active']}")
        print(f"   Created: {bot_details['created_at']}")
        
        # Test 4: Set webhook (optional)
        webhook_url = f"https://yourdomain.com/api/v1/webhook/telegram/{bot['bot_id']}"
        print(f"\n4. Setting webhook...")
        print(f"   Webhook URL: {webhook_url}")
        print("   (Skipping webhook test - requires HTTPS domain)")
        
        # Test 5: Get bot stats
        print(f"\n5. Getting bot statistics...")
        stats = await tester.get_bot_stats(bot['bot_id'])
        print(f"✅ Bot statistics retrieved")
        print(f"   Total messages: {stats['total_messages']}")
        print(f"   Active users: {stats['active_users']}")
        print(f"   Last activity: {stats['last_activity'] or 'Never'}")
        
        # Test 6: Clean up (optional)
        print(f"\n6. Cleanup...")
        print("   (Skipping bot deletion - keep for testing)")
        # Uncomment to delete the bot:
        # await tester.delete_bot(bot['bot_id'])
        # print("✅ Bot deleted successfully")
        
        print("\n🎉 All tests completed successfully!")
        print("\nNext steps:")
        print("1. Start your bot on Telegram by messaging @YourBotUsername")
        print("2. Send a message to test the RAG integration")
        print("3. Check the webhook endpoint if you set one up")
        
    except httpx.HTTPStatusError as e:
        print(f"❌ HTTP Error: {e.response.status_code}")
        print(f"   Response: {e.response.text}")
    except Exception as e:
        print(f"❌ Error: {e}")


if __name__ == "__main__":
    print("⚠️  Before running this test:")
    print("1. Update AUTH_TOKEN with your actual authentication token")
    print("2. Update BOT_TOKEN with a bot token from @BotFather")
    print("3. Update INDEX_NAME with an existing index in your system")
    print("4. Make sure your API server is running on localhost:8000")
    print()
    
    # Uncomment to run the test:
    # asyncio.run(main())
    
    print("To run the test, uncomment the last line in this script.")
