"""Testes das operações de imagem no backend padrão (NumPy/Pillow)."""
from __future__ import annotations

import numpy as np
import pytest

from imgproc.ops.backends import NumpyBackend, available_backends, get_backend
from imgproc.ops.codec import decode, encode, read_metadata
from tests.conftest import make_image_bytes, make_rgb_array


@pytest.fixture
def backend() -> NumpyBackend:
    return NumpyBackend()


def test_default_backend_is_numpy() -> None:
    assert get_backend().name == "numpy"
    assert get_backend(None).name == "numpy"
    assert "numpy" in available_backends()


def test_grayscale_reduces_to_single_channel(backend: NumpyBackend) -> None:
    array = make_rgb_array(32, 24)
    gray = backend.grayscale(array)
    assert gray.ndim == 2
    assert gray.shape == (24, 32)
    assert gray.dtype == np.uint8


def test_grayscale_idempotent_on_gray(backend: NumpyBackend) -> None:
    gray = backend.grayscale(make_rgb_array(16, 16))
    twice = backend.grayscale(gray)
    assert np.array_equal(gray, twice)


def test_resize_uses_fit_within_aspect(backend: NumpyBackend) -> None:
    # fit_within(2000, 1000, 800, 800) == (800, 400)
    array = make_rgb_array(2000, 1000)
    from imgproc.geometry import fit_within

    new_w, new_h = fit_within(2000, 1000, 800, 800)
    resized = backend.resize(array, new_w, new_h)
    assert resized.shape[:2] == (400, 800)


def test_blur_preserves_shape_and_smooths(backend: NumpyBackend) -> None:
    array = make_rgb_array(40, 30)
    blurred = backend.blur(array, radius=2)
    assert blurred.shape == array.shape
    assert blurred.dtype == np.uint8
    # A suavização não deve aumentar a variância global da imagem.
    assert blurred.var() <= array.var() + 1e-6


def test_threshold_is_binary(backend: NumpyBackend) -> None:
    array = make_rgb_array(32, 32)
    result = backend.threshold(array, threshold=128, max_value=255)
    assert result.ndim == 2
    assert set(np.unique(result).tolist()).issubset({0, 255})


def test_edges_sobel_detects_gradient(backend: NumpyBackend) -> None:
    # Imagem com borda vertical nítida: metade preta, metade branca.
    array = np.zeros((20, 20), dtype=np.uint8)
    array[:, 10:] = 255
    edges = backend.edges(array)
    assert edges.shape == (20, 20)
    # A coluna da transição deve concentrar a maior resposta de borda.
    assert edges[:, 9:11].max() > edges[:, 0:3].max()


def test_thumbnail_via_pipeline_fits_box() -> None:
    from imgproc.domain.operations import Pipeline, Thumbnail
    from imgproc.services.pipeline import PipelineService

    data = make_image_bytes(200, 100, "PNG")
    result = PipelineService("numpy").run(data, Pipeline((Thumbnail(64, 64),)))
    meta = read_metadata(result.data)
    assert meta.width <= 64 and meta.height <= 64
    # Mantém o aspecto 2:1 -> 64x32.
    assert (meta.width, meta.height) == (64, 32)


def test_codec_roundtrip() -> None:
    array = make_rgb_array(24, 16)
    encoded = encode(array, "PNG")
    decoded = decode(encoded)
    assert decoded.shape == array.shape
    assert np.array_equal(decoded, array)
