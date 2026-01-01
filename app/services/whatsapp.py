"""WhatsApp Messaging service using Meta Graph API."""

from typing import Any, Dict, Optional

import httpx

from app.core.config import settings


class WhatsAppService:
    """Service for sending WhatsApp messages via Meta's Graph API."""

    def __init__(self) -> None:
        # Base URL like: https://graph.facebook.com/v22.0/{phone_number_id}/messages
        self.api_version = settings.whatsapp_api_version
        self.phone_number_id = settings.whatsapp_phone_number_id
        self.access_token = settings.whatsapp_access_token

    def _get_endpoint(self) -> str:
        if not self.phone_number_id:
            raise ValueError("WhatsApp phone number ID is not configured")
        return f"https://graph.facebook.com/{self.api_version}/{self.phone_number_id}/messages"

    def _get_headers(self) -> Dict[str, str]:
        if not self.access_token:
            raise ValueError("WhatsApp access token is not configured")
        return {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json",
        }

    async def send_template_message(
        self,
        to: str,
        template_name: str,
        language_code: str = "en_US",
        messaging_product: str = "whatsapp",
    ) -> Dict[str, Any]:
        """
        Send a WhatsApp template message.

        Mirrors the cURL schema:

        curl -X POST https://graph.facebook.com/v22.0/{PHONE_NUMBER_ID}/messages \\
          -H 'Authorization: Bearer <ACCESS_TOKEN>' \\
          -H 'Content-Type: application/json' \\
          -d '{
                "messaging_product": "whatsapp",
                "to": "<PHONE>",
                "type": "template",
                "template": {
                  "name": "<TEMPLATE_NAME>",
                  "language": { "code": "en_US" }
                }
              }'
        """
        payload: Dict[str, Any] = {
            "messaging_product": messaging_product,
            "to": to,
            "type": "template",
            "template": {
                "name": template_name,
                "language": {"code": language_code},
            },
        }

        url = self._get_endpoint()
        headers = self._get_headers()

        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(url, headers=headers, json=payload)

        if response.status_code >= 400:
            try:
                error_body = response.json()
            except Exception:  # pragma: no cover - defensive
                error_body = {"raw": response.text}
            raise Exception(
                f"WhatsApp API error ({response.status_code}): {error_body}"
            )

        return response.json()


# Global service instance
whatsapp_service = WhatsAppService()




