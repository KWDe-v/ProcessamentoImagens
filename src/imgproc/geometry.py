"""Pure image-geometry helpers (no OpenCV needed)."""
from __future__ import annotations


def clamp_pixel(value: int) -> int:
    """Clamp an intensity to the valid 0..255 range."""
    return max(0, min(255, value))


def fit_within(width: int, height: int, max_w: int, max_h: int) -> tuple[int, int]:
    """Scale (width, height) to fit a box, preserving aspect ratio."""
    if width <= 0 or height <= 0:
        raise ValueError("dimensions must be positive")
    ratio = min(max_w / width, max_h / height, 1.0)
    return max(1, int(width * ratio)), max(1, int(height * ratio))
