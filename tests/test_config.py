import pytest

pytest.importorskip("pydantic_settings")

from imgproc.config import get_settings  # noqa: E402


def test_settings_defaults() -> None:
    settings = get_settings()
    assert settings.app_name
    assert settings.environment
