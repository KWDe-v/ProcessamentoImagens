"""Testes do serviço de pipeline e da serialização de operações."""
from __future__ import annotations

import pytest

from imgproc.domain.errors import InvalidOperationError, UnsupportedBackendError
from imgproc.domain.operations import (
    Blur,
    EdgeDetect,
    Grayscale,
    Pipeline,
    Resize,
    Threshold,
    operation_from_dict,
    pipeline_from_list,
    pipeline_to_list,
)
from imgproc.ops.backends import get_backend
from imgproc.ops.codec import read_metadata
from imgproc.services.pipeline import PipelineService
from tests.conftest import make_image_bytes


def test_chained_pipeline_runs(rgb_bytes: bytes) -> None:
    pipeline = Pipeline((Grayscale(), Blur(radius=1), Threshold(threshold=100), Resize(32, 32)))
    result = PipelineService("numpy").run(rgb_bytes, pipeline)
    assert result.backend == "numpy"
    meta = read_metadata(result.data)
    assert meta.width <= 32 and meta.height <= 32
    assert result.source.width == 64


def test_edge_pipeline(rgb_bytes: bytes) -> None:
    result = PipelineService().run(rgb_bytes, Pipeline((EdgeDetect(),)))
    assert read_metadata(result.data).mode == "L"


def test_empty_pipeline_is_identity_in_size(rgb_bytes: bytes) -> None:
    result = PipelineService().run(rgb_bytes, Pipeline())
    meta = read_metadata(result.data)
    assert (meta.width, meta.height) == (64, 48)


def test_operation_serialization_roundtrip() -> None:
    pipeline = Pipeline((Grayscale(), Resize(100, 50), Blur(3), Threshold(64, 200)))
    as_list = pipeline_to_list(pipeline)
    assert as_list[1] == {"kind": "resize", "max_width": 100, "max_height": 50}
    restored = pipeline_from_list(as_list)
    assert restored == pipeline


def test_operation_from_dict_rejects_unknown() -> None:
    with pytest.raises(InvalidOperationError):
        operation_from_dict({"kind": "sharpen"})


def test_invalid_operation_params() -> None:
    with pytest.raises(InvalidOperationError):
        Resize(0, 10)
    with pytest.raises(InvalidOperationError):
        Blur(0)
    with pytest.raises(InvalidOperationError):
        Threshold(300)


def test_unknown_backend_raises() -> None:
    with pytest.raises(UnsupportedBackendError):
        get_backend("magic")


def test_metadata_extraction() -> None:
    data = make_image_bytes(120, 80, "PNG")
    meta = read_metadata(data)
    assert (meta.width, meta.height) == (120, 80)
    assert meta.format == "PNG"
    assert meta.mode == "RGB"
    assert isinstance(meta.exif, dict)
