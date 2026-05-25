from datetime import datetime, timezone

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from app.config import settings
from app.database import (
    get_calories_today,
    get_checkins_today,
    get_meals_today,
    get_steps_today,
    log_checkin,
    save_daily_summary,
    mark_summary_emailed,
)
from app.services.ai import generate_daily_summary
from app.services.email import send_daily_summary_email
from app.services.whatsapp import send_message

scheduler = AsyncIOScheduler(timezone=settings.user_timezone)

CHECKIN_MESSAGES = {
    "breakfast": "Morning. What's the plan today? Any breakfast yet?",
    "lunch": "Lunch check. What did you eat? Be specific, I'm counting this.",
    "snack": "Snack check. Anything between meals? Be honest.",
    "steps": "Step check. Send a screenshot. Typed numbers don't count.",
    "dinner": "Dinner check. What did you eat?",
}


def send_checkin(checkin_type: str) -> None:
    message = CHECKIN_MESSAGES.get(checkin_type, "Check-in time. What's happening?")
    send_message(message)
    log_checkin(checkin_type)


def send_daily_summary() -> None:
    meals = get_meals_today()
    steps = get_steps_today()
    checkins = get_checkins_today()

    summary_text = generate_daily_summary(
        meals=meals,
        steps=steps,
        checkins=checkins,
        target=settings.daily_calorie_target,
        step_goal=settings.step_goal,
    )

    total_cal = sum(m.get("estimated_calories", 0) for m in meals)
    missed = sum(1 for c in checkins if c.get("status") != "responded")
    verified_steps = steps.get("verified_steps")

    summary_record = save_daily_summary(
        total_calories=total_cal,
        verified_steps=verified_steps,
        missed_checkins=missed,
        summary_text=summary_text,
    )

    today_str = datetime.now(timezone.utc).strftime("%B %d")
    subject = f"Daily Diet Summary — {today_str}"

    html_body = f"""
    <div style="font-family: -apple-system, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px;">
        <h2 style="color: #333;">Daily Diet Summary — {today_str}</h2>
        <div style="background: #f8f9fa; padding: 16px; border-radius: 8px; margin: 16px 0;">
            <p><strong>Calories:</strong> {total_cal:,} / {settings.daily_calorie_target:,}</p>
            <p><strong>Verified Steps:</strong> {verified_steps or 'None'} / {settings.step_goal:,}</p>
            <p><strong>Missed Check-ins:</strong> {missed}</p>
        </div>
        <div style="line-height: 1.6; color: #444;">
            {summary_text.replace(chr(10), '<br>')}
        </div>
    </div>
    """

    send_daily_summary_email(subject=subject, html_body=html_body)

    if summary_record.get("id"):
        mark_summary_emailed(summary_record["id"])

    send_message(f"Daily summary sent to your email. You ended around {total_cal:,} calories"
                 f" and {verified_steps or 0:,} verified steps today.")


def setup_scheduler() -> None:
    scheduler.add_job(send_checkin, CronTrigger(hour=9, minute=0), args=["breakfast"], id="checkin_breakfast")
    scheduler.add_job(send_checkin, CronTrigger(hour=12, minute=30), args=["lunch"], id="checkin_lunch")
    scheduler.add_job(send_checkin, CronTrigger(hour=15, minute=30), args=["snack"], id="checkin_snack")
    scheduler.add_job(send_checkin, CronTrigger(hour=18, minute=30), args=["steps"], id="checkin_steps")
    scheduler.add_job(send_checkin, CronTrigger(hour=20, minute=30), args=["dinner"], id="checkin_dinner")
    scheduler.add_job(send_daily_summary, CronTrigger(hour=22, minute=0), id="daily_summary")
    scheduler.start()
