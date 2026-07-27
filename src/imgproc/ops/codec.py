"""Codec de imagens baseado em Pillow: decodificação, codificação e metadados.

Converte entre bytes de arquivos de imagem e arrays NumPy ``uint8`` usados como
representação canônica em memória pelas operações. A extração de metadados/EXIF
usa exclusivamente Pillow, portanto não depende de OpenCV.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from io import BytesIO

import numpy as np
from numpy.typing import NDArray
from PIL import ExifTags, Image

from imgproc.domain.errors import ImgprocError


@dataclass(frozen=True, slots=True)
class ImageMetadata:
    """Metadados de uma imagem extraídos com Pillow."""

    width: int
    height: int
    mode: str
    format: str | None = None
    exif: dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict[str, object]:
        """Serializa os metadados para um dicionário JSON."""
        return {
            "width": self.width,
            "height": self.height,
            "mode": self.mode,
            "format": self.format,
            "exif": dict(self.exif),
        }


def decode(data: bytes) -> NDArray[np.uint8]:
    """Decodifica bytes de imagem para um array NumPy ``uint8`` (H, W[, C])."""
    if not data:
        raise ImgprocError("dados de imagem vazios")
    try:
        with Image.open(BytesIO(data)) as opened:
            opened.load()
            image: Image.Image = opened
            if image.mode not in ("L", "RGB", "RGBA"):
                image = image.convert("RGB")
            return np.asarray(image, dtype=np.uint8)
    except ImgprocError:
        raise
    except Exception as exc:
        raise ImgprocError(f"falha ao decodificar imagem: {exc}") from exc


def encode(array: NDArray[np.uint8], image_format: str = "PNG") -> bytes:
    """Codifica um array NumPy ``uint8`` em bytes no formato informado."""
    array = np.ascontiguousarray(np.clip(array, 0, 255).astype(np.uint8))
    mode = _mode_for_array(array)
    try:
        image = Image.fromarray(array, mode=mode)
        buffer = BytesIO()
        image.save(buffer, format=image_format.upper())
        return buffer.getvalue()
    except Exception as exc:
        raise ImgprocError(f"falha ao codificar imagem: {exc}") from exc


def read_metadata(data: bytes) -> ImageMetadata:
    """Extrai dimensões, modo, formato e tags EXIF legíveis de uma imagem."""
    if not data:
        raise ImgprocError("dados de imagem vazios")
    try:
        with Image.open(BytesIO(data)) as image:
            width, height = image.size
            return ImageMetadata(
                width=width,
                height=height,
                mode=image.mode,
                format=image.format,
                exif=_extract_exif(image),
            )
    except ImgprocError:
        raise
    except Exception as exc:
        raise ImgprocError(f"falha ao ler metadados: {exc}") from exc


def _mode_for_array(array: NDArray[np.uint8]) -> str:
    """Deduz o modo Pillow a partir da forma do array."""
    if array.ndim == 2:
        return "L"
    if array.ndim == 3 and array.shape[2] == 3:
        return "RGB"
    if array.ndim == 3 and array.shape[2] == 4:
        return "RGBA"
    raise ImgprocError(f"forma de imagem não suportada: {array.shape}")


def _extract_exif(image: Image.Image) -> dict[str, str]:
    """Converte as tags EXIF de uma imagem Pillow em um dicionário legível."""
    exif: dict[str, str] = {}
    raw = image.getexif()
    for tag_id, value in raw.items():
        name = ExifTags.TAGS.get(tag_id, str(tag_id))
        exif[name] = _stringify(value)
    return exif


def _stringify(value: object) -> str:
    """Converte um valor EXIF arbitrário em texto seguro para JSON."""
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return str(value)
