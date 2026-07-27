"""Rotas FastAPI para submissão e acompanhamento de jobs de processamento.

Fluxo: o cliente envia uma imagem (multipart) e uma lista de operações em JSON;
a API cria um job, armazena os bytes e dispara a tarefa Celery. O status e o
resultado são consultados por endpoints dedicados.
"""
from __future__ import annotations

import json

from fastapi import APIRouter, File, Form, HTTPException, Response, UploadFile, status
from pydantic import TypeAdapter, ValidationError

from imgproc.api.jobs import Job, JobStatus, get_job_store
from imgproc.api.schemas import (
    BackendsResponse,
    JobCreatedResponse,
    JobResponse,
    OperationRequest,
    to_pipeline,
)
from imgproc.domain.errors import JobNotFoundError
from imgproc.ops.backends import DEFAULT_BACKEND, available_backends
from imgproc.storage import get_storage

router = APIRouter(prefix="/api", tags=["jobs"])

_operations_adapter: TypeAdapter[list[OperationRequest]] = TypeAdapter(list[OperationRequest])

_MEDIA_TYPES = {
    "PNG": "image/png",
    "JPEG": "image/jpeg",
    "JPG": "image/jpeg",
    "WEBP": "image/webp",
    "BMP": "image/bmp",
    "TIFF": "image/tiff",
}


@router.get("/backends", response_model=BackendsResponse)
def list_backends() -> BackendsResponse:
    """Lista os backends de imagem disponíveis no ambiente."""
    return BackendsResponse(default=DEFAULT_BACKEND, available=available_backends())


@router.post(
    "/jobs",
    response_model=JobCreatedResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def submit_job(
    file: UploadFile = File(..., description="Imagem a processar"),
    operations: str = Form(..., description="Lista de operações em JSON"),
    backend: str = Form(default=DEFAULT_BACKEND, description="Backend de imagem"),
    output_format: str = Form(default="PNG", description="Formato de saída"),
) -> JobCreatedResponse:
    """Submete um job de processamento de imagem e dispara a execução assíncrona."""
    pipeline_ops = _parse_operations(operations)
    # Valida cedo que o pipeline é construível a partir das operações informadas.
    to_pipeline(pipeline_ops)

    data = await file.read()
    if not data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="arquivo de imagem vazio"
        )

    store = get_job_store()
    storage = get_storage()
    source_key = storage.put(data)
    job = store.create(
        operations=[op.model_dump() for op in pipeline_ops],
        backend=backend,
        output_format=output_format.upper(),
    )
    store.update(job.id, source_key=source_key)

    # Import tardio evita ciclo de importação entre rotas e tarefas.
    from imgproc.tasks import process_image

    process_image.delay(job.id)

    refreshed = store.get(job.id)
    return JobCreatedResponse(id=refreshed.id, status=refreshed.status.value)


@router.get("/jobs/{job_id}", response_model=JobResponse)
def get_job(job_id: str) -> JobResponse:
    """Devolve o estado atual de um job."""
    job = _lookup(job_id)
    return JobResponse(**job.to_dict())


@router.get("/jobs/{job_id}/result")
def get_job_result(job_id: str) -> Response:
    """Devolve a imagem resultante de um job concluído."""
    job = _lookup(job_id)
    if job.status is JobStatus.FAILED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=job.error or "job falhou",
        )
    if job.status is not JobStatus.SUCCEEDED or job.result_key is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"job ainda não concluído (status={job.status.value})",
        )
    data = get_storage().get(job.result_key)
    media_type = _MEDIA_TYPES.get(job.output_format, "application/octet-stream")
    return Response(content=data, media_type=media_type)


def _parse_operations(raw: str) -> list[OperationRequest]:
    """Decodifica e valida a lista de operações recebida como JSON."""
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"operações não são JSON válido: {exc}",
        ) from exc
    try:
        return _operations_adapter.validate_python(payload)
    except ValidationError as exc:
        # 422: operações bem formadas em JSON mas inválidas para o pipeline.
        raise HTTPException(status_code=422, detail=exc.errors()) from exc


def _lookup(job_id: str) -> Job:
    """Recupera um job ou levanta HTTP 404."""
    try:
        return get_job_store().get(job_id)
    except JobNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from exc
