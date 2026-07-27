"""Celery tasks for Processamento de Imagens."""
from __future__ import annotations

from imgproc.worker import celery_app


@celery_app.task(name="imgproc.ping")
def ping() -> str:
    """Trivial task used for health checks."""
    return "pong"
