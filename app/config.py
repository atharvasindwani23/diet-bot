from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    twilio_account_sid: str
    twilio_auth_token: str
    twilio_whatsapp_number: str = "whatsapp:+14155238886"

    openai_api_key: str

    supabase_url: str
    supabase_key: str

    resend_api_key: str

    user_phone: str
    user_email: str
    user_name: str = "Atharva"
    user_timezone: str = "America/Los_Angeles"
    daily_calorie_target: int = 2200
    step_goal: int = 10000

    class Config:
        env_file = ".env"


settings = Settings()
