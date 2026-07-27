import pytest

pytest.importorskip("celery")

from imgproc.worker import celery_app  # noqa: E402


def test_celery_configured() -> None:
    assert celery_app.main == "imgproc"
    assert celery_app.conf.task_acks_late is True
