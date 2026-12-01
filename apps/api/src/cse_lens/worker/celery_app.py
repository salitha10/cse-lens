"""Celery app and beat schedule (design plan section 11, times in Sri Lanka time)."""

from celery import Celery
from celery.schedules import crontab

from cse_lens.config import get_settings

settings = get_settings()

app = Celery("cse_lens", broker=settings.redis_url, backend=settings.redis_url)
app.conf.update(
    timezone="Asia/Colombo",
    enable_utc=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_default_queue="default",
    # Everything that talks to cse.lk goes through one queue run with concurrency 1,
    # so the per-process rate limiter is the global one.
    task_routes={"cse_lens.worker.tasks.ingest_*": {"queue": "ingest"}},
    imports=["cse_lens.worker.tasks"],
)

TRADING_DAYS = "mon-fri"

app.conf.beat_schedule = {
    "quotes-intraday": {
        "task": "cse_lens.worker.tasks.ingest_quotes",
        "schedule": crontab(minute="30-59/5", hour="9", day_of_week=TRADING_DAYS),
    },
    "quotes-intraday-2": {
        "task": "cse_lens.worker.tasks.ingest_quotes",
        "schedule": crontab(minute="*/5", hour="10-14", day_of_week=TRADING_DAYS),
    },
    "close": {
        "task": "cse_lens.worker.tasks.ingest_close",
        "schedule": crontab(minute="45", hour="14", day_of_week=TRADING_DAYS),
    },
    "announcements": {
        "task": "cse_lens.worker.tasks.ingest_announcements",
        "schedule": crontab(minute="*/10"),
    },
    "financial-reports": {
        "task": "cse_lens.worker.tasks.ingest_all_financial_reports",
        "schedule": crontab(minute="0", hour="18", day_of_week=TRADING_DAYS),
    },
    "filing-pdfs": {
        "task": "cse_lens.worker.tasks.ingest_filing_pdfs",
        "schedule": crontab(minute="15", hour="*/2"),
    },
}
