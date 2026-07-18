"""Scheduler de trabajos automáticos (APScheduler, TZ Europe/Lisbon).

Jobs:
- Recordatorios de recurrentes (diario).
- Evaluación de alertas de presupuesto (cada hora).
- Resumen semanal (lunes 09:00).
- Resumen mensual (día 1 09:00).
"""
import logging

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from app.config import settings
from app.database import SessionLocal

logger = logging.getLogger("finanzas.scheduler")

_scheduler: BackgroundScheduler | None = None


def _with_session(func):
    db = SessionLocal()
    try:
        return func(db)
    except Exception:  # noqa: BLE001
        logger.exception("Error en job programado")
    finally:
        db.close()


def job_recurring_reminders():
    from app.services.recurring import send_due_reminders

    sent = _with_session(send_due_reminders)
    logger.info("Recordatorios de recurrentes enviados: %s", sent)


def job_budget_alerts():
    from app.services.budgets import evaluate_budget_alerts

    sent = _with_session(evaluate_budget_alerts)
    if sent:
        logger.info("Alertas de presupuesto enviadas: %s", sent)


def job_weekly_summary():
    from app.services.summaries import send_weekly

    _with_session(send_weekly)


def job_monthly_summary():
    from app.services.summaries import send_monthly

    _with_session(send_monthly)


def start_scheduler():
    global _scheduler
    if _scheduler is not None:
        return
    _scheduler = BackgroundScheduler(timezone=settings.timezone)

    _scheduler.add_job(
        job_recurring_reminders,
        CronTrigger.from_crontab(settings.recurring_check_cron, timezone=settings.timezone),
        id="recurring_reminders",
        replace_existing=True,
    )
    _scheduler.add_job(
        job_budget_alerts,
        CronTrigger.from_crontab("0 * * * *", timezone=settings.timezone),
        id="budget_alerts",
        replace_existing=True,
    )
    _scheduler.add_job(
        job_weekly_summary,
        CronTrigger.from_crontab(settings.summary_weekly_cron, timezone=settings.timezone),
        id="weekly_summary",
        replace_existing=True,
    )
    _scheduler.add_job(
        job_monthly_summary,
        CronTrigger.from_crontab(settings.summary_monthly_cron, timezone=settings.timezone),
        id="monthly_summary",
        replace_existing=True,
    )
    _scheduler.start()
    logger.info("Scheduler iniciado (TZ=%s)", settings.timezone)


def shutdown_scheduler():
    global _scheduler
    if _scheduler is not None:
        _scheduler.shutdown(wait=False)
        _scheduler = None
