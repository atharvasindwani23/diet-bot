from typing import Optional

from fastapi import APIRouter, Form, Response

from app.services.handler import handle_incoming_message
from app.services.whatsapp import send_message

router = APIRouter()


@router.post("/webhook/whatsapp")
async def whatsapp_webhook(
    Body: str = Form(""),
    NumMedia: int = Form(0),
    MediaUrl0: Optional[str] = Form(None),
    From: str = Form(""),
) -> Response:
    media_url = MediaUrl0 if NumMedia > 0 else None
    response_text = handle_incoming_message(body=Body, media_url=media_url, num_media=NumMedia)
    send_message(response_text)
    return Response(content="", media_type="text/xml")
