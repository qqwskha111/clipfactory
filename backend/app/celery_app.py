from celery import Celery

from .config import settings

celery = Celery(
    "clipfactory",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["backend.app.tasks"],
)

celery.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    worker_prefetch_multiplier=1,
    task_acks_late=True,
    task_time_limit=1800,
    task_soft_time_limit=1500,
)