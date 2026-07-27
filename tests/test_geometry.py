from imgproc.geometry import clamp_pixel, fit_within


def test_clamp_pixel() -> None:
    assert clamp_pixel(300) == 255
    assert clamp_pixel(-5) == 0


def test_fit_within() -> None:
    assert fit_within(2000, 1000, 800, 800) == (800, 400)
