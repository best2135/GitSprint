from celery import Celery
from celery.schedules import crontab

from app.core.config import settings

celery_app = Celery(
    "gitsprint_tasks",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=[
        "app.tasks.webhook_worker",
        "app.tasks.outbox_worker",
        "app.tasks.burndown_worker",
        "app.tasks.commit_scanner",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_routes={
        "app.tasks.webhook_worker.*": {"queue": "webhooks"},
        "app.tasks.outbox_worker.*": {"queue": "outbox"},
        "app.tasks.burndown_worker.*": {"queue": "analytics"},
        "app.tasks.commit_scanner.*": {"queue": "analytics"},
    },
    beat_schedule={
        "snapshot-active-sprints-hourly": {
            "task": "app.tasks.burndown_worker.snapshot_active_sprints",
            "schedule": crontab(minute="0"),  # Every hour at :00
        },
    },
)
