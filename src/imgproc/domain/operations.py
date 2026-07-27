"""Descrição tipada e imutável das operações e do pipeline de imagem.

As operações são *specs* puras (sem execução). Cada uma valida os próprios
parâmetros na construção e conhece a chave ``kind`` usada na serialização
JSON (útil para tráfego via API e para argumentos de tarefas Celery).
"""
from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass, field
from typing import Any, ClassVar

from imgproc.domain.errors import InvalidOperationError


@dataclass(frozen=True, slots=True)
class Grayscale:
    """Converte a imagem para tons de cinza (canal único)."""

    kind: ClassVar[str] = "grayscale"

    def to_dict(self) -> dict[str, Any]:
        """Serializa a operação para um dicionário JSON."""
        return {"kind": self.kind}


@dataclass(frozen=True, slots=True)
class Resize:
    """Redimensiona a imagem mantendo o aspecto dentro de uma caixa máxima."""

    max_width: int
    max_height: int
    kind: ClassVar[str] = "resize"

    def __post_init__(self) -> None:
        _require_positive("resize", max_width=self.max_width, max_height=self.max_height)

    def to_dict(self) -> dict[str, Any]:
        """Serializa a operação para um dicionário JSON."""
        return {"kind": self.kind, "max_width": self.max_width, "max_height": self.max_height}


@dataclass(frozen=True, slots=True)
class Blur:
    """Suavização por filtro de média (box blur) com raio configurável."""

    radius: int = 1
    kind: ClassVar[str] = "blur"

    def __post_init__(self) -> None:
        if self.radius < 1:
            raise InvalidOperationError("blur: 'radius' deve ser >= 1")

    def to_dict(self) -> dict[str, Any]:
        """Serializa a operação para um dicionário JSON."""
        return {"kind": self.kind, "radius": self.radius}


@dataclass(frozen=True, slots=True)
class Threshold:
    """Binariza a imagem em torno de um limiar sobre a intensidade."""

    threshold: int = 128
    max_value: int = 255
    kind: ClassVar[str] = "threshold"

    def __post_init__(self) -> None:
        if not 0 <= self.threshold <= 255:
            raise InvalidOperationError("threshold: 'threshold' deve estar em 0..255")
        if not 0 <= self.max_value <= 255:
            raise InvalidOperationError("threshold: 'max_value' deve estar em 0..255")

    def to_dict(self) -> dict[str, Any]:
        """Serializa a operação para um dicionário JSON."""
        return {"kind": self.kind, "threshold": self.threshold, "max_value": self.max_value}


@dataclass(frozen=True, slots=True)
class EdgeDetect:
    """Detecção de bordas por magnitude do gradiente de Sobel."""

    kind: ClassVar[str] = "edge"

    def to_dict(self) -> dict[str, Any]:
        """Serializa a operação para um dicionário JSON."""
        return {"kind": self.kind}


@dataclass(frozen=True, slots=True)
class Thumbnail:
    """Gera uma miniatura mantendo o aspecto dentro de uma caixa máxima."""

    max_width: int = 128
    max_height: int = 128
    kind: ClassVar[str] = "thumbnail"

    def __post_init__(self) -> None:
        _require_positive("thumbnail", max_width=self.max_width, max_height=self.max_height)

    def to_dict(self) -> dict[str, Any]:
        """Serializa a operação para um dicionário JSON."""
        return {"kind": self.kind, "max_width": self.max_width, "max_height": self.max_height}


Operation = Grayscale | Resize | Blur | Threshold | EdgeDetect | Thumbnail
"""União de todas as operações suportadas pelo pipeline."""


@dataclass(frozen=True, slots=True)
class Pipeline:
    """Sequência ordenada e imutável de operações a aplicar sobre uma imagem."""

    operations: tuple[Operation, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        if not isinstance(self.operations, tuple):
            object.__setattr__(self, "operations", tuple(self.operations))

    def __iter__(self) -> Iterator[Operation]:
        return iter(self.operations)

    def __len__(self) -> int:
        return len(self.operations)


_OPERATION_TYPES: dict[str, type[Operation]] = {
    Grayscale.kind: Grayscale,
    Resize.kind: Resize,
    Blur.kind: Blur,
    Threshold.kind: Threshold,
    EdgeDetect.kind: EdgeDetect,
    Thumbnail.kind: Thumbnail,
}


def _require_positive(op: str, **dims: int) -> None:
    """Valida que cada dimensão informada é estritamente positiva."""
    for name, value in dims.items():
        if value <= 0:
            raise InvalidOperationError(f"{op}: '{name}' deve ser > 0")


def operation_to_dict(operation: Operation) -> dict[str, Any]:
    """Serializa uma operação de domínio para um dicionário JSON."""
    return operation.to_dict()


def operation_from_dict(data: Mapping[str, Any]) -> Operation:
    """Reconstrói uma operação a partir de um dicionário JSON validando o ``kind``."""
    try:
        kind = data["kind"]
    except (KeyError, TypeError) as exc:
        raise InvalidOperationError("operação sem campo 'kind'") from exc

    operation_type = _OPERATION_TYPES.get(kind)
    if operation_type is None:
        raise InvalidOperationError(f"operação desconhecida: {kind!r}")

    params = {key: value for key, value in data.items() if key != "kind"}
    try:
        return operation_type(**params)
    except TypeError as exc:
        raise InvalidOperationError(f"{kind}: parâmetros inválidos ({exc})") from exc


def pipeline_to_list(pipeline: Pipeline) -> list[dict[str, Any]]:
    """Serializa um pipeline completo para uma lista de dicionários JSON."""
    return [operation.to_dict() for operation in pipeline.operations]


def pipeline_from_list(items: Iterable[Mapping[str, Any]]) -> Pipeline:
    """Reconstrói um pipeline a partir de uma lista de dicionários JSON."""
    return Pipeline(tuple(operation_from_dict(item) for item in items))
