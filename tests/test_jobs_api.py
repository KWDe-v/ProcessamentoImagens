"""Testes de ponta a ponta da API de jobs (TestClient + Celery eager)."""
from __future__ import annotations

import json

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient

from imgproc.main import app
from imgproc.ops.codec import read_metadata
from tests.conftest import make_image_bytes


def _submit(client: TestClient, operations: list[dict[str, object]], **form: str):
    data = make_image_bytes(80, 40, "PNG")
    return client.post(
        "/api/jobs",
        files={"file": ("in.png", data, "image/png")},
        data={"operations": json.dumps(operations), **form},
    )


def test_submit_job_returns_result_eager() -> None:
    client = TestClient(app)
    ops = [{"kind": "grayscale"}, {"kind": "resize", "max_width": 40, "max_height": 40}]
    response = _submit(client, ops)
    assert response.status_code == 202
    job_id = response.json()["id"]

    status = client.get(f"/api/jobs/{job_id}")
    assert status.status_code == 200
    body = status.json()
    assert body["status"] == "succeeded"
    assert body["detail"]["backend"] == "numpy"
    assert body["detail"]["source"]["width"] == 80

    result = client.get(f"/api/jobs/{job_id}/result")
    assert result.status_code == 200
    assert result.headers["content-type"] == "image/png"
    meta = read_metadata(result.content)
    assert meta.width <= 40 and meta.height <= 40


def test_backends_endpoint_lists_numpy() -> None:
    client = TestClient(app)
    response = client.get("/api/backends")
    assert response.status_code == 200
    body = response.json()
    assert body["default"] == "numpy"
    assert "numpy" in body["available"]


def test_unknown_job_returns_404() -> None:
    client = TestClient(app)
    assert client.get("/api/jobs/does-not-exist").status_code == 404


def test_invalid_operation_rejected() -> None:
    client = TestClient(app)
    response = _submit(client, [{"kind": "sharpen"}])
    assert response.status_code == 422


def test_result_before_success_conflicts() -> None:
    # Backend inválido faz o job falhar; o resultado deve responder 409.
    client = TestClient(app)
    response = _submit(client, [{"kind": "grayscale"}], backend="does-not-exist")
    job_id = response.json()["id"]
    assert client.get(f"/api/jobs/{job_id}").json()["status"] == "failed"
    assert client.get(f"/api/jobs/{job_id}/result").status_code == 409
