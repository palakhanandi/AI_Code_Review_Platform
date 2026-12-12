
"""
Application configuration.

Loads application settings from environment variables
and the backend .env file.
"""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


# backend/.env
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
    ALLOW_ML_DEMO_FALLBACK: bool = True

    # Review limits
    MAX_FILES_PER_REVIEW: int = 25
    MAX_DIFF_CHARS_PER_FILE: int = 20000
    MAX_TOTAL_DIFF_CHARS: int = 120000

    # CORS
    CORS_ORIGINS: List[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "https://ai-code-review-five-khaki.vercel.app/",
        "http://localhost:3000",
    ]

    # Rate limiting
    RATE_LIMIT_DEFAULT: str = "60/minute"

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
