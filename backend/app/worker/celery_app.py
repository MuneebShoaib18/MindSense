"""Celery: the background worker that will run the screening pipeline (D-36).

Why a worker at all? Transcription and two ML models can take minutes. Instead of making the
browser wait on one long HTTP request, the API saves the check-in, puts a small message
("process session X") on the Redis queue, and returns 202 at once. A worker process picks the
message up and does the heavy work. The browser polls a status endpoint.

Key settings, in plain terms:
- task_acks_late + task_reject_on_worker_lost: a job is only removed from the queue after it
  finishes. If the worker crashes mid-job, the job goes back on the queue instead of vanishing.
- worker_prefetch_multiplier=1: each worker takes one job at a time (ML jobs are heavy).
- task_ignore_result=True: we do not keep results in Redis. The single source of truth for job
  status is the checkin_sessions table in PostgreSQL, which survives restarts.
- Beat: a scheduler that triggers the hourly audio cleanup.
"""

from celery import Celery

from app.core.config import get_settings

settings = get_settings()

celery_app = Celery("mindsense", broker=settings.redis_url, include=["app.worker.tasks"])
celery_app.conf.update(
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
    task_ignore_result=True,
    task_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    broker_connection_retry_on_startup=True,
    beat_schedule={
        "delete-expired-audio-hourly": {
            "task": "cleanup.delete_expired_audio",
            "schedule": 3600.0,
        },
    },
)
