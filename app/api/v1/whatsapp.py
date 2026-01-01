"""WhatsApp messaging endpoints."""

from fastapi import APIRouter, Depends, HTTPException

from app.core.dependencies import require_auth
from app.models.models import WhatsAppTemplateMessageRequest, WhatsAppTemplateMessageResponse
from app.services.whatsapp import whatsapp_service


router = APIRouter(prefix="/whatsapp", tags=["WhatsApp"])


@router.post("/send-template", response_model=WhatsAppTemplateMessageResponse)
async def send_whatsapp_template_message(
    body: WhatsAppTemplateMessageRequest,
    current_user: dict = Depends(require_auth()),
):
    """
    Send a WhatsApp template message using Meta's Graph API.

    Uses the same schema as the official cURL example:
    - messaging_product: \"whatsapp\"
    - to: destination phone number in international format
    - type: \"template\"
    - template: { name, language.code }
    """
    try:
        if not current_user or "id" not in current_user:
            raise HTTPException(status_code=401, detail="Invalid user data: user ID not found")

        api_response = await whatsapp_service.send_template_message(
            to=body.to,
            template_name=body.template_name,
            language_code=body.language_code,
            messaging_product=body.messaging_product,
        )

        return WhatsAppTemplateMessageResponse(
            success=True,
            to=body.to,
            template_name=body.template_name,
            raw_response=api_response,
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to send WhatsApp message: {str(e)}")




