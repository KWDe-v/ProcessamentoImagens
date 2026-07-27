"""Configuração compartilhada dos testes.

Habilita o modo *eager* do Celery (tarefas executam em processo, sem broker) e
oferece utilitários para gerar imagens sintéticas com Pillow/NumPy, sem depender
de arquivos externos nem de OpenCV.
"""
from __future__ import annotations

from io import BytesIO

import numpy as np
import pytest
from PIL import Image

from imgproc.worker import celery_app


@pytest.fixture(autouse=True)
def _celery_eager() -> None:
    """Executa as tarefas Celery de forma síncrona durante os testes."""
    celery_app.conf.task_always_eager = True
    celery_app.conf.task_eager_propagates = True


def make_rgb_array(width: int = 64, height: int = 48) -> np.ndarray:
    """Gera um array RGB sintético com gradientes distintos por canal."""
    xs = np.linspace(0, 255, width, dtype=np.uint8)
    ys = np.linspace(0, 255, height, dtype=np.uint8)
    red = np.tile(xs, (height, 1))
    green = np.tile(ys[:, None], (1, width))
    blue = np.full((height, width), 128, dtype=np.uint8)
    return np.stack([red, green, blue], axis=-1).astype(np.uint8)


def make_image_bytes(
    width: int = 64, height: int = 48, image_format: str = "PNG"
) -> bytes:
    """Codifica uma imagem RGB sintética em bytes no formato informado."""
    array = make_rgb_array(width, height)
    buffer = BytesIO()
    Image.fromarray(array, mode="RGB").save(buffer, format=image_format)
    return buffer.getvalue()


@pytest.fixture
def rgb_bytes() -> bytes:
    """Bytes PNG de uma imagem RGB sintética 64x48."""
    return make_image_bytes(64, 48, "PNG")
