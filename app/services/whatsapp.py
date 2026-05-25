from twilio.rest import Client

from app.config import settings

twilio_client = Client(settings.twilio_account_sid, settings.twilio_auth_token)


def send_message(body: str) -> str:
    message = twilio_client.messages.create(
        from_=settings.twilio_whatsapp_number,
        to=settings.user_phone,
        body=body,
    )
    return message.sid
