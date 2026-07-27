"""Camada de domínio: descrição pura de operações e pipelines de imagem.

Este pacote não realiza I/O nem depende de frameworks. Descreve *o que* deve ser
feito com uma imagem; a execução fica a cargo das camadas ``ops`` e ``services``.
"""
from __future__ import annotations

from imgproc.domain.errors import (
    ImgprocError,
    InvalidOperationError,
    JobNotFoundError,
    UnsupportedBackendError,
)
from imgproc.domain.operations import (
    Blur,
    EdgeDetect,
    Grayscale,
    Operation,
    Pipeline,
    Resize,
    Threshold,
    Thumbnail,
    operation_from_dict,
    operation_to_dict,
    pipeline_from_list,
    pipeline_to_list,
)

__all__ = [
    "Blur",
    "EdgeDetect",
    "Grayscale",
    "ImgprocError",
    "InvalidOperationError",
    "JobNotFoundError",
    "Operation",
    "Pipeline",
    "Resize",
    "Threshold",
    "Thumbnail",
    "UnsupportedBackendError",
    "operation_from_dict",
    "operation_to_dict",
    "pipeline_from_list",
    "pipeline_to_list",
]
