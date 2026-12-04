import pytest
from pydantic import ValidationError

from universal_file_engine.config import Settings


def test_development_defaults_are_valid() -> None:
    settings = Settings(_env_file=None)
    assert settings.environment == "development"
    assert settings.debug is False


def test_non_development_cannot_enable_debug() -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, environment="production", debug=True)
    with pytest.raises(ValidationError):
        Settings(_env_file=None, environment="staging", debug=True)


def test_production_with_debug_disabled_is_valid() -> None:
    settings = Settings(_env_file=None, environment="production", debug=False)
    assert settings.debug is False
