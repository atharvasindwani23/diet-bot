from datetime import date, datetime, timezone
from typing import Optional

from supabase import create_client

from app.config import settings

supabase = create_client(settings.supabase_url, settings.supabase_key)


def get_today() -> date:
    return datetime.now(timezone.utc).date()


def log_meal(
    meal_type: str,
    raw_text: str,
    parsed_items: list,
    estimated_calories: int,
    calorie_range_low: Optional[int] = None,
    calorie_range_high: Optional[int] = None,
    confidence: str = "medium",
) -> dict:
    data = {
        "user_phone": settings.user_phone,
        "meal_type": meal_type,
        "raw_text": raw_text,
        "parsed_items": parsed_items,
        "estimated_calories": estimated_calories,
        "calorie_range_low": calorie_range_low,
        "calorie_range_high": calorie_range_high,
        "confidence": confidence,
        "logged_at": datetime.now(timezone.utc).isoformat(),
        "date": get_today().isoformat(),
    }
    result = supabase.table("meals").insert(data).execute()
    return result.data[0] if result.data else data


def get_meals_today() -> list:
    result = (
        supabase.table("meals")
        .select("*")
        .eq("user_phone", settings.user_phone)
        .eq("date", get_today().isoformat())
        .order("logged_at")
        .execute()
    )
    return result.data or []


def get_calories_today() -> int:
    meals = get_meals_today()
    return sum(m.get("estimated_calories", 0) for m in meals)


def log_steps(steps: int, verified: bool, source: str, screenshot_url: Optional[str] = None) -> dict:
    data = {
        "user_phone": settings.user_phone,
        "steps": steps,
        "verified": verified,
        "source": source,
        "screenshot_url": screenshot_url,
        "logged_at": datetime.now(timezone.utc).isoformat(),
        "date": get_today().isoformat(),
    }
    result = supabase.table("step_logs").insert(data).execute()
    return result.data[0] if result.data else data


def get_steps_today() -> dict:
    result = (
        supabase.table("step_logs")
        .select("*")
        .eq("user_phone", settings.user_phone)
        .eq("date", get_today().isoformat())
        .order("logged_at", desc=True)
        .execute()
    )
    logs = result.data or []
    verified = next((l for l in logs if l.get("verified")), None)
    unverified = next((l for l in logs if not l.get("verified")), None)
    return {
        "verified_steps": verified["steps"] if verified else None,
        "unverified_steps": unverified["steps"] if unverified else None,
        "latest": logs[0] if logs else None,
    }


def log_checkin(checkin_type: str, status: str = "sent") -> dict:
    data = {
        "user_phone": settings.user_phone,
        "checkin_type": checkin_type,
        "status": status,
        "sent_at": datetime.now(timezone.utc).isoformat(),
        "reminder_count": 0,
        "date": get_today().isoformat(),
    }
    result = supabase.table("checkins").insert(data).execute()
    return result.data[0] if result.data else data


def update_checkin_responded(checkin_type: str) -> None:
    today = get_today().isoformat()
    result = (
        supabase.table("checkins")
        .select("*")
        .eq("user_phone", settings.user_phone)
        .eq("date", today)
        .eq("checkin_type", checkin_type)
        .eq("status", "sent")
        .order("sent_at", desc=True)
        .limit(1)
        .execute()
    )
    if result.data:
        supabase.table("checkins").update(
            {"status": "responded", "responded_at": datetime.now(timezone.utc).isoformat()}
        ).eq("id", result.data[0]["id"]).execute()


def get_checkins_today() -> list:
    result = (
        supabase.table("checkins")
        .select("*")
        .eq("user_phone", settings.user_phone)
        .eq("date", get_today().isoformat())
        .execute()
    )
    return result.data or []


def save_daily_summary(total_calories: int, verified_steps: Optional[int], missed_checkins: int, summary_text: str) -> dict:
    data = {
        "user_phone": settings.user_phone,
        "date": get_today().isoformat(),
        "total_calories": total_calories,
        "verified_steps": verified_steps or 0,
        "missed_checkins": missed_checkins,
        "summary_text": summary_text,
        "email_sent": False,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    result = supabase.table("daily_summaries").insert(data).execute()
    return result.data[0] if result.data else data


def mark_summary_emailed(summary_id: str) -> None:
    supabase.table("daily_summaries").update({"email_sent": True}).eq("id", summary_id).execute()
