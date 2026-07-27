"""Celery application for Processamento de Imagens."""
from __future__ import annotations

import os

from celery import Celery


def make_celery() -> Celery:
    """Create the configured Celery app from the environment."""
    broker = os.getenv("RABBITMQ_URL") or os.getenv("REDIS_URL", "redis://localhost:6379/0")
    backend = os.getenv("REDIS_URL", "redis://localhost:6379/1")
    app = Celery("imgproc", broker=broker, backend=backend)
    app.conf.update(task_acks_late=True, worker_prefetch_multiplier=1,
                    task_reject_on_worker_lost=True)
    app.autodiscover_tasks(["imgproc"])
    return app


celery_app = make_celery()
