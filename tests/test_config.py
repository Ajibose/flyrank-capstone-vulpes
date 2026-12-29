import pytest
from pydantic import ValidationError

from app.config import Settings

FAKE_KEY = "test-secret-123"
FAKE_DB_PASSWORD = "fake-db-password"

# A complete set of fake values. Each test copies it and changes what it needs.
VALID_FIELDS = {
    "gemini_api_key": FAKE_KEY,
    "vision_model": "fake-vision-model",
    "embedding_model": "fake-embedding-model",
    "database_url": f"postgresql://fake_user:{FAKE_DB_PASSWORD}@localhost:5432/fake_db",
    "redis_url": "redis://localhost:6379/0",
}


def test_secret_not_in_str_or_repr():
    # _env_file=None: never read the real .env in tests.
    settings = Settings(_env_file=None, **VALID_FIELDS)

    assert FAKE_KEY not in str(settings)
    assert FAKE_KEY not in repr(settings)
    # Sanity check: the key is still stored and retrievable on purpose.
    assert settings.gemini_api_key.get_secret_value() == FAKE_KEY


def test_database_password_not_in_str_or_repr():
    settings = Settings(_env_file=None, **VALID_FIELDS)

    assert FAKE_DB_PASSWORD not in str(settings)
    assert FAKE_DB_PASSWORD not in repr(settings)
    assert settings.database_url.get_secret_value() == VALID_FIELDS["database_url"]


@pytest.mark.parametrize(
    "missing_field", ["gemini_api_key", "database_url", "redis_url"]
)
def test_missing_required_field_raises(monkeypatch, missing_field):
    # Make sure a value in the shell environment can't satisfy the field.
    monkeypatch.delenv(missing_field.upper(), raising=False)
    fields = {k: v for k, v in VALID_FIELDS.items() if k != missing_field}

    with pytest.raises(ValidationError) as exc_info:
        Settings(_env_file=None, **fields)

    assert missing_field in str(exc_info.value)
