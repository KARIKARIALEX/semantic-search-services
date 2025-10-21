#!/usr/bin/env python3
"""Quick script to set up webhook for Telegram bots using API calls."""

import requests
import json
import sys

def setup_webhook_via_api(bot_id: str, base_url: str = "http://localhost:8000", auth_token: str = None):
    """Set up webhook for a bot using the API."""
    
    if not auth_token:
        print("ERROR Error: Auth token required")
        print("Usage: python quick_webhook_setup.py <bot_id> <auth_token> [base_url]")
        return False
    
    # Auto-setup webhook endpoint
    url = f"{base_url}/api/v1/telegram-bots/{bot_id}/auto-setup-webhook"
    headers = {
        "Authorization": f"Bearer {auth_token}",
        "Content-Type": "application/json"
    }
    
    try:
        print(f"Setting up webhook for bot {bot_id}...")
        print(f"API URL: {url}")
        
        response = requests.post(url, headers=headers)
        
        if response.status_code == 200:
            result = response.json()
            print(f"SUCCESS Success!")
            print(f"Webhook URL: {result.get('webhook_url', 'Not set')}")
            print(f"Message: {result.get('message', '')}")
            return True
        else:
            print(f"ERROR: {response.status_code}")
            print(f"Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"ERROR: {e}")
        return False

def list_bots(base_url: str = "http://localhost:8000", auth_token: str = None):
    """List all bots."""
    
    if not auth_token:
        print("ERROR Error: Auth token required")
        return
    
    url = f"{base_url}/api/v1/telegram-bots/"
    headers = {
        "Authorization": f"Bearer {auth_token}",
        "Content-Type": "application/json"
    }
    
    try:
        print(f"Listing bots...")
        print(f"API URL: {url}")
        
        response = requests.get(url, headers=headers)
        
        if response.status_code == 200:
            bots = response.json()
            print(f"SUCCESS Found {len(bots)} bot(s):")
            for bot in bots:
                print(f"  - {bot['bot_name']} (ID: {bot['bot_id']})")
                print(f"    Username: @{bot['bot_username']}")
                print(f"    Webhook: {bot.get('webhook_url', 'Not set')}")
                print()
        else:
            print(f"ERROR Error: {response.status_code}")
            print(f"Response: {response.text}")
            
    except Exception as e:
        print(f"ERROR Error: {e}")

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage:")
        print("  List bots:     python quick_webhook_setup.py list <auth_token> [base_url]")
        print("  Setup webhook: python quick_webhook_setup.py <bot_id> <auth_token> [base_url]")
        print()
        print("Examples:")
        print("  python quick_webhook_setup.py list YOUR_TOKEN")
        print("  python quick_webhook_setup.py 8257961894 YOUR_TOKEN")
        print("  python quick_webhook_setup.py 8257961894 YOUR_TOKEN https://your-app.com")
        sys.exit(1)
    
    command = sys.argv[1]
    auth_token = sys.argv[2]
    base_url = sys.argv[3] if len(sys.argv) > 3 else "http://localhost:8000"
    
    if command == "list":
        list_bots(base_url, auth_token)
    else:
        bot_id = command
        setup_webhook_via_api(bot_id, base_url, auth_token)
