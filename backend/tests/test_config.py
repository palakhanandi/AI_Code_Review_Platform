import pytest

from app.config import Settings


def test_production_rejects_default_jwt_secret():
    with pytest.raises(ValueError, match="JWT_SECRET"):
        Settings(ENVIRONMENT="production", JWT_SECRET="CHANGE_ME_INSECURE_DEV_SECRET")


def test_production_rejects_short_jwt_secret():
    with pytest.raises(ValueError, match="JWT_SECRET"):
        Settings(ENVIRONMENT="production", JWT_SECRET="too-short")


def test_production_accepts_long_configured_jwt_secret():
    settings = Settings(
        ENVIRONMENT="production",
        DEBUG=False,
        JWT_SECRET="a-production-secret-with-at-least-32-characters",
    )
    assert settings.ENVIRONMENT == "production"
