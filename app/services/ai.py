import json
from datetime import datetime, timezone
from typing import Optional

from openai import OpenAI

from app.config import settings
from app.prompts.meal_parser import (
    MEAL_PARSER_SYSTEM,
    MEAL_PARSER_USER,
    STEP_SCREENSHOT_SYSTEM,
    STEP_SCREENSHOT_USER,
)

client = OpenAI(api_key=settings.openai_api_key)


def parse_meal(meal_text: str, meal_type_hint: Optional[str] = None) -> dict:
    now = datetime.now(timezone.utc)
    time_context = f"{now.strftime('%I:%M %p')} UTC"
    if meal_type_hint:
        time_context += f" (expected meal type: {meal_type_hint})"

    response = client.chat.completions.create(
        model="gpt-4o",
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": MEAL_PARSER_SYSTEM},
            {"role": "user", "content": MEAL_PARSER_USER.format(
                time_context=time_context, meal_text=meal_text
            )},
        ],
        temperature=0.3,
    )
    return json.loads(response.choices[0].message.content)


def analyze_step_screenshot(image_url: str) -> dict:
    today = datetime.now(timezone.utc).strftime("%B %d, %Y")

    response = client.chat.completions.create(
        model="gpt-4o",
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": STEP_SCREENSHOT_SYSTEM},
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": STEP_SCREENSHOT_USER.format(today=today)},
                    {"type": "image_url", "image_url": {"url": image_url}},
                ],
            },
        ],
        temperature=0.1,
    )
    return json.loads(response.choices[0].message.content)


def generate_meal_response(meal_data: dict, calories_today: int, target: int) -> str:
    remaining = target - calories_today
    prompt = f"""You are a diet accountability bot. Be conversational, direct, slightly pushy but not cruel.
The user just logged a meal. Give a short response (2-3 sentences max) that:
1. Confirms what was logged and the calorie estimate
2. Shows running daily total
3. Gives a brief tip about what to do next

Meal data: {json.dumps(meal_data)}
Calories so far today: {calories_today}
Daily target: {target}
Remaining budget: {remaining}

Keep it casual and direct. No bullet points. No headers."""

    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.7,
        max_tokens=200,
    )
    return response.choices[0].message.content


def generate_diet_advice(question: str, context: dict) -> str:
    prompt = f"""You are a diet accountability bot on WhatsApp. Be conversational, direct, practical.
The user asked a diet/nutrition question. Answer using their current day's data.

User question: "{question}"

Today's context:
- Calories so far: {context.get('calories_today', 0)}
- Daily target: {context.get('target', 2200)}
- Meals logged: {json.dumps(context.get('meals', []))}
- Verified steps: {context.get('verified_steps', 'none yet')}
- Step goal: {context.get('step_goal', 10000)}

Rules:
- Keep response under 3 sentences.
- Be specific and actionable.
- Reference their actual data.
- Don't give medical advice.
- Frame calorie counts as estimates.
- Be slightly pushy about accountability."""

    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.7,
        max_tokens=250,
    )
    return response.choices[0].message.content


def generate_daily_summary(meals: list, steps: dict, checkins: list, target: int, step_goal: int) -> str:
    total_cal = sum(m.get("estimated_calories", 0) for m in meals)
    missed = sum(1 for c in checkins if c.get("status") == "missed")
    verified = steps.get("verified_steps")

    prompt = f"""Generate a daily diet summary email body. Be conversational but informative.

Date: {datetime.now(timezone.utc).strftime('%B %d, %Y')}

Meals logged:
{json.dumps(meals, indent=2)}

Total estimated calories: {total_cal}
Calorie target: {target}

Verified steps: {verified or 'None submitted'}
Step goal: {step_goal}

Missed check-ins: {missed}
Total check-ins sent: {len(checkins)}

Write a summary that includes:
1. Overall calorie assessment
2. Best and worst meal choices
3. Step progress
4. Missed check-ins mention (if any)
5. Tomorrow's recommendation (specific breakfast/lunch/dinner suggestion)

Keep it under 200 words. Be direct and practical. Don't use bullet points excessively."""

    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.7,
        max_tokens=400,
    )
    return response.choices[0].message.content


def classify_message(message: str) -> str:
    prompt = f"""Classify this WhatsApp message into exactly one category.

Message: "{message}"

Categories:
- meal_log: User is describing food they ate
- step_screenshot: User mentions sending steps (image handled separately)
- typed_steps: User is reporting a step count as text (e.g. "I did 8000 steps")
- diet_question: User is asking a nutrition/diet/food question
- command: User is giving a command (summary, calories, steps, pause, resume, goals, set, help)
- clarification: User is answering a follow-up question about a previous meal
- unknown: Doesn't fit any category

Return ONLY the category name, nothing else."""

    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.1,
        max_tokens=20,
    )
    return response.choices[0].message.content.strip().lower()
