"""Modelos Pydantic da API e conversão para operações de domínio.

As operações chegam como uma união discriminada pelo campo ``kind``. Após a
validação, cada modelo é convertido para a operação de domínio equivalente,
mantendo a camada de domínio livre de dependências de framework.
"""
from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, Field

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


class GrayscaleOp(BaseModel):
    """Operação de conversão para tons de cinza."""

    kind: Literal["grayscale"]

    def to_domain(self) -> Operation:
        """Converte para a operação de domínio."""
        return Grayscale()


class ResizeOp(BaseModel):
    """Operação de redimensionamento mantendo o aspecto."""

    kind: Literal["resize"]
    max_width: int = Field(gt=0)
    max_height: int = Field(gt=0)

    def to_domain(self) -> Operation:
        """Converte para a operação de domínio."""
        return Resize(max_width=self.max_width, max_height=self.max_height)


class BlurOp(BaseModel):
    """Operação de suavização (box blur)."""

    kind: Literal["blur"]
    radius: int = Field(default=1, ge=1)

    def to_domain(self) -> Operation:
        """Converte para a operação de domínio."""
        return Blur(radius=self.radius)


class ThresholdOp(BaseModel):
    """Operação de binarização por limiar."""

    kind: Literal["threshold"]
    threshold: int = Field(default=128, ge=0, le=255)
    max_value: int = Field(default=255, ge=0, le=255)

    def to_domain(self) -> Operation:
        """Converte para a operação de domínio."""
        return Threshold(threshold=self.threshold, max_value=self.max_value)


class EdgeOp(BaseModel):
    """Operação de detecção de bordas (Sobel)."""

    kind: Literal["edge"]

    def to_domain(self) -> Operation:
        """Converte para a operação de domínio."""
        return EdgeDetect()


class ThumbnailOp(BaseModel):
    """Operação de geração de miniatura mantendo o aspecto."""

    kind: Literal["thumbnail"]
    max_width: int = Field(default=128, gt=0)
    max_height: int = Field(default=128, gt=0)

    def to_domain(self) -> Operation:
        """Converte para a operação de domínio."""
        return Thumbnail(max_width=self.max_width, max_height=self.max_height)


OperationRequest = Annotated[
    GrayscaleOp | ResizeOp | BlurOp | ThresholdOp | EdgeOp | ThumbnailOp,
    Field(discriminator="kind"),
]
"""União discriminada de todas as operações aceitas pela API."""


def to_pipeline(operations: list[OperationRequest]) -> Pipeline:
    """Converte uma lista validada de operações da API em um pipeline de domínio."""
    return Pipeline(tuple(operation.to_domain() for operation in operations))


class JobCreatedResponse(BaseModel):
    """Resposta da submissão de um job."""

    id: str
    status: str


class MetadataResponse(BaseModel):
    """Metadados de uma imagem."""

    width: int
    height: int
    mode: str
    format: str | None = None
    exif: dict[str, str] = Field(default_factory=dict)


class JobResultDetail(BaseModel):
    """Detalhes do resultado de um job concluído."""

    backend: str
    output_format: str
    source: MetadataResponse
    result: MetadataResponse


class JobResponse(BaseModel):
    """Estado completo de um job."""

    id: str
    status: str
    backend: str
    output_format: str
    operations: list[dict[str, object]]
    detail: JobResultDetail | None = None
    error: str | None = None
    created_at: str
    updated_at: str


class BackendsResponse(BaseModel):
    """Backends de imagem disponíveis no ambiente."""

    default: str
    available: list[str]
