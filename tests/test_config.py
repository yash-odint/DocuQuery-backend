import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_defaults_are_valid():
    settings = Settings(_env_file=None)

    assert settings.log_format == "text"
    assert settings.chunk_overlap < settings.chunk_size


def test_invalid_log_level_is_rejected():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, log_level="banana")


def test_unknown_field_is_rejected():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, not_a_setting=1)


def test_overlap_must_be_smaller_than_chunk_size():
    with pytest.raises(ValidationError, match="chunk_overlap"):
        Settings(_env_file=None, chunk_size=100, chunk_overlap=100)


def test_env_var_overrides_default(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("LOG_LEVEL", "ERROR")

    assert Settings(_env_file=None).log_level == "ERROR"
