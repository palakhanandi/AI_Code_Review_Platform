
"""
Application configuration.

Loads application settings from environment variables
and the backend .env file.
"""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


# Resolve backend directory and .env file
BACKEND_DIR = Path(__file__).resolve().parents[1]
ENV_FILE = BACKEND_DIR / ".env"


class Settings(BaseSettings):

    # General
    APP_NAME: str = "AI Code Review & Bug Prediction Platform"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    API_V1_PREFIX: str = "/api/v1"
    FRONTEND_URL: str = "http://localhost:5173"

    # Database
    DATABASE_URL: str = "sqlite:///./dev.db"

    # JWT
    JWT_SECRET: str = "CHANGE_ME_INSECURE_DEV_SECRET"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 60 * 24 * 7

    # GitHub OAuth
    GITHUB_CLIENT_ID: str = ""
    GITHUB_CLIENT_SECRET: str = ""
    GITHUB_REDIRECT_URI: str = (
        "http://localhost:8000/api/v1/auth/github/callback"
    )
    GITHUB_OAUTH_SCOPE: str = "read:user repo"

    # Gemini
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"

    # CodeBERT
    CODEBERT_MODEL_NAME: str = "microsoft/codebert-base"
    CODEBERT_MODEL_PATH: str = "../ml/saved_model"
    CODEBERT_MAX_LENGTH: int = 512
    CODEBERT_SPACE_URL: str = (
        "https://p-alak-reviewforge-vulnerability.hf.space"
    )
    HF_TOKEN: str = ""
    CODEBERT_SPACE_TIMEOUT_SECONDS: float = 45.0

    # Demo fallback is disabled by default.
    ALLOW_ML_DEMO_FALLBACK: bool = False

    # Review limits
    MAX_FILES_PER_REVIEW: int = 25
    MAX_DIFF_CHARS_PER_FILE: int = 20000
    MAX_TOTAL_DIFF_CHARS: int = 120000

    # CORS
    CORS_ORIGINS: List[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "https://ai-code-review-five-khaki.vercel.app",
        "http://localhost:3000",
    ]

    # Rate limiting
    RATE_LIMIT_DEFAULT: str = "60/minute"

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @model_validator(mode="after")
    def validate_security_settings(self):

        environment = self.ENVIRONMENT.strip().lower()

        # Validate CodeBERT endpoint
        if (
            self.CODEBERT_SPACE_URL
            and not self.CODEBERT_SPACE_URL.lower().startswith("https://")
        ):
            raise ValueError(
                "CODEBERT_SPACE_URL must use HTTPS."
            )

        # Production security validation
        if environment in {"production", "prod"}:

            # Debug must be disabled
            if self.DEBUG:
                raise ValueError(
                    "Production requires DEBUG=False."
                )

            # Validate JWT secret
            known_defaults = {
                "CHANGE_ME_INSECURE_DEV_SECRET",
                "change-me",
                "secret",
                "development-secret",
                "test-secret",
            }

            secret = self.JWT_SECRET.strip()

            if (
                secret.lower()
                in {value.lower() for value in known_defaults}
                or len(secret.encode("utf-8")) < 32
            ):
                raise ValueError(
                    "Production requires a JWT_SECRET of at least "
                    "32 characters that is not a known development "
                    "or test default."
                )

            # Prevent localhost CORS origins in production
            for origin in self.CORS_ORIGINS:

                normalized_origin = origin.strip().lower()

                if (
                    "localhost" in normalized_origin
                    or "127.0.0.1" in normalized_origin
                ):
                    raise ValueError(
                        "Production CORS_ORIGINS must not contain "
                        "localhost or 127.0.0.1."
                    )

            # Require HTTPS for production frontend
            if not self.FRONTEND_URL.lower().startswith("https://"):
                raise ValueError(
                    "Production FRONTEND_URL must use HTTPS."
                )

        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """
    Return a cached application settings instance.
    """
    return Settings()

