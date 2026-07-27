"""Teste opcional do backend OpenCV.

Só executa quando ``cv2`` está instalado (extra ``opencv``); caso contrário é
ignorado. As operações essenciais não dependem deste backend.
"""
from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("cv2")

from imgproc.domain.operations import EdgeDetect, Grayscale, Pipeline, Resize
from imgproc.ops.backends import OpenCVBackend, available_backends, get_backend
from imgproc.ops.codec import read_metadata
from imgproc.services.pipeline import PipelineService
from tests.conftest import make_image_bytes, make_rgb_array


def test_opencv_backend_available() -> None:
    assert "opencv" in available_backends()
    assert get_backend("opencv").name == "opencv"


def test_opencv_grayscale_and_edges() -> None:
    backend = OpenCVBackend()
    gray = backend.grayscale(make_rgb_array(32, 24))
    assert gray.ndim == 2 and gray.dtype == np.uint8
    edges = backend.edges(make_rgb_array(32, 24))
    assert edges.shape == (24, 32)


def test_opencv_pipeline_runs() -> None:
    data = make_image_bytes(64, 48, "PNG")
    pipeline = Pipeline((Grayscale(), EdgeDetect(), Resize(32, 32)))
    result = PipelineService("opencv").run(data, pipeline)
    assert result.backend == "opencv"
    meta = read_metadata(result.data)
    assert meta.width <= 32 and meta.height <= 32
