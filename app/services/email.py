import resend

from app.config import settings

resend.api_key = settings.resend_api_key


def send_daily_summary_email(subject: str, html_body: str) -> dict:
    params = {
        "from": "Diet Bot <onboarding@resend.dev>",
        "to": [settings.user_email],
        "subject": subject,
        "html": html_body,
    }
    response = resend.Emails.send(params)
    return response
