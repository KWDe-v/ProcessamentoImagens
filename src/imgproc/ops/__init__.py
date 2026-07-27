"""Camada de operações: backends de imagem e codec (bytes <-> array)."""
from __future__ import annotations

from imgproc.ops.backends import (
    DEFAULT_BACKEND,
    ImageBackend,
    NumpyBackend,
    OpenCVBackend,
    available_backends,
    get_backend,
)
from imgproc.ops.codec import ImageMetadata, decode, encode, read_metadata

__all__ = [
    "DEFAULT_BACKEND",
    "ImageBackend",
    "ImageMetadata",
    "NumpyBackend",
    "OpenCVBackend",
    "available_backends",
    "decode",
    "encode",
    "get_backend",
    "read_metadata",
]
