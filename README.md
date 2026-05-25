# Diet Accountability Bot

WhatsApp-based diet tracking and accountability bot that checks in throughout the day, logs meals, estimates calories, validates step screenshots, and sends a daily email summary.

## Setup

### 1. Install dependencies

```bash
pip install -e .
```

### 2. Create Supabase project

1. Go to [supabase.com](https://supabase.com) and create a new project.
2. Open the SQL Editor and run `scripts/setup_supabase.sql` to create tables.
3. Copy your project URL and anon key.

### 3. Set up Twilio WhatsApp Sandbox

1. Sign up at [twilio.com](https://twilio.com).
2. Go to Messaging > Try it out > Send a WhatsApp message.
3. Follow the instructions to join the sandbox.
4. Set your webhook URL to `https://your-domain.com/webhook/whatsapp` (POST).

### 4. Get API keys

- **OpenAI**: [platform.openai.com](https://platform.openai.com)
- **Resend**: [resend.com](https://resend.com)

### 5. Configure environment

```bash
cp .env.example .env
# Edit .env with your credentials
```

### 6. Run the bot

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

For local development with a public URL (for Twilio webhooks):

```bash
ngrok http 8000
```

Then update your Twilio webhook URL to the ngrok URL + `/webhook/whatsapp`.

## Architecture

```
app/
├── main.py              # FastAPI app + scheduler startup
├── config.py            # Environment config via pydantic-settings
├── database.py          # Supabase database operations
├── routers/
│   └── webhook.py       # Twilio WhatsApp webhook endpoint
├── services/
│   ├── ai.py            # OpenAI meal parsing, vision, advice generation
│   ├── email.py         # Resend daily summary email
│   ├── handler.py       # Message routing and business logic
│   ├── scheduler.py     # APScheduler check-in jobs
│   └── whatsapp.py      # Twilio message sending
└── prompts/
    └── meal_parser.py   # LLM prompt templates
```

## Commands

| Command | Description |
|---------|-------------|
| `summary` / `calories` | Today's calorie total with breakdown |
| `steps` | Today's step count (verified/unverified) |
| `goals` | Show calorie and step targets |
| `set calories 2200` | Update calorie target |
| `set steps 10000` | Update step goal |
| `pause` | Pause reminders for the day |
| `resume` | Resume reminders |
| `help` | Show available commands |

## Daily Schedule

| Time | Check-in |
|------|----------|
| 9:00 AM | Breakfast |
| 12:30 PM | Lunch |
| 3:30 PM | Snack |
| 6:30 PM | Steps (screenshot) |
| 8:30 PM | Dinner |
| 10:00 PM | Daily summary email |
