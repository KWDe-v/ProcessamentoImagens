"""Serviço de aplicação que executa um pipeline de operações sobre uma imagem.

Decodifica os bytes de entrada, aplica cada operação na ordem informada usando o
backend selecionado e devolve os bytes resultantes junto de metadados. O
redimensionamento e a miniatura reutilizam :func:`imgproc.geometry.fit_within`
para preservar o aspecto.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from imgproc.domain.errors import InvalidOperationError
from imgproc.domain.operations import (
    Blur,
    EdgeDetect,
    Grayscale,
    Operation,
    Pipeline,
    Resize,
    Threshold,
    Thumbnail,
)
from imgproc.geometry import fit_within
from imgproc.logging import get_logger
from imgproc.ops.backends import ImageBackend, get_backend
from imgproc.ops.codec import ImageMetadata, decode, encode, read_metadata

log = get_logger(__name__)


@dataclass(frozen=True, slots=True)
class PipelineResult:
    """Resultado da execução de um pipeline sobre uma imagem."""

    data: bytes
    backend: str
    output_format: str
    source: ImageMetadata
    result: ImageMetadata

    def to_dict(self) -> dict[str, object]:
        """Serializa o resultado (sem os bytes) para um dicionário JSON."""
        return {
            "backend": self.backend,
            "output_format": self.output_format,
            "source": self.source.to_dict(),
            "result": self.result.to_dict(),
        }


class PipelineService:
    """Executa pipelines de operações usando um backend de imagem."""

    def __init__(self, backend: ImageBackend | str | None = None) -> None:
        self._backend: ImageBackend = (
            backend if isinstance(backend, ImageBackend) else get_backend(backend)
        )

    @property
    def backend_name(self) -> str:
        """Nome do backend em uso."""
        return self._backend.name

    def run(
        self, data: bytes, pipeline: Pipeline, output_format: str = "PNG"
    ) -> PipelineResult:
        """Aplica o pipeline aos bytes de entrada e devolve o resultado."""
        source_meta = read_metadata(data)
        array = decode(data)
        log.info(
            "pipeline.start",
            backend=self._backend.name,
            operations=len(pipeline),
            width=source_meta.width,
            height=source_meta.height,
        )
        for operation in pipeline:
            array = self._apply(operation, array)
        encoded = encode(array, output_format)
        result_meta = read_metadata(encoded)
        log.info(
            "pipeline.done",
            backend=self._backend.name,
            width=result_meta.width,
            height=result_meta.height,
        )
        return PipelineResult(
            data=encoded,
            backend=self._backend.name,
            output_format=output_format.upper(),
            source=source_meta,
            result=result_meta,
        )

    def _apply(self, operation: Operation, array: NDArray[np.uint8]) -> NDArray[np.uint8]:
        """Despacha uma operação de domínio para a chamada de backend correspondente."""
        backend = self._backend
        if isinstance(operation, Grayscale):
            return backend.grayscale(array)
        if isinstance(operation, (Resize, Thumbnail)):
            height, width = array.shape[:2]
            new_width, new_height = fit_within(
                width, height, operation.max_width, operation.max_height
            )
            return backend.resize(array, new_width, new_height)
        if isinstance(operation, Blur):
            return backend.blur(array, operation.radius)
        if isinstance(operation, Threshold):
            return backend.threshold(array, operation.threshold, operation.max_value)
        if isinstance(operation, EdgeDetect):
            return backend.edges(array)
        raise InvalidOperationError(f"operação não suportada: {operation!r}")
