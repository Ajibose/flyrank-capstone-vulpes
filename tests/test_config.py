import pytest
from pydantic import ValidationError

from app.config import Settings

FAKE_KEY = "test-secret-123"


def test_secret_not_in_str_or_repr():
    # _env_file=None: never read the real .env in tests.
    settings = Settings(
        _env_file=None,
        gemini_api_key=FAKE_KEY,
        vision_model="fake-vision-model",
        embedding_model="fake-embedding-model",
    )

    assert FAKE_KEY not in str(settings)
    assert FAKE_KEY not in repr(settings)
    # Sanity check: the key is still stored and retrievable on purpose.
    assert settings.gemini_api_key.get_secret_value() == FAKE_KEY


def test_missing_gemini_api_key_raises(monkeypatch):
    # Make sure a key in the shell environment can't satisfy the field.
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    with pytest.raises(ValidationError) as exc_info:
        Settings(
            _env_file=None,
            vision_model="fake-vision-model",
            embedding_model="fake-embedding-model",
        )

    assert "gemini_api_key" in str(exc_info.value)
