"""Backends de operações de imagem atrás de uma interface comum.

O backend padrão (:class:`NumpyBackend`) usa apenas NumPy e Pillow e está sempre
disponível. O backend :class:`OpenCVBackend` é opcional: só é registrado quando o
pacote ``opencv-python-headless`` (``cv2``) puder ser importado. Nenhuma operação
essencial depende de OpenCV.
"""
from __future__ import annotations

from typing import Protocol, runtime_checkable

import numpy as np
from numpy.typing import NDArray
from PIL import Image

from imgproc.domain.errors import UnsupportedBackendError
from imgproc.geometry import clamp_pixel

# Coeficientes de luminância ITU-R BT.601 usados na conversão para tons de cinza.
_LUMA = np.array([0.299, 0.587, 0.114], dtype=np.float64)

# Núcleos de Sobel 3x3 para gradientes horizontal e vertical.
_SOBEL_X = np.array([[-1.0, 0.0, 1.0], [-2.0, 0.0, 2.0], [-1.0, 0.0, 1.0]])
_SOBEL_Y = np.array([[-1.0, -2.0, -1.0], [0.0, 0.0, 0.0], [1.0, 2.0, 1.0]])

DEFAULT_BACKEND = "numpy"


@runtime_checkable
class ImageBackend(Protocol):
    """Contrato de um backend de operações sobre arrays ``uint8`` (H, W[, C])."""

    name: str

    def grayscale(self, image: NDArray[np.uint8]) -> NDArray[np.uint8]:
        """Converte para tons de cinza (canal único)."""
        ...

    def resize(self, image: NDArray[np.uint8], width: int, height: int) -> NDArray[np.uint8]:
        """Redimensiona para ``width`` x ``height`` pixels."""
        ...

    def blur(self, image: NDArray[np.uint8], radius: int) -> NDArray[np.uint8]:
        """Suaviza com filtro de média de raio ``radius``."""
        ...

    def threshold(
        self, image: NDArray[np.uint8], threshold: int, max_value: int
    ) -> NDArray[np.uint8]:
        """Binariza a imagem em torno de ``threshold``."""
        ...

    def edges(self, image: NDArray[np.uint8]) -> NDArray[np.uint8]:
        """Detecta bordas pela magnitude do gradiente de Sobel."""
        ...


class NumpyBackend:
    """Backend padrão puro (NumPy + Pillow), sempre disponível."""

    name = "numpy"

    def grayscale(self, image: NDArray[np.uint8]) -> NDArray[np.uint8]:
        """Converte para tons de cinza via média ponderada de luminância."""
        if image.ndim == 2:
            return image.astype(np.uint8)
        channels = image[:, :, :3].astype(np.float64)
        gray = channels @ _LUMA
        return np.clip(np.rint(gray), 0, 255).astype(np.uint8)

    def resize(self, image: NDArray[np.uint8], width: int, height: int) -> NDArray[np.uint8]:
        """Redimensiona usando reamostragem Lanczos do Pillow."""
        if width <= 0 or height <= 0:
            raise ValueError("dimensões de resize devem ser positivas")
        mode = "L" if image.ndim == 2 else ("RGBA" if image.shape[2] == 4 else "RGB")
        pil = Image.fromarray(image, mode=mode)
        resized = pil.resize((width, height), resample=Image.Resampling.LANCZOS)
        return np.asarray(resized, dtype=np.uint8)

    def blur(self, image: NDArray[np.uint8], radius: int) -> NDArray[np.uint8]:
        """Aplica um box blur separável implementado com somas acumuladas."""
        if radius < 1:
            raise ValueError("radius deve ser >= 1")
        work = image.astype(np.float64)
        work = _box_blur_axis(work, radius, axis=0)
        work = _box_blur_axis(work, radius, axis=1)
        return np.clip(np.rint(work), 0, 255).astype(np.uint8)

    def threshold(
        self, image: NDArray[np.uint8], threshold: int, max_value: int
    ) -> NDArray[np.uint8]:
        """Binariza: pixels acima de ``threshold`` viram ``max_value``, o resto 0."""
        gray = self.grayscale(image)
        high = clamp_pixel(max_value)
        return np.where(gray > threshold, high, 0).astype(np.uint8)

    def edges(self, image: NDArray[np.uint8]) -> NDArray[np.uint8]:
        """Detecta bordas pela magnitude do gradiente de Sobel sobre a luminância."""
        gray = self.grayscale(image).astype(np.float64)
        gx = _convolve3x3(gray, _SOBEL_X)
        gy = _convolve3x3(gray, _SOBEL_Y)
        magnitude = np.hypot(gx, gy)
        return np.clip(np.rint(magnitude), 0, 255).astype(np.uint8)


