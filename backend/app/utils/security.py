"""
JWT issuing/validation and OAuth 'state' generation for CSRF protection
during the GitHub OAuth flow.
"""
import secrets
from datetime import datetime, timedelta

from jose import JWTError, jwt

from app.config import get_settings

settings = get_settings()


def create_access_token(user_id: int, username: str) -> str:
    expire = datetime.utcnow() + timedelta(minutes=settings.JWT_EXPIRE_MINUTES)
    payload = {"sub": str(user_id), "username": username, "exp": expire}
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> dict | None:
    try:
        return jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
    except JWTError:
        return None


def generate_oauth_state() -> str:
    """Cryptographically random state value, stored client-side (cookie)
    and verified on callback to prevent CSRF on the OAuth flow."""
    return secrets.token_urlsafe(32)
