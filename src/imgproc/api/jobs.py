"""Store de jobs de processamento em memória, seguro para uso concorrente.

Mantém o estado do ciclo de vida de cada job. Como as tarefas rodam em modo
*eager* nos testes (mesmo processo), o store é um singleton compartilhado entre a
API e a tarefa Celery. Em produção distribuída seria substituído por um backend
compartilhado (por exemplo, Redis).
"""
from __future__ import annotations

import threading
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from imgproc.domain.errors import JobNotFoundError


class JobStatus(StrEnum):
    """Estados possíveis de um job de processamento."""

    PENDING = "pending"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


def _now() -> datetime:
    """Instante atual em UTC."""
    return datetime.now(UTC)


@dataclass
class Job:
    """Estado de um job de processamento de imagem."""

    id: str
    operations: list[dict[str, Any]]
    backend: str
    output_format: str
    status: JobStatus = JobStatus.PENDING
    source_key: str | None = None
    result_key: str | None = None
    detail: dict[str, Any] | None = None
    error: str | None = None
    created_at: datetime = field(default_factory=_now)
    updated_at: datetime = field(default_factory=_now)

    def to_dict(self) -> dict[str, Any]:
        """Serializa o job (sem bytes de imagem) para um dicionário JSON."""
        return {
            "id": self.id,
            "status": self.status.value,
            "backend": self.backend,
            "output_format": self.output_format,
            "operations": self.operations,
            "detail": self.detail,
            "error": self.error,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }


class JobStore:
    """Coleção de jobs protegida por lock."""

    def __init__(self) -> None:
        self._jobs: dict[str, Job] = {}
        self._lock = threading.Lock()

    def create(
        self, operations: list[dict[str, Any]], backend: str, output_format: str
    ) -> Job:
        """Cria e registra um novo job no estado ``PENDING``."""
        job = Job(
            id=uuid.uuid4().hex,
            operations=operations,
            backend=backend,
            output_format=output_format,
        )
        with self._lock:
            self._jobs[job.id] = job
        return job

    def get(self, job_id: str) -> Job:
        """Recupera um job ou levanta :class:`JobNotFoundError`."""
        with self._lock:
            try:
                return self._jobs[job_id]
            except KeyError as exc:
                raise JobNotFoundError(f"job inexistente: {job_id}") from exc

    def update(self, job_id: str, **changes: Any) -> Job:
        """Atualiza campos de um job e o carimbo ``updated_at``."""
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None:
                raise JobNotFoundError(f"job inexistente: {job_id}")
            for name, value in changes.items():
                setattr(job, name, value)
            job.updated_at = _now()
            return job


_default_store = JobStore()


def get_job_store() -> JobStore:
    """Devolve o store de jobs compartilhado pelo processo."""
    return _default_store
