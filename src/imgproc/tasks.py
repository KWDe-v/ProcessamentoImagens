"""Celery tasks for Processamento de Imagens."""
from __future__ import annotations

from typing import Any

from imgproc.api.jobs import JobStatus, get_job_store
from imgproc.domain.operations import pipeline_from_list
from imgproc.logging import get_logger
from imgproc.services.pipeline import PipelineService
from imgproc.storage import get_storage
from imgproc.worker import celery_app

log = get_logger(__name__)


@celery_app.task(name="imgproc.ping")
def ping() -> str:
    """Trivial task used for health checks."""
    return "pong"


@celery_app.task(name="imgproc.process_image")
def process_image(job_id: str) -> dict[str, Any]:
    """Executa o pipeline de um job: lê a imagem, aplica operações e salva o resultado.

    Lê o estado do job no store compartilhado, recupera os bytes de origem do
    armazenamento, executa o pipeline com o backend escolhido e persiste o
    resultado, atualizando o status do job.
    """
    store = get_job_store()
    storage = get_storage()
    job = store.get(job_id)
    store.update(job_id, status=JobStatus.RUNNING)
    log.info("job.running", job_id=job_id, backend=job.backend)

    try:
        if job.source_key is None:
            raise ValueError("job sem imagem de origem")
        data = storage.get(job.source_key)
        pipeline = pipeline_from_list(job.operations)
        service = PipelineService(job.backend)
        result = service.run(data, pipeline, output_format=job.output_format)
        result_key = storage.put(result.data)
    except Exception as exc:
        log.error("job.failed", job_id=job_id, error=str(exc))
        store.update(job_id, status=JobStatus.FAILED, error=str(exc))
        return {"id": job_id, "status": JobStatus.FAILED.value, "error": str(exc)}

    detail = result.to_dict()
    store.update(
        job_id,
        status=JobStatus.SUCCEEDED,
        result_key=result_key,
        detail=detail,
        backend=result.backend,
    )
    log.info("job.succeeded", job_id=job_id, backend=result.backend)
    return {"id": job_id, "status": JobStatus.SUCCEEDED.value, "detail": detail}
