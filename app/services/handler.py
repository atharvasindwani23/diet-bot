import re
from typing import Optional

from app.config import settings
from app.database import (
    get_calories_today,
    get_checkins_today,
    get_meals_today,
    get_steps_today,
    log_meal,
    log_steps,
    update_checkin_responded,
)
from app.services.ai import (
    analyze_step_screenshot,
    classify_message,
    generate_diet_advice,
    generate_meal_response,
    parse_meal,
)
from app.services.whatsapp import send_message


COMMAND_KEYWORDS = {"summary", "calories", "steps", "goals", "pause", "resume", "help"}


def handle_incoming_message(body: str, media_url: Optional[str] = None, num_media: int = 0) -> str:
    if num_media > 0 and media_url:
        return handle_step_screenshot(media_url)

    stripped = body.strip().lower()

    if stripped in COMMAND_KEYWORDS or stripped.startswith("set "):
        return handle_command(body)

    category = classify_message(body)

    if category in ("meal_log", "clarification"):
        return handle_meal_log(body)
    elif category == "typed_steps":
        return handle_typed_steps(body)
    elif category == "diet_question":
        return handle_diet_question(body)
    elif category == "command":
        return handle_command(body)
    else:
        return handle_diet_question(body)


def handle_meal_log(text: str, meal_type_hint: Optional[str] = None) -> str:
    meal_data = parse_meal(text, meal_type_hint)

    if meal_data.get("needs_clarification"):
        return meal_data["clarification_question"]

    log_meal(
        meal_type=meal_data.get("meal_type", "unknown"),
        raw_text=text,
        parsed_items=meal_data.get("items", []),
        estimated_calories=meal_data.get("total_calories", 0),
        calorie_range_low=meal_data.get("calorie_range_low"),
        calorie_range_high=meal_data.get("calorie_range_high"),
        confidence=meal_data.get("confidence", "medium"),
    )

    calories_today = get_calories_today()
    response = generate_meal_response(meal_data, calories_today, settings.daily_calorie_target)

    update_checkin_responded(meal_data.get("meal_type", "unknown"))

    return response


def handle_step_screenshot(media_url: str) -> str:
    result = analyze_step_screenshot(media_url)

    if not result.get("valid"):
        reason = result.get("reason", "Could not read the screenshot.")
        return f"Couldn't verify that screenshot. {reason} Send a clearer one."

    steps = result["steps"]
    log_steps(steps=steps, verified=True, source="screenshot", screenshot_url=media_url)
    update_checkin_responded("steps")

    remaining = settings.step_goal - steps
    if remaining <= 0:
        return f"Verified: {steps:,} steps. You hit your {settings.step_goal:,} goal. Nice work."
    return f"Verified: {steps:,} steps. You need {remaining:,} more to hit {settings.step_goal:,}."


def handle_typed_steps(text: str) -> str:
    numbers = re.findall(r"[\d,]+", text)
    if not numbers:
        return "I couldn't find a step count in that. Send a screenshot instead."

    steps = int(numbers[0].replace(",", ""))
    log_steps(steps=steps, verified=False, source="text")

    return (
        f"I'll store {steps:,} as unverified, but it won't count in the official summary "
        "until you send a screenshot."
    )


def handle_diet_question(question: str) -> str:
    meals = get_meals_today()
    steps = get_steps_today()
    context = {
        "calories_today": get_calories_today(),
        "target": settings.daily_calorie_target,
        "meals": [{"meal_type": m.get("meal_type"), "calories": m.get("estimated_calories")} for m in meals],
        "verified_steps": steps.get("verified_steps"),
        "step_goal": settings.step_goal,
    }
    return generate_diet_advice(question, context)


def handle_command(text: str) -> str:
    cmd = text.strip().lower()

    if cmd == "summary" or cmd == "calories":
        calories = get_calories_today()
        remaining = settings.daily_calorie_target - calories
        meals = get_meals_today()
        breakdown = "\n".join(
            f"- {m.get('meal_type', '?')}: ~{m.get('estimated_calories', 0)} cal"
            for m in meals
        )
        if not breakdown:
            breakdown = "No meals logged yet."
        return (
            f"Calories today: {calories:,} / {settings.daily_calorie_target:,}\n"
            f"Remaining: {remaining:,}\n\n{breakdown}"
        )

    if cmd == "steps":
        steps = get_steps_today()
        v = steps.get("verified_steps")
        u = steps.get("unverified_steps")
        parts = []
        if v is not None:
            parts.append(f"Verified: {v:,}")
        if u is not None:
            parts.append(f"Unverified: {u:,}")
        if not parts:
            return "No steps logged today. Send a screenshot."
        return " | ".join(parts) + f"\nGoal: {settings.step_goal:,}"

    if cmd == "goals":
        return (
            f"Calorie target: {settings.daily_calorie_target:,}\n"
            f"Step goal: {settings.step_goal:,}"
        )

    if cmd.startswith("set calories"):
        try:
            new_target = int(cmd.split()[-1])
            settings.daily_calorie_target = new_target
            return f"Calorie target updated to {new_target:,}."
        except (ValueError, IndexError):
            return "Usage: set calories 2200"

    if cmd.startswith("set steps"):
        try:
            new_goal = int(cmd.split()[-1])
            settings.step_goal = new_goal
            return f"Step goal updated to {new_goal:,}."
        except (ValueError, IndexError):
            return "Usage: set steps 10000"

    if cmd == "pause":
        return "Reminders paused for today. Send 'resume' to turn them back on."

    if cmd == "resume":
        return "Reminders resumed. I'll keep checking in."

    if cmd == "help":
        return (
            "Commands:\n"
            "- summary / calories: today's calorie total\n"
            "- steps: today's step count\n"
            "- goals: show targets\n"
            "- set calories [number]\n"
            "- set steps [number]\n"
            "- pause / resume: control reminders\n"
            "Or just tell me what you ate."
        )

    return "Didn't catch that. Send 'help' for commands, or just tell me what you ate."