class OpenCVBackend:
    """Backend opcional acelerado por OpenCV (``cv2``)."""

    name = "opencv"

    def __init__(self) -> None:
        import cv2

        self._cv2 = cv2

    def grayscale(self, image: NDArray[np.uint8]) -> NDArray[np.uint8]:
        """Converte para tons de cinza via ``cv2.cvtColor``."""
        cv2 = self._cv2
        if image.ndim == 2:
            return image.astype(np.uint8)
        code = cv2.COLOR_RGBA2GRAY if image.shape[2] == 4 else cv2.COLOR_RGB2GRAY
        return _as_uint8(cv2.cvtColor(image, code))

    def resize(self, image: NDArray[np.uint8], width: int, height: int) -> NDArray[np.uint8]:
        """Redimensiona usando ``cv2.resize`` com interpolação de área."""
        if width <= 0 or height <= 0:
            raise ValueError("dimensões de resize devem ser positivas")
        resized = self._cv2.resize(image, (width, height), interpolation=self._cv2.INTER_AREA)
        return _as_uint8(resized)

    def blur(self, image: NDArray[np.uint8], radius: int) -> NDArray[np.uint8]:
        """Suaviza com ``cv2.blur`` (filtro de média)."""
        if radius < 1:
            raise ValueError("radius deve ser >= 1")
        ksize = 2 * radius + 1
        return _as_uint8(self._cv2.blur(image, (ksize, ksize)))

    def threshold(
        self, image: NDArray[np.uint8], threshold: int, max_value: int
    ) -> NDArray[np.uint8]:
        """Binariza com ``cv2.threshold`` sobre a imagem em tons de cinza."""
        gray = self.grayscale(image)
        _, result = self._cv2.threshold(
            gray, float(threshold), float(clamp_pixel(max_value)), self._cv2.THRESH_BINARY
        )
        return _as_uint8(result)

    def edges(self, image: NDArray[np.uint8]) -> NDArray[np.uint8]:
        """Detecta bordas pela magnitude do gradiente de Sobel do OpenCV."""
        cv2 = self._cv2
        gray = self.grayscale(image)
        gx = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
        gy = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
        magnitude = np.hypot(gx, gy)
        return _as_uint8(np.clip(np.rint(magnitude), 0, 255))


def _as_uint8(array: NDArray[np.generic]) -> NDArray[np.uint8]:
    """Garante um array ``uint8`` contíguo a partir de uma saída de backend."""
    return np.ascontiguousarray(array, dtype=np.uint8)


def _box_blur_axis(array: NDArray[np.float64], radius: int, axis: int) -> NDArray[np.float64]:
    """Média móvel de janela ``2*radius+1`` ao longo de um eixo, via soma acumulada."""
    window = 2 * radius + 1
    pad_width = [(0, 0)] * array.ndim
    pad_width[axis] = (radius, radius)
    padded = np.pad(array, pad_width, mode="edge")
    cumsum = np.cumsum(padded, axis=axis)
    zeros_shape = list(cumsum.shape)
    zeros_shape[axis] = 1
    cumsum = np.concatenate([np.zeros(zeros_shape), cumsum], axis=axis)
    length = cumsum.shape[axis]
    upper = np.take(cumsum, range(window, length), axis=axis)
    lower = np.take(cumsum, range(0, length - window), axis=axis)
    return (upper - lower) / window


def _convolve3x3(gray: NDArray[np.float64], kernel: NDArray[np.float64]) -> NDArray[np.float64]:
    """Convolução 2D de um núcleo 3x3 sobre uma imagem em tons de cinza."""
    padded = np.pad(gray, 1, mode="edge")
    height, width = gray.shape
    result = np.zeros_like(gray)
    for i in range(3):
        for j in range(3):
            weight = kernel[i, j]
            if weight != 0.0:
                result += weight * padded[i : i + height, j : j + width]
    return result


def available_backends() -> list[str]:
    """Lista os nomes dos backends disponíveis neste ambiente."""
    backends = [NumpyBackend.name]
    if _opencv_available():
        backends.append(OpenCVBackend.name)
    return backends


def get_backend(name: str | None = None) -> ImageBackend:
    """Resolve um backend pelo nome.

    ``None`` ou ``"auto"`` selecionam o backend padrão (NumPy/Pillow). ``"opencv"``
    exige que ``cv2`` esteja instalado, caso contrário levanta
    :class:`UnsupportedBackendError`.
    """
    resolved = (name or DEFAULT_BACKEND).lower()
    if resolved in ("auto", "numpy", "pillow", "default"):
        return NumpyBackend()
    if resolved == "opencv":
        if not _opencv_available():
            raise UnsupportedBackendError(
                "backend 'opencv' indisponível: instale o extra 'opencv'"
            )
        return OpenCVBackend()
    raise UnsupportedBackendError(f"backend desconhecido: {name!r}")


def _opencv_available() -> bool:
    """Indica se o backend OpenCV pode ser importado neste ambiente."""
    import importlib.util

    return importlib.util.find_spec("cv2") is not None
