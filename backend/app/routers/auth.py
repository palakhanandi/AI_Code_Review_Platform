
import secrets

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from urllib.parse import urlencode

from app.config import get_settings
from app.database import get_db
from app.models.user import User
from app.routers.deps import get_current_user
from app.schemas.auth import UserOut
from app.services.github.client import (
    build_authorize_url,
    exchange_code_for_token,
    fetch_github_profile,
)
from app.utils.security import create_access_token


router = APIRouter(prefix="/auth", tags=["Authentication"])
settings = get_settings()

OAUTH_STATE_COOKIE = "github_oauth_state"


@router.get("/github")
def github_login():
    """Start GitHub OAuth login."""

    state = secrets.token_urlsafe(32)

    authorization_url = build_authorize_url(state)

    response = RedirectResponse(
        url=authorization_url,
        status_code=status.HTTP_307_TEMPORARY_REDIRECT,
    )

    response.set_cookie(
        key=OAUTH_STATE_COOKIE,
        value=state,
        httponly=True,
        secure=False,  # Set True when using HTTPS in production
        samesite="lax",
        max_age=600,
        path="/",
    )

    return response


@router.get("/github/callback")
async def github_callback(
    request: Request,
    code: str = Query(...),
    state: str = Query(...),
    db: Session = Depends(get_db),
):
    """Handle GitHub OAuth callback."""

    saved_state = request.cookies.get(OAUTH_STATE_COOKIE)

    if not saved_state or not secrets.compare_digest(saved_state, state):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid OAuth state. Please restart GitHub login.",
        )

    access_token = await exchange_code_for_token(code)

    profile = await fetch_github_profile(access_token)

    github_id = profile["id"]

    user = (
        db.query(User)
        .filter(User.github_id == github_id)
        .first()
    )

    if user is None:
        user = User(
            github_id=github_id,
            username=profile["login"],
            email=profile.get("email"),
            avatar_url=profile.get("avatar_url"),
            github_access_token=access_token,
        )

        db.add(user)

    else:
        user.username = profile["login"]
        user.email = profile.get("email")
        user.avatar_url = profile.get("avatar_url")
        user.github_access_token = access_token

    db.commit()
    db.refresh(user)

    jwt_token = create_access_token(
        user.id,
        user.username,
    )

    callback_url = (
        f"{settings.FRONTEND_URL}/auth/callback?"
        f"{urlencode({'token': jwt_token})}"
    )

    response = RedirectResponse(
        url=callback_url,
        status_code=status.HTTP_302_FOUND,
    )

    response.delete_cookie(
        key=OAUTH_STATE_COOKIE,
        path="/",
    )

    return response


@router.get("/me", response_model=UserOut)
def read_current_user(
    current_user: User = Depends(get_current_user),
):
    """Return the currently authenticated user."""

    return current_user
